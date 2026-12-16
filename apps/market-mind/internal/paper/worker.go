package paper

import (
	"context"
	"encoding/json"
	"errors"
	"os"
	"sync"
	"time"

	"marketmind.local/desktop/internal/robot"
)

type writer func(string, []byte) error
type Worker struct {
	mu          sync.Mutex
	state       robot.Session
	file        string
	save        writer
	feed        Feed
	model       Adviser
	cancel      context.CancelFunc
	ctx         context.Context
	blocked     error
	checkConfig func(robot.Config) error
	checkBars   func(robot.Config, []robot.Bar) error
	next        time.Time
	armed       time.Time
}

var saveError = errors.New("Cannot save bot progress. The simulation stopped. Check free space and reopen the app.")

func Open(ctx context.Context, path string, save writer) *Worker {
	return openWorker(ctx, path, save, robot.CheckSampleBars)
}

func openWorker(ctx context.Context, path string, save writer,
	checkBars func(robot.Config, []robot.Bar) error) *Worker {
	// External adapters are deliberately not wired in this candidate.
	w := &Worker{file: path, ctx: ctx, save: save, checkConfig: robot.Config.CheckSynthetic, checkBars: checkBars,
		feed: func(context.Context, robot.Config, time.Time) ([]robot.Bar, error) { return nil, invalidFeed },
		model: func(context.Context, string, string, robot.Facts) (robot.Decision, error) {
			return robot.Decision{}, badAnswer
		},
	}
	b, err := os.ReadFile(path)
	if os.IsNotExist(err) {
		return w
	}
	if err != nil || len(b) > 12<<20 || json.Unmarshal(b, &w.state) != nil || w.state.Verify() != nil {
		w.blocked = errors.New("The saved bot run could not be verified. Its file has been preserved. Manual practice is still available.")
		return w
	}
	if err := w.checkConfig(w.state.Run.Config); err != nil {
		w.blocked = err
		return w
	}
	if err := w.checkBars(w.state.Run.Config, w.state.Run.Bars); err != nil {
		w.blocked = err
		return w
	}
	if w.state.Running() {
		w.state.Pause("The app reopened. Check the last fill before resuming.")
		w.commit()
	}
	return w
}
func (w *Worker) commit() error {
	w.state.Touch()
	b, err := json.Marshal(w.state)
	if err != nil || len(b) > 12<<20 || w.save(w.file, b) != nil {
		w.blocked = saveError
		w.state.Pause(saveError.Error())
		return saveError
	}
	return nil
}
func (w *Worker) fail(err error) {
	w.state.Pause(err.Error())
	w.commit()
}
func (w *Worker) Execute(ctx context.Context, cmd robot.Command) error {
	w.mu.Lock()
	defer w.mu.Unlock()
	if w.blocked != nil {
		return w.blocked
	}
	if w.ctx.Err() != nil || ctx.Err() != nil {
		return errors.New("The worker is shutting down.")
	}
	if cmd.Action == "start" {
		if err := w.checkConfig(cmd.Config); err != nil {
			return err
		}
		if err := w.checkBars(cmd.Config, cmd.Bars); err != nil {
			return err
		}
	} else if w.state.Run != nil {
		if err := w.checkConfig(w.state.Run.Config); err != nil {
			return err
		}
	}
	if err := w.state.Check(cmd); err != nil {
		return err
	}
	c := cmd.Config
	now := time.Now()
	if cmd.Action == "start" {
		if c.Engine == "codex" && codexPath() == "" {
			return noCodex
		}
		if c.Engine == "gemini" && (clientPath("agy") == "" || geminiName() == "") {
			return noGemini
		}
		if c.Engine == "local" && (localName() == "" || localPort() == 0) {
			return noLocal
		}
		if c.Live() || c.Source == "btc-history" {
			if len(cmd.Bars) > 0 {
				return invalidFeed
			}
			// Never hold the state lock while waiting for a data provider.
			q, cancel := context.WithTimeout(ctx, 8*time.Second)
			w.mu.Unlock()
			b, err := w.feed(q, c, now)
			cancel()
			w.mu.Lock()
			if err != nil {
				return err
			}
			if w.blocked != nil {
				return w.blocked
			}
			if ctx.Err() != nil || w.ctx.Err() != nil {
				return errors.New("The request was cancelled.")
			}
			cmd.Bars = b
		}
		if err := w.state.Start(cmd, provider(c.Engine)); err != nil {
			return err
		}
	} else {
		if err := w.state.Control(cmd); err != nil {
			return err
		}
	}
	if w.cancel != nil {
		w.cancel()
		w.cancel = nil
	}
	w.armed = time.Now()
	w.next = w.armed.Add(200 * time.Millisecond)
	if w.state.Run.Config.Live() && cmd.Action == "start" && !w.state.Run.NeedsModel() {
		w.next = nextMinute(w.armed)
	}
	return w.commit()
}
func nextMinute(t time.Time) time.Time { return t.Truncate(time.Minute).Add(65 * time.Second) }
func (w *Worker) Loop() {
	ticker := time.NewTicker(200 * time.Millisecond)
	defer ticker.Stop()
	for {
		select {
		case <-w.ctx.Done():
			return
		case <-ticker.C:
			w.tick(time.Now())
		}
	}
}

// Only one loop advances the clock, regardless of the number of browser tabs.
// A paused or replaced run discards any model or network result arriving late.
func (w *Worker) tick(now time.Time) {
	w.mu.Lock()
	defer w.mu.Unlock()
	s := &w.state
	if w.ctx.Err() != nil || w.blocked != nil || !s.Running() || now.Before(w.next) || w.cancel != nil {
		return
	}
	r := s.Run
	if r == nil {
		w.blocked = errors.New("Missing run.")
		return
	}
	if err := w.checkConfig(r.Config); err != nil {
		w.blocked = err
		return
	}
	// Begin a live review only while there is time left before the next close.
	// Otherwise reacquire prices, recording any missed minute without a fill.
	due := time.UnixMilli(r.Bars[r.At][0]).Add(time.Minute)
	if r.Config.Live() && (!r.NeedsModel() || due.Sub(now) < 15*time.Second) {
		ctx, cancel := context.WithTimeout(w.ctx, 10*time.Second)
		w.cancel = cancel
		rev, c := s.Rev, r.Config
		w.mu.Unlock()
		b, err := w.feed(ctx, c, now)
		cancel()
		w.mu.Lock()
		if s.Rev != rev || w.ctx.Err() != nil {
			return
		}
		w.cancel = nil
		if err != nil {
			w.fail(err)
			return
		}
		if len(b) != robot.Warmup {
			w.fail(invalidFeed)
			return
		}
		w.observe(now, b[len(b)-1])
		return
	}
	if r.NeedsModel() {
		if s.Requests >= r.Config.Budget {
			w.fail(errors.New("The request limit was reached. No fallback strategy was used."))
			return
		}
		// Charge the attempt before I/O so a timeout or restart cannot silently
		// expand the agreed request budget.
		s.Requests++
		s.Message = "Reviewing the last 20 closes…"
		if w.commit() != nil {
			return
		}
		rev, engine, name, facts := s.Rev, r.Config.Engine, s.Provider, r.Facts()
		timeout := 90 * time.Second
		if r.Config.Live() {
			timeout = min(55*time.Second, due.Sub(now)-time.Second)
		}
		ctx, cancel := context.WithTimeout(w.ctx, timeout)
		w.cancel = cancel
		w.mu.Unlock()
		ans, err := w.model(ctx, engine, name, facts)
		cancel()
		w.mu.Lock()
		if s.Rev != rev || w.ctx.Err() != nil {
			return
		}
		w.cancel = nil
		if err != nil {
			w.fail(err)
			return
		}
		s.Message = ""
		if r.Config.Live() {
			at := time.Now()
			if !at.Before(due) {
				w.fail(errors.New("Review missed the next close. No order was placed."))
				return
			}
			if err := r.Queue(&ans); err != nil {
				w.fail(err)
				return
			}
			w.armed = at
			w.next = nextMinute(at)
		} else if err := s.Advance(&ans); err != nil {
			w.fail(err)
			return
		}
	} else if err := s.Batch(); err != nil {
		w.fail(err)
		return
	}
	w.commit()
}
func (w *Worker) observe(now time.Time, b robot.Bar) {
	r := w.state.Run
	last := r.Bars[r.At][0]
	if b[0] > now.UnixMilli() || now.UnixMilli()-b[0] > 90000 || b[0] < last {
		w.fail(stale)
		return
	}
	if b[0] == last {
		w.next = now.Add(12 * time.Second)
		if r.NeedsModel() {
			w.next = nextMinute(now)
		}
		return
	}
	var err error
	closing := r.Pending != nil && r.Pending.By == "manual"
	if r.Pending == nil || b[0] <= w.armed.UnixMilli() || b[0]-last != 60_000 {
		err = r.Observe(b)
	} else {
		err = r.Settle(&b)
	}
	if err != nil {
		w.fail(err)
		return
	}
	w.state.Finish()
	if w.state.Running() && closing {
		if err := r.CloseNext(); err != nil {
			w.fail(err)
			return
		}
	} else if w.state.Running() && !r.NeedsModel() {
		if err := r.Queue(nil); err != nil {
			w.fail(err)
			return
		}
	}
	w.armed = time.Now()
	w.next = nextMinute(w.armed)
	if r.NeedsModel() {
		w.next = w.armed.Add(200 * time.Millisecond)
	}
	w.commit()
}
