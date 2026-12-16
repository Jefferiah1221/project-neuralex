package paper

import (
	"context"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"

	"marketmind.local/desktop/internal/robot"
)

const eventStart = `{"event":"init","init":{"permission_mode":"request-review"}}` + "\n"
const eventFinish = `{"event":"result","result":{"status":"SUCCESS","num_turns":1,"structured_output":{"target":"cash","reason":"Test only."}}}` + "\n"

func TestGeminiIsReplayOnly(t *testing.T) {
	cmd := modelRun()
	cmd.Config.Engine = "gemini"
	cmd.Config.Budget = 3
	s := robot.Session{}
	cmd.Consent = false
	if s.Check(cmd) == nil {
		t.Fatal("started without consent")
	}
	cmd.Consent = true
	if err := s.Check(cmd); err != nil {
		t.Fatal(err)
	}
	for _, source := range []string{"iex", "kraken", "btc-history"} {
		c := cmd.Config
		c.Source, c.Symbol = source, "BTCUSD"
		if c.Check() == nil {
			t.Fatal("cloud accepted source", source)
		}
	}
	cmd.Config.Budget = 4
	if s.Check(cmd) == nil {
		t.Fatal("cloud budget accepted")
	}
}

func TestGeminiChecksFinalAnswer(t *testing.T) {
	for _, s := range []string{
		eventStart, eventFinish,
		eventStart + eventFinish + eventFinish,
		eventStart + `{"event":"step_update","step_update":{"step_type":"tool"}}` + "\n" + eventFinish,
		strings.Replace(eventStart+eventFinish, "request-review", "always-proceed", 1),
		strings.Replace(eventStart+eventFinish, "SUCCESS", "ERROR", 1),
		strings.Replace(eventStart+eventFinish, "structured_output", "response", 1),
		strings.Replace(eventStart+eventFinish, "cash", "short", 1),
		strings.Replace(eventStart+eventFinish, `"target"`, `"quantity":123,"target"`, 1),
	} {
		raw, err := geminiResult([]byte(s))
		if err == nil {
			_, err = parseDecision(raw)
		}
		if err == nil {
			t.Fatal("accepted invalid Gemini output", s)
		}
	}
}

func TestGeminiContractWithFakeCLI(t *testing.T) {
	if runtime.GOOS == "windows" {
		t.Skip("POSIX fixture")
	}
	dir := t.TempDir()
	script := `#!/bin/sh
[ -z "$APCA_API_SECRET_KEY$GEMINI_API_KEY$OPENAI_API_KEY$GOOGLE_API_KEY" ] || exit 1
case " $* " in
  *"closes_usd"*|*"--dangerously-skip-permissions"*) exit 2 ;;
  *"--input-format stream-json"*"--output-format stream-json"*"--json-schema"*"--model gemini-example"*"--mode plan"*"--disable-slash-commands"*"--settings"*"read_file(*)"*"write_file(*)"*"command(*)"*"mcp(*)"*) ;;
  *) exit 3 ;;
esac
IFS= read -r facts || exit 4
case "$facts" in *"closes_usd"*"holding"*) ;; *) exit 5 ;; esac
if IFS= read -r more;then exit 6;fi
printf '%s' '` + eventStart + `{"event":"step_update","step_update":{"step_type":"agent_response"}}
` + eventFinish + `'
`
	if err := os.WriteFile(filepath.Join(dir, "agy"), []byte(script), 0700); err != nil {
		t.Fatal(err)
	}
	t.Setenv("PATH", dir)
	t.Setenv("APCA_API_SECRET_KEY", "test-value")
	t.Setenv("GOOGLE_API_KEY", "test-value")
	t.Setenv("GEMINI_API_KEY", "test-value")
	t.Setenv("MARKET_MIND_GEMINI_MODEL", "gemini-example")
	ans, err := decide(context.Background(), "gemini", provider("gemini"), robot.Facts{})
	if err != nil || ans.Target != "cash" {
		t.Fatal(ans, err)
	}
	t.Setenv("MARKET_MIND_GEMINI_MODEL", "--bad")
	if geminiName() != "" {
		t.Fatal("unexpected slug")
	}
}
