// Package paper connects the pure executor to local storage and optional inputs.
// All feed routes are fixed, read-only market data endpoints. No account or
// order API, code execution from model text, or outbound webhook is supported.
package paper

import (
	"context"
	"encoding/json"
	"errors"
	"io"
	"math"
	"net/http"
	"net/url"
	"os"
	"strconv"
	"time"

	"marketmind.local/desktop/internal/robot"
)

type Feed func(context.Context, robot.Config, time.Time) ([]robot.Bar, error)

var client = &http.Client{
	Transport:     &http.Transport{MaxIdleConnsPerHost: 2, IdleConnTimeout: 45 * time.Second},
	CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
}
var invalidFeed = errors.New("Could not verify completed prices. No order was placed.")
var stale = errors.New("There is no fresh completed minute. The market may be closed or the feed delayed.")
var missingKey = errors.New("Alpaca needs APCA_API_KEY_ID and APCA_API_SECRET_KEY in the desktop app’s environment.")

func hasAlpaca() bool {
	return os.Getenv("APCA_API_KEY_ID") != "" && os.Getenv("APCA_API_SECRET_KEY") != ""
}

func readData(req *http.Request) ([]byte, error) {
	resp, err := client.Do(req)
	if err != nil {
		return nil, errors.New("Price service unavailable. Check the connection and try again.")
	}
	defer resp.Body.Close()
	switch resp.StatusCode {
	case 401, 403:
		return nil, errors.New("Price access refused. Check the provider and data permissions.")
	case 429:
		return nil, errors.New("The price service rate limit was reached. Try again later.")
	case 200:
	default:
		return nil, invalidFeed
	}
	b, err := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
	if err != nil {
		return nil, invalidFeed
	}
	return b, nil
}
func completed(ctx context.Context, c robot.Config, now time.Time) ([]robot.Bar, error) {
	var bars []robot.Bar
	var err error
	switch c.Source {
	case "kraken", "btc-history":
		q := "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1"
		if c.Live() {
			q += "&since=" + strconv.FormatInt(now.Add(-45*time.Minute).Unix(), 10)
		}
		req, _ := http.NewRequestWithContext(ctx, http.MethodGet, q, nil)
		body, e := readData(req)
		if e != nil {
			return nil, e
		}
		bars, err = parseBTC(body, now)
	case "iex":
		if !hasAlpaca() {
			return nil, missingKey
		}
		if c.Check() != nil {
			return nil, invalidFeed
		}
		query := url.Values{"timeframe": {"1Min"}, "start": {now.Add(-7 * 24 * time.Hour).UTC().Format(time.RFC3339)},
			"limit": {"90"}, "sort": {"desc"}, "feed": {"iex"}, "adjustment": {"raw"}}
		req, _ := http.NewRequestWithContext(ctx, http.MethodGet,
			"https://data.alpaca.markets/v2/stocks/"+c.Symbol+"/bars?"+query.Encode(), nil)
		req.Header.Set("APCA-API-KEY-ID", os.Getenv("APCA_API_KEY_ID"))
		req.Header.Set("APCA-API-SECRET-KEY", os.Getenv("APCA_API_SECRET_KEY"))
		body, e := readData(req)
		if e != nil {
			return nil, e
		}
		bars, err = parseIEX(body, c.Symbol, now)
	default:
		return nil, invalidFeed
	}
	if err != nil || len(bars) < robot.Warmup || robot.CheckBars(bars, 0) != nil {
		return nil, invalidFeed
	}
	if c.Live() {
		if now.UnixMilli()-bars[len(bars)-1][0] > 90_000 {
			return nil, stale
		}
		bars = bars[len(bars)-robot.Warmup:]
	} else if len(bars) > 260 {
		bars = bars[len(bars)-260:]
	}
	return bars, nil
}

func parseBTC(raw []byte, now time.Time) ([]robot.Bar, error) {
	var data struct {
		Error  []string `json:"error"`
		Result struct {
			Pair [][]json.RawMessage `json:"XXBTZUSD"`
		} `json:"result"`
	}
	if json.Unmarshal(raw, &data) != nil || len(data.Error) != 0 || len(data.Result.Pair) < 2 {
		return nil, invalidFeed
	}
	var out []robot.Bar
	// Kraken always includes the currently forming minute as its last item.
	for _, row := range data.Result.Pair[:len(data.Result.Pair)-1] {
		var ts int64
		var closeText string
		if len(row) != 8 || json.Unmarshal(row[0], &ts) != nil || json.Unmarshal(row[4], &closeText) != nil ||
			ts <= 0 || ts%60 != 0 || ts > now.Unix() {
			return nil, invalidFeed
		}
		close, err := strconv.ParseFloat(closeText, 64)
		if err != nil || !(close >= .01 && close < 1e6) {
			return nil, invalidFeed
		}
		if ts+60 <= now.Unix() {
			out = append(out, robot.Bar{(ts + 60) * 1000, int64(math.Round(close * 100))})
		}
	}
	return out, nil
}

func parseIEX(raw []byte, symbol string, now time.Time) ([]robot.Bar, error) {
	var data struct {
		Symbol string `json:"symbol"`
		Bars   []struct {
			Time  time.Time `json:"t"`
			Close float64   `json:"c"`
		} `json:"bars"`
	}
	if json.Unmarshal(raw, &data) != nil || data.Symbol != symbol {
		return nil, invalidFeed
	}
	var out []robot.Bar
	for i := len(data.Bars) - 1; i >= 0; i-- {
		b := data.Bars[i]
		if b.Time.UnixMilli()%60000 != 0 || b.Close < .01 || b.Close >= 1e6 {
			return nil, invalidFeed
		}
		end := b.Time.Add(time.Minute)
		if !end.After(now) {
			out = append(out, robot.Bar{end.UnixMilli(), int64(math.Round(b.Close * 100))})
		}
	}
	return out, nil
}
