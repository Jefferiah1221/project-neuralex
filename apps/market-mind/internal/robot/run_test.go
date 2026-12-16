package robot

import (
	"encoding/json"
	"testing"
)

func cfg() Config {
	return Config{Source: "sample", Symbol: "ABC", Engine: "rules", Capital: 500000, Stake: 50000, Fee: 50, SlipBP: 5, Stop: 2500}
}
func prices(n int) []Bar {
	b := make([]Bar, n)
	for i := range b {
		b[i] = Bar{int64(i) * 60000, int64(10000 + 5*i)}
	}
	return b
}
func tick(t *testing.T, r *Run, ans *Decision) {
	t.Helper()
	if e := r.Queue(ans); e != nil {
		t.Fatal(e)
	}
	if e := r.Settle(nil); e != nil {
		t.Fatal(e)
	}
}
func build(t *testing.T, c Config, b []Bar) *Run {
	t.Helper()
	r, e := New(c, b)
	if e != nil {
		t.Fatal(e)
	}
	return r
}
func TestNoFutureDataAndNextClose(t *testing.T) {
	pricesA, pricesB := prices(60), prices(60)
	pricesB[20][1] = 5000
	a, b := build(t, cfg(), pricesA), build(t, cfg(), pricesB)
	if a.Facts() != b.Facts() {
		t.Fatal("model saw a future quote")
	}
	if a.Queue(nil) != nil || b.Queue(nil) != nil || *a.Pending != *b.Pending || a.Bot.Fills != 0 {
		t.Fatal("signal depended on fill")
	}
	if a.Queue(nil) == nil {
		t.Fatal("accepted duplicate decision")
	}
	if b.Settle(nil) != nil || b.Bot.Fills != 1 || b.History[0].Fill.Price != 5000*10005 {
		t.Fatal("incorrect execution")
	}
	if b.Settle(nil) == nil {
		t.Fatal("filled twice")
	}
}
func TestReconcileFeeSlippageAndLiquidation(t *testing.T) {
	c := cfg()
	c.SlipBP = 10
	b := prices(22)
	b[20][1] = 10000
	b[21][1] = 10500
	r := build(t, c, b)
	tick(t, r, nil)
	if r.Bot.Qty != 4_995_004 || r.Bot.Cash != 449950 || r.Bot.Basis != 50050 || r.Bot.Slippage != 50 {
		t.Fatal(r.Bot)
	}
	tick(t, r, nil)
	p := r.Bot
	// $500.00 entry + $.50, sale for $523.95 before $.50 fee.
	if r.Done != "complete" || p.Cash != 502295 || p.Equity != p.Cash || p.Realized != 2295 || p.Fees != 100 || p.Qty != 0 || p.Fills != 2 || p.Exits != 1 || p.Wins != 1 {
		t.Fatal(p)
	}
	if p != r.Rules || p != r.Hold || r.Queue(nil) == nil || r.Verify() != nil {
		t.Fatal("controls diverged")
	}
}
func TestGapThroughDrawdownLimit(t *testing.T) {
	b := prices(100)
	b[21][1] = 5000
	b[22][1] = 2500
	r := build(t, cfg(), b)
	tick(t, r, nil)
	tick(t, r, nil)
	if r.Bot.Qty == 0 || r.Done != "" {
		t.Fatal("same-bar exit")
	}
	tick(t, r, nil)
	if r.Done != "stop" || r.Bot.Qty != 0 || r.Bot.Cash > 470000 || r.Hold.Qty > 0 || r.Rules.Qty > 0 || r.Verify() != nil {
		t.Fatal(r.Bot)
	}
}
func TestReviewsAndRecover(t *testing.T) {
	c := cfg()
	c.Engine = "local"
	c.Budget = 6
	r := build(t, c, prices(122))
	if !r.NeedsModel() || r.Queue(nil) == nil || r.Queue(&Decision{"sell", "x"}) == nil || r.Queue(&Decision{"long", "  "}) == nil || r.Queue(&Decision{"long", "aa\nbb"}) == nil {
		t.Fatal("bad decision accepted")
	}
	count := 0
	for r.Done == "" {
		var a *Decision
		if r.NeedsModel() {
			count++
			a = &Decision{"long", "Test response"}
		}
		tick(t, r, a)
	}
	if count != 6 || r.Bot.Fills != 2 {
		t.Fatal(count, r.Bot)
	}
	var recovered Run
	data, _ := json.Marshal(r)
	if json.Unmarshal(data, &recovered) != nil || recovered.Verify() != nil {
		t.Fatal("unable to replay")
	}
	recovered.History[0].Equity++
	if recovered.Verify() == nil {
		t.Fatal("corrupt fill accepted")
	}
}
func TestInputAndLiquidity(t *testing.T) {
	for _, change := range []func(*Config){
		func(c *Config) { c.Symbol = "../x" }, func(c *Config) { c.Capital = 1 }, func(c *Config) { c.Stake = c.Capital },
		func(c *Config) { c.Source = "broker" }, func(c *Config) { c.Engine = "pipe" }, func(c *Config) { c.Fee = -1 },
		func(c *Config) { c.SlipBP = -1 }, func(c *Config) { c.Stop = 0 }, func(c *Config) { c.Overhead = -1 },
		func(c *Config) { c.Engine = "codex"; c.Budget = 4 },
	} {
		c := cfg()
		change(&c)
		if _, e := New(c, prices(22)); e == nil {
			t.Fatal(c)
		}
	}
	for _, b := range [][]Bar{prices(21), prices(MaxBars + 1), append(prices(23), Bar{0, 1}), append(prices(23), Bar{9999999, 0})} {
		if _, e := New(cfg(), b); e == nil {
			t.Fatal("accepted bad bars")
		}
	}
	c := cfg()
	p := initial(c)
	p.Cash = 50
	if p.apply(c, true, 123).Side != "" || p.Qty != 0 {
		t.Fatal("insufficient funds")
	}
}
func TestNeighborsAreCausal(t *testing.T) {
	c := cfg()
	c.Engine = "neighbors"
	b := prices(200)
	for i := 20; i < len(b); i++ {
		b[i][1] = 10000 + int64(i*127%350)
	}
	r := build(t, c, b)
	for r.Done == "" {
		tick(t, r, nil)
	}
	if r.Verify() != nil || r.Bot.Fills == 0 {
		t.Fatal("on-device model did not run")
	}
}
func TestStreamAndDuplicateClose(t *testing.T) {
	c := cfg()
	c.Source = "iex"
	r := build(t, c, prices(Warmup))
	if r.Queue(nil) != nil || r.Settle(nil) == nil || r.Settle(&r.Bars[19]) == nil {
		t.Fatal("premature fill")
	}
	if r.Settle(&Bar{1_200_000, 10200}) != nil || r.Bot.Fills != 1 || r.Verify() != nil {
		t.Fatal("no fresh fill")
	}
}
