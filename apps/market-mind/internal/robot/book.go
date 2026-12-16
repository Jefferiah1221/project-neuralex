// Package robot contains the deterministic paper executor. No network, broker
// or external tools are accessible from the decision and accounting logic.
package robot

import (
	"errors"
	"regexp"
)

const (
	Unit    int64 = 1_000_000
	Warmup        = 20
	MaxBars       = 5000
)

type Bar [2]int64 // close time (milliseconds), price (USD cents)
type Config struct {
	Source   string `json:"source"`
	Symbol   string `json:"symbol"`
	Engine   string `json:"engine"`
	Capital  int64  `json:"capital"`
	Stake    int64  `json:"stake"`
	Fee      int64  `json:"fee"`
	SlipBP   int64  `json:"slipBP"`
	Stop     int64  `json:"stop"`
	Overhead int64  `json:"overhead"`
	Budget   int    `json:"budget"`
}

var ticker = regexp.MustCompile("^[A-Z][A-Z0-9.-]{0,9}$")

func (c Config) Live() bool   { return c.Source == "iex" || c.Source == "kraken" }
func (c Config) Cloud() bool  { return c.Engine == "codex" || c.Engine == "gemini" }
func (c Config) Remote() bool { return c.Engine == "local" || c.Cloud() }
// CheckSynthetic restricts inputs and strategy; sample labels are not proof of provenance.
func (c Config) CheckSynthetic() error {
	if c.Source != "sample" || (c.Engine != "rules" && c.Engine != "neighbors") {
		return errors.New("Synthetic candidate: only sample replay and deterministic strategies are enabled.")
	}
	return c.Check()
}
func (c Config) Check() error {
	switch {
	case !ticker.MatchString(c.Symbol):
		return errors.New("Enter a valid symbol.")
	case (c.Source == "kraken" || c.Source == "btc-history") && c.Symbol != "BTCUSD":
		return errors.New("The public minute feed is for BTC/USD.")
	case c.Source != "sample" && c.Source != "csv" && c.Source != "btc-history" && !c.Live():
		return errors.New("Select a price source.")
	case c.Engine != "rules" && c.Engine != "neighbors" && !c.Remote():
		return errors.New("Select an available strategy.")
	case c.Remote() && (c.Source == "iex" || c.Cloud() && (c.Source == "kraken" || c.Source == "btc-history")):
		return errors.New("Use an on-device strategy with this feed or choose a sample replay.")
	case c.Remote() && (c.Budget < 1 || c.Budget > 12 || (c.Cloud() && c.Budget > 3)):
		return errors.New("Use up to 12 local reviews or 3 cloud reviews.")
	case !c.Remote() && c.Budget != 0:
		return errors.New("On-device strategies use no model requests.")
	case c.Capital < 10000 || c.Capital > 10000000:
		return errors.New("Starting cash must be $100 to $100,000.")
	case c.Stake < 1000 || c.Stake > c.Capital/5:
		return errors.New("Use at least $10 and at most 20% of starting cash per entry.")
	case c.Fee < 0 || c.Fee > 1000 || c.Fee > c.Stake/10:
		return errors.New("Fee per fill must be between $0 and the smaller of $10 or 10% of the entry.")
	case c.SlipBP < 0 || c.SlipBP > 200:
		return errors.New("Slippage must be 0 to 200 basis points.")
	case c.Stop < 100 || c.Stop > c.Stake:
		return errors.New("Set a drawdown stop between $1 and the entry size.")
	case c.Overhead < 0 || c.Overhead > c.Capital:
		return errors.New("Run costs must be between zero and starting cash.")
	}
	return nil
}
func CheckBars(b []Bar, prev int64) error {
	for _, p := range b {
		if p[0] <= prev || p[0] > 253402300799999 || p[1] < 1 || p[1] > 99999999 {
			return errors.New("Prices must be positive, in cents, and in ascending time order.")
		}
		prev = p[0]
	}
	return nil
}

type Position struct {
	Cash     int64 `json:"cash"`
	Qty      int64 `json:"qty"`
	Basis    int64 `json:"basis"`
	Realized int64 `json:"realized"`
	Fees     int64 `json:"fees"`
	Slippage int64 `json:"slippage"`
	Equity   int64 `json:"equity"`
	Peak     int64 `json:"peak"`
	Drawdown int64 `json:"drawdown"`
	Fills    int   `json:"fills"`
	Exits    int   `json:"exits"`
	Wins     int   `json:"wins"`
}
type Fill struct {
	Side string `json:"side"`
	Qty  int64  `json:"qty"`
	// Price in millionths of a dollar, so 1 basis point of 1 cent is representable.
	Price  int64 `json:"price"`
	Flow   int64 `json:"flow"`
	Profit int64 `json:"profit"`
	Slip   int64 `json:"slip"`
}

func initial(c Config) Position { return Position{Cash: c.Capital, Peak: c.Capital, Equity: c.Capital} }

// Bound entry notional, including adverse slippage. Reserve both fees and
// use microshares. Multiply in stages to stay safely within int64 even on a gap.
func value(qty, price int64) int64 {
	whole, part := qty/Unit, qty%Unit
	return (whole*price + (part*price)/Unit + 5000) / 10000
}
func (p *Position) mark(close int64) {
	p.Equity = p.Cash + value(p.Qty, close*10000)
	p.Peak = max(p.Peak, p.Equity)
	p.Drawdown = max(p.Drawdown, p.Peak-p.Equity)
}
func (p *Position) apply(c Config, long bool, close int64) (f Fill) {
	defer p.mark(close)
	if long == (p.Qty > 0) {
		return
	}
	if long {
		spend := min(p.Cash-2*c.Fee, c.Stake)
		if spend < 100 {
			return
		}
		f.Price = close * (10000 + c.SlipBP)
		f.Qty = spend * 10000 * Unit / f.Price
		cost := value(f.Qty, f.Price)
		if f.Qty == 0 || cost < 1 {
			return Fill{}
		}
		f.Side = "buy"
		f.Flow = -(cost + c.Fee)
		f.Slip = cost - value(f.Qty, close*10000)
		p.Qty = f.Qty
		p.Basis = -f.Flow
	} else {
		f.Side = "sell"
		f.Qty = p.Qty
		f.Price = close * (10000 - c.SlipBP)
		proceeds := value(f.Qty, f.Price)
		f.Flow = proceeds - c.Fee
		f.Slip = value(f.Qty, close*10000) - proceeds
		f.Profit = f.Flow - p.Basis
		p.Realized += f.Profit
		p.Qty = 0
		p.Basis = 0
		p.Exits++
		if f.Profit > 0 {
			p.Wins++
		}
	}
	p.Cash += f.Flow
	p.Fees += c.Fee
	p.Slippage += f.Slip
	p.Fills++
	return
}
