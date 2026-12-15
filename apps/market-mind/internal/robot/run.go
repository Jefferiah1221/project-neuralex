package robot

import "errors"

// A signal is committed before a fill. The two timestamps can never be equal.
// A predeclared final exit is applied to all three portfolios on the last bar.
type Signal struct {
	Decision
	By   string `json:"by"`
	Rule bool   `json:"rule"`
	End  string `json:"end,omitempty"`
}
type Record struct {
	Signal
	Fill   Fill  `json:"fill"`
	Equity int64 `json:"equity"`
	Rules  int64 `json:"rules"`
	Hold   int64 `json:"hold"`
}
type Run struct {
	Config  Config   `json:"config"`
	Bars    []Bar    `json:"bars"`
	At      int      `json:"at"`
	Bot     Position `json:"bot"`
	Rules   Position `json:"rules"`
	Hold    Position `json:"hold"`
	Pending *Signal  `json:"pending,omitempty"`
	History []Record `json:"history"`
	Done    string   `json:"done,omitempty"`
}

func New(c Config, b []Bar) (*Run, error) {
	if err := c.Check(); err != nil {
		return nil, err
	}
	if c.Live() && len(b) != Warmup || !c.Live() && (len(b) < Warmup+2 || len(b) > MaxBars) {
		return nil, errors.New("Use 22 to 5,000 bars for replay or exactly 20 completed bars to start the feed.")
	}
	if err := CheckBars(b, -62135596800001); err != nil {
		return nil, err
	}
	p := initial(c)
	return &Run{Config: c, Bars: b, At: Warmup - 1, Bot: p, Rules: p, Hold: p, History: []Record{}}, nil
}
func (r *Run) Total() int {
	if r.Config.Live() {
		return MaxBars - Warmup
	}
	return len(r.Bars) - Warmup
}
func (r *Run) Interval() int {
	if r.Config.Live() {
		return 1
	}
	// The final bar is reserved for closing, never for a new model request.
	return (r.Total()-2)/max(r.Config.Budget, 1) + 1
}
func (r *Run) exit() string {
	if r.Bot.Drawdown >= r.Config.Stop {
		return "stop"
	}
	if r.Config.Live() && r.Config.Remote() {
		count := 0
		for _, v := range r.History {
			if v.By == r.Config.Engine {
				count++
			}
		}
		if count >= r.Config.Budget {
			return "budget"
		}
	}
	if len(r.History) == r.Total()-1 {
		return "complete"
	}
	return ""
}
func (r *Run) NeedsModel() bool {
	return r.Pending == nil && r.Config.Remote() && r.Done == "" && r.exit() == "" && len(r.History)%r.Interval() == 0
}

// Queue sees only bars through At. Future prices cannot be used as features.
// The precommitted replay length determines the review and exit schedule.
func (r *Run) Queue(answer *Decision) error {
	if r.Done != "" || r.Pending != nil {
		return errors.New("No new decision is due.")
	}
	seen := r.Bars[: r.At+1 : r.At+1]
	rule := trend(seen)
	s := Signal{By: r.Config.Engine, Rule: rule.Target == "long", End: r.exit()}
	switch {
	case s.End == "stop":
		s.Decision = decision(false, "The drawdown limit was reached. Exit all comparisons on the next close.")
		s.By = "safety"
	case s.End == "budget":
		s.Decision = decision(false, "The scheduled model reviews are complete. Exit on the next close.")
		s.By = "finish"
	case s.End == "complete":
		s.Decision = decision(false, "Close all positions on the scheduled final bar.")
		s.By = "finish"
	case r.Config.Engine == "rules":
		s.Decision = rule
	case r.Config.Engine == "neighbors":
		s.Decision = neighbors(seen, r.Config)
	case r.NeedsModel():
		if answer == nil || !answer.Valid() {
			return errors.New("No valid model decision. Paper trading is paused.")
		}
		s.Decision = *answer
	default:
		s.By = "wait"
		s.Decision = decision(r.History[len(r.History)-1].Target == "long", "Keep the previous target until the next scheduled review.")
	}
	if s.End != "" {
		s.Rule = false
	}
	r.Pending = &s
	return nil
}

// CloseNext cancels the queued target, including a pending buy.
func (r *Run) CloseNext() error {
	if r.Done != "" {
		return errors.New("The run already finished.")
	}
	r.Pending = &Signal{By: "manual", End: "ended", Decision: decision(false, "Close all positions at your request.")}
	return nil
}

func (r *Run) Settle(next *Bar) error {
	if r.Done != "" || r.Pending == nil {
		return errors.New("No queued paper decision.")
	}
	if r.Config.Live() {
		if next == nil || r.At+1 != len(r.Bars) || len(r.Bars) >= MaxBars || CheckBars([]Bar{*next}, r.Bars[r.At][0]) != nil {
			return errors.New("Waiting for a new completed bar.")
		}
		r.Bars = append(r.Bars, *next)
	} else if next != nil || r.At+1 >= len(r.Bars) {
		return errors.New("No more replay bars.")
	}
	s := *r.Pending
	r.At++
	px := r.Bars[r.At][1]
	fill := r.Bot.apply(r.Config, s.Target == "long", px)
	r.Rules.apply(r.Config, s.Rule, px)
	r.Hold.apply(r.Config, s.End == "", px)
	r.History = append(r.History, Record{s, fill, r.Bot.Equity, r.Rules.Equity, r.Hold.Equity})
	r.Done = s.End
	r.Pending = nil
	return nil
}

// After a pause or a gap, cancel the old intent and re-mark on a fresh
// observation. Never manufacture fills at prices from an unattended interval.
func (r *Run) Observe(b Bar) error {
	if !r.Config.Live() || r.Done != "" || len(r.Bars) >= MaxBars-1 || CheckBars([]Bar{b}, r.Bars[r.At][0]) != nil {
		return errors.New("Cannot resynchronize at the end of this run. Start a new one.")
	}
	r.Bars = append(r.Bars, b)
	r.At++
	r.Pending = nil
	r.Bot.mark(b[1])
	r.Rules.mark(b[1])
	r.Hold.mark(b[1])
	s := Signal{By: "sync", Decision: decision(r.Bot.Qty > 0, "Prices resumed after a gap. Updated values without filling an old order.")}
	r.History = append(r.History, Record{s, Fill{}, r.Bot.Equity, r.Rules.Equity, r.Hold.Equity})
	return nil
}

// Recreate every fill before trusting a saved account. Only historical model
// targets and reasons are replayed, never the requests that produced them.
func (r *Run) Verify() error {
	invalid := errors.New("The paper run did not reconcile. Its saved file is unchanged.")
	if r == nil || len(r.Bars) < Warmup || len(r.Bars) > MaxBars || r.At != Warmup-1+len(r.History) || r.At >= len(r.Bars) {
		return invalid
	}
	b := r.Bars
	if r.Config.Live() {
		if len(b) != r.At+1 {
			return invalid
		}
		b = b[:Warmup:Warmup]
	}
	sim, err := New(r.Config, b)
	if err != nil {
		return invalid
	}
	for i, v := range r.History {
		var live *Bar
		if r.Config.Live() {
			live = &r.Bars[Warmup+i]
		}
		if v.By == "manual" {
			if sim.CloseNext() != nil || sim.Settle(live) != nil {
				return invalid
			}
		} else if v.By == "sync" && live != nil {
			if sim.Observe(*live) != nil {
				return invalid
			}
		} else if sim.Queue(&v.Decision) != nil || sim.Settle(live) != nil {
			return invalid
		}
		if v != sim.History[i] {
			return invalid
		}
	}
	if r.Pending != nil {
		if r.Pending.By == "manual" {
			err = sim.CloseNext()
		} else {
			err = sim.Queue(&r.Pending.Decision)
		}
		if err != nil || *r.Pending != *sim.Pending {
			return invalid
		}
	}
	if r.Bot != sim.Bot || r.Rules != sim.Rules || r.Hold != sim.Hold || sim.Done != r.Done {
		return invalid
	}
	return nil
}
