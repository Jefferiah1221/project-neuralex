package robot

import (
	"fmt"
	"math"
	"sort"
	"strings"
	"unicode"
	"unicode/utf8"
)

type Decision struct {
	Target string `json:"target"`
	Reason string `json:"reason"`
}

func (d Decision) Valid() bool {
	return (d.Target == "cash" || d.Target == "long") && strings.TrimSpace(d.Reason) != "" && utf8.RuneCountInString(d.Reason) <= 300 &&
		strings.IndexFunc(d.Reason, func(r rune) bool { return unicode.IsControl(r) || unicode.Is(unicode.Cf, r) }) < 0
}
func decision(long bool, why string) Decision {
	if long {
		return Decision{"long", why}
	}
	return Decision{"cash", why}
}

// The input is deliberately small. There is no symbol, time, file content,
// account value, future close, prompt from a user or tool in a model request.
type Facts struct {
	Closes  [Warmup]string `json:"closes_usd"`
	Holding bool           `json:"holding"`
	FeeBP   int64          `json:"fee_bp_per_side"`
	SlipBP  int64          `json:"slippage_bp_per_side"`
	Horizon int            `json:"review_after_bars"`
}

func (r *Run) Facts() Facts {
	c := r.Config
	x := Facts{Holding: r.Bot.Qty > 0, FeeBP: (c.Fee*10000 + c.Stake/2) / c.Stake, SlipBP: c.SlipBP, Horizon: r.Interval()}
	for i, b := range r.Bars[r.At-Warmup+1 : r.At+1] {
		// Keep the ledger in integer cents but send unambiguous USD amounts.
		x.Closes[i] = fmt.Sprintf("$%d.%02d", b[1]/100, b[1]%100)
	}
	return x
}
func trend(bars []Bar) Decision {
	var fast, slow int64
	for i := 1; i <= Warmup; i++ {
		v := bars[len(bars)-i][1]
		slow += v
		if i <= 5 {
			fast += v
		}
	}
	if fast*4 > slow {
		return decision(true, "The 5-bar average is above the 20-bar average.")
	}
	return decision(false, "The 5-bar average is at or below the 20-bar average.")
}

// A small on-device nearest-neighbor classifier. Each training example ends
// before the decision bar, including the outcome after its one-bar fill lag.
func features(b []Bar, i int) [3]float64 {
	var out [3]float64
	for j, k := range []int{1, 3, 5} {
		out[j] = math.Log(float64(b[i][1]) / float64(b[i-k][1]))
	}
	return out
}
func neighbors(b []Bar, c Config) Decision {
	n := len(b) - 1
	x := features(b, n)
	type Example struct{ distance, ret float64 }
	var samples []Example
	for i := max(5, n-124); i+2 < n; i++ {
		y := features(b, i)
		var d float64
		for j, v := range y {
			d += (x[j] - v) * (x[j] - v)
		}
		samples = append(samples, Example{d, float64(b[i+2][1])/float64(b[i+1][1]) - 1})
	}
	sort.SliceStable(samples, func(i, j int) bool { return samples[i].distance < samples[j].distance })
	var wins int
	for _, v := range samples[:7] {
		if v.ret > 2*(float64(c.Fee)/float64(c.Stake)+float64(c.SlipBP)/10000) {
			wins++
		}
	}
	return decision(wins >= 4, fmt.Sprintf("%d of the 7 closest past patterns cleared estimated round-trip costs.", wins))
}
