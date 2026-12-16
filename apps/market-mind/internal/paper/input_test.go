package paper

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
	"time"

	"marketmind.local/desktop/internal/robot"
)

type fakeTransport func(*http.Request) (*http.Response, error)

func (f fakeTransport) RoundTrip(r *http.Request) (*http.Response, error) { return f(r) }
func useFixture(t *testing.T, fn func(*http.Request) (int, string)) {
	old := client.Transport
	client.Transport = fakeTransport(func(r *http.Request) (*http.Response, error) {
		code, body := fn(r)
		return &http.Response{StatusCode: code, Body: io.NopCloser(strings.NewReader(body)), Request: r}, nil
	})
	t.Cleanup(func() { client.Transport = old })
}
func TestIncompleteBarsNeverUsed(t *testing.T) {
	now := time.Unix(180003, 0)
	raw := []byte(`{"error":[],"result":{"XXBTZUSD":[[179940,"1","2","3","5.35","7","8",4],[180000,"1","2","3","5.99","7","8",3]]}}`)
	b, err := parseBTC(raw, now)
	if err != nil || len(b) != 1 || b[0] != (robot.Bar{180000000, 535}) {
		t.Fatal(b, err)
	}
	raw = []byte(`{"symbol":"MSFT","bars":[{"t":"1970-01-03T02:00:00Z","c":24},{"t":"1970-01-03T01:59:00Z","c":22.78}]}`)
	b, err = parseIEX(raw, "MSFT", now)
	if err != nil || len(b) != 1 || b[0] != (robot.Bar{180000000, 2278}) {
		t.Fatal(b, err)
	}
	if _, err = parseIEX(raw, "SPY", now); err == nil {
		t.Fatal("wrong symbol")
	}
}
func TestAlpacaReadOnly(t *testing.T) {
	t.Setenv("APCA_API_KEY_ID", "test-id")
	t.Setenv("APCA_API_SECRET_KEY", "test-secret")
	now := time.Date(2026, 10, 5, 16, 0, 2, 0, time.UTC)
	var bars []string
	for i := 1; i <= 20; i++ {
		ts := now.Truncate(time.Minute).Add(time.Duration(-i) * time.Minute).Format(time.RFC3339)
		bars = append(bars, fmt.Sprintf(`{"t":"%s","c":125.30}`, ts))
	}
	count := 0
	useFixture(t, func(r *http.Request) (int, string) {
		count++
		if r.URL.Scheme != "https" || r.URL.Host != "data.alpaca.markets" || r.URL.Path != "/v2/stocks/NVDA/bars" ||
			r.Method != "GET" || r.URL.Query().Get("feed") != "iex" || r.URL.Query().Get("timeframe") != "1Min" ||
			r.Header.Get("APCA-API-SECRET-KEY") != "test-secret" || strings.Contains(r.URL.String(), "test-") {
			t.Fatal("unexpected request")
		}
		return 200, `{"symbol":"NVDA","bars":[` + strings.Join(bars, ",") + `]}`
	})
	c := demo().Config
	c.Source = "iex"
	b, err := completed(ctx, c, now)
	if err != nil || len(b) != 20 || b[19][1] != 12530 {
		t.Fatal(b, err)
	}
	if _, err = completed(ctx, c, now.Add(2*time.Minute)); err != stale {
		t.Fatal("stale price accepted")
	}
	t.Setenv("APCA_API_SECRET_KEY", "")
	if _, err = completed(ctx, c, now); err != missingKey || count != 2 {
		t.Fatal("missing credentials")
	}
}
func TestLocalModelReceivesOnlyFacts(t *testing.T) {
	t.Setenv("MARKET_MIND_MODEL_PORT", "18150")
	useFixture(t, func(r *http.Request) (int, string) {
		if r.URL.String() != "http://127.0.0.1:18150/v1/chat/completions" || r.Method != "POST" || r.Header.Get("Authorization") != "" {
			t.Fatal("unexpected endpoint")
		}
		body, _ := io.ReadAll(r.Body)
		var data struct{ Messages []struct{ Content string } }
		if json.Unmarshal(body, &data) != nil || len(data.Messages) != 1 {
			t.Fatal("bad request")
		}
		p := data.Messages[0].Content
		for _, key := range []string{"NVDA", "holdings", "API_KEY", "timestamp", "cash_balance", "500000", "orders", "account.json"} {
			if strings.Contains(p, key) {
				t.Fatal("unneeded context", key)
			}
		}
		if !strings.Contains(p, "closes_usd") || !strings.Contains(p, "$101.90") || strings.Contains(p, "$102.00") || strings.Contains(p, "10190") {
			t.Fatal("model accessed future")
		}
		return 200, `{"choices":[{"finish_reason":"stop","message":{"content":"{\"target\":\"long\",\"reason\":\"Test\"}"}}]}`
	})
	c := modelRun()
	r, _ := robot.New(c.Config, c.Bars)
	ans, err := decide(ctx, "local", "test", r.Facts())
	if err != nil || ans.Target != "long" {
		t.Fatal(ans, err)
	}
}
func TestReviewUsesDollarsWhileLedgerKeepsCents(t *testing.T) {
	cmd := modelRun()
	cmd.Bars[0][1] = 1
	cmd.Bars[1][1] = 12305
	cmd.Bars[19][1] = 4552940
	r, err := robot.New(cmd.Config, cmd.Bars)
	if err != nil {
		t.Fatal(err)
	}
	x := r.Facts()
	if x.Closes[0] != "$0.01" || x.Closes[1] != "$123.05" || x.Closes[19] != "$45529.40" || r.Bars[19][1] != 4552940 {
		t.Fatal("units changed or rounded", x.Closes)
	}
}

func TestNoOrdersFromInvalidResponse(t *testing.T) {
	for _, v := range []string{"", `{"target":"long","reason":"x","qty":5}`,
		`{"target":"cash","target":"long","reason":"x"}`,
		`{"target":"long","reason":"x"}{}`, `{"target":"long","Reason":"x"}`,
		`{"target":"sell","reason":"x"}`, `{"target":"cash","reason":"\n"}`,
		`{"target":"long","reason":"` + strings.Repeat("x", 301) + `"}`} {
		if _, err := parseDecision([]byte(v)); err == nil {
			t.Fatal("accepted", v)
		}
	}
}
func TestCodexContractWithFakeCLI(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("POSIX command fixture")
	}
	dir := t.TempDir()
	script := `#!/bin/sh
if [ "$1" = login ];then echo 'Logged in using ChatGPT';exit 0;fi
[ "$1" = exec ] && [ -z "$APCA_API_SECRET_KEY$GEMINI_API_KEY$OPENAI_API_KEY" ] || exit 1
case " $* " in
  *"--ignore-user-config"*"--sandbox read-only"*"--disable shell_tool"*"--disable apps"*"--disable plugins"*"--disable hooks"*"--disable memories"*"--disable multi_agent"*"--output-schema"*) ;;
  *) exit 2;;
esac
while [ "$#" -gt 0 ];do
 if [ "$1" = --output-last-message ];then
  printf '%s' '{"target":"cash","reason":"Synthetic test."}' > "$2"
  exit 0
 fi
 shift
done
exit 3
`
	if err := os.WriteFile(filepath.Join(dir, "codex"), []byte(script), 0700); err != nil {
		t.Fatal(err)
	}
	t.Setenv("PATH", dir)
	t.Setenv("APCA_API_SECRET_KEY", "test-value")
	t.Setenv("OPENAI_API_KEY", "test-value")
	a, err := decide(context.Background(), "codex", "", robot.Facts{})
	if err != nil || a.Target != "cash" {
		t.Fatal(a, err)
	}
}
