package paper

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"

	"marketmind.local/desktop/internal/robot"
)

var ctx = context.Background()

func fixture(t *testing.T) *Worker {
	t.Helper()
	file := filepath.Join(t.TempDir(), "paper-bot.json")
	return Open(ctx, file, func(path string, b []byte) error { return os.WriteFile(path, b, 0600) })
}
// Connected-mode historical regression tests use injected fakes only.
func connectedFixture(t *testing.T) *Worker {
	w := fixture(t)
	w.checkConfig = robot.Config.Check
	return w
}
func demo() robot.Command {
	b := make([]robot.Bar, 120)
	for i := range b {
		b[i] = robot.Bar{int64(i) * 60000, int64(10000 + i*10)}
	}
	return robot.Command{
		Action: "start", Bars: b,
		Config: robot.Config{Source: "sample", Symbol: "NVDA", Engine: "rules", Capital: 500000, Stake: 50000, Fee: 50, SlipBP: 5, Stop: 5000},
	}
}
func action(w *Worker, a string) robot.Command {
	w.mu.Lock()
	defer w.mu.Unlock()
	return robot.Command{Action: a, ID: w.state.ID, Rev: w.state.Rev, Consent: true}
}
func must(t *testing.T, w *Worker, c robot.Command) {
	t.Helper()
	if e := w.Execute(ctx, c); e != nil {
		t.Fatal(e)
	}
}
func TestSingleClockAndResume(t *testing.T) {
	w := fixture(t)
	must(t, w, demo())
	pause := action(w, "pause")
	w.tick(time.Now().Add(time.Second))
	if w.state.Run.Bot.Fills != 1 || len(w.state.Run.History) != 1 {
		t.Fatal("missed the first close")
	}
	must(t, w, pause)
	step := action(w, "step")
	var wg sync.WaitGroup
	done := make(chan bool, 2)
	for range 2 {
		wg.Add(1)
		go func() { defer wg.Done(); done <- w.Execute(ctx, step) == nil }()
	}
	wg.Wait()
	if <-done == <-done || len(w.state.Run.History) != 2 {
		t.Fatal("stale tab changed the run")
	}
	must(t, w, action(w, "resume"))
	restored := Open(ctx, w.file, w.save)
	if restored.blocked != nil || restored.state.Status != "paused" || restored.state.Run.Bot != w.state.Run.Bot {
		t.Fatal("restart")
	}
	if restored.Execute(ctx, step) == nil {
		t.Fatal("stale revision")
	}
	must(t, restored, action(restored, "resume"))
	restored.tick(time.Now().Add(time.Second))
	if restored.state.Run.Bot.Fills != 1 || len(restored.state.Run.History) != 3 {
		t.Fatal("restart replayed a trade")
	}
}
func TestStorageFailureStopsWorker(t *testing.T) {
	w := fixture(t)
	must(t, w, demo())
	before, _ := os.ReadFile(w.file)
	save := w.save
	w.save = func(string, []byte) error { return errors.New("disk full") }
	w.tick(time.Now().Add(time.Second))
	if w.blocked != saveError || w.state.Running() || w.Execute(ctx, action(w, "resume")) == nil {
		t.Fatal("unsafe continuation")
	}
	after, _ := os.ReadFile(w.file)
	if !bytes.Equal(before, after) {
		t.Fatal("changed saved balance")
	}
	var invalid robot.Session
	json.Unmarshal(after, &invalid)
	invalid.Run.Bot.Cash++
	b, _ := json.Marshal(invalid)
	save(w.file, b)
	restored := Open(ctx, w.file, save)
	if restored.blocked == nil || restored.Execute(ctx, demo()) == nil {
		t.Fatal("accepted corrupt position")
	}
	original, _ := os.ReadFile(w.file)
	if !bytes.Equal(b, original) {
		t.Fatal("overwrote damaged file")
	}
}
func modelRun() robot.Command {
	c := demo()
	c.Config.Engine = "local"
	c.Config.Budget = 3
	c.Consent = true
	c.Fast = true
	return c
}
func TestPauseDuringModelReview(t *testing.T) {
	w := connectedFixture(t)
	started := make(chan struct{})
	pending := make(chan struct{})
	w.model = func(q context.Context, _, _ string, f robot.Facts) (robot.Decision, error) {
		if f.Closes[19] != "$101.90" || f.Holding {
			t.Error("future data leaked")
		}
		close(started)
		<-q.Done()
		return robot.Decision{Target: "long", Reason: "late answer"}, nil
	}
	must(t, w, modelRun())
	go func() { defer close(pending); w.tick(time.Now().Add(time.Second)) }()
	select {
	case <-started:
	case <-time.After(time.Second):
		t.Fatal("no review")
	}
	must(t, w, action(w, "pause"))
	select {
	case <-pending:
	case <-time.After(time.Second):
		t.Fatal("not canceled")
	}
	if w.state.Running() || w.state.Requests != 1 || w.state.Run.Bot.Fills > 0 || len(w.state.Run.History) > 0 {
		t.Fatal("late result applied")
	}
}
func TestModelFaultAndBudget(t *testing.T) {
	c := modelRun()
	c.Consent = false
	w := connectedFixture(t)
	if w.Execute(ctx, c) == nil {
		t.Fatal("missing consent")
	}
	n := 0
	w.model = func(context.Context, string, string, robot.Facts) (robot.Decision, error) {
		n++
		return robot.Decision{}, badAnswer
	}
	c.Consent = true
	must(t, w, c)
	for i := 0; i < 3; i++ {
		if i > 0 {
			must(t, w, action(w, "resume"))
		}
		w.tick(time.Now().Add(time.Second))
		if w.state.Running() || w.state.Message == "" || w.state.Run.Bot.Fills != 0 {
			t.Fatal("invalid fallback")
		}
	}
	if n != 3 || w.Execute(ctx, action(w, "resume")) == nil {
		t.Fatal("budget exceeded")
	}
}
func TestPaperModelLoop(t *testing.T) {
	w := connectedFixture(t)
	w.model = func(_ context.Context, engine, name string, f robot.Facts) (robot.Decision, error) {
		if engine != "local" || name == "" {
			t.Error("wrong model")
		}
		target := "long"
		if f.Holding {
			target = "cash"
		}
		return robot.Decision{Target: target, Reason: "Synthetic test"}, nil
	}
	must(t, w, modelRun())
	for i := 0; i < 25 && w.state.Running(); i++ {
		w.tick(time.Now().Add(time.Second))
	}
	if w.state.Status != "finished" || w.state.Requests != 3 || w.state.Run.Bot.Fills != 4 || w.state.Verify() != nil {
		t.Fatal("incorrect review cycle")
	}
	next := demo()
	next.ID = w.state.ID
	next.Rev = w.state.Rev
	must(t, w, next)
	if len(w.state.Recent) != 1 || w.state.Recent[0].Fills != 4 || w.state.Run.Bot.Fills != 0 {
		t.Fatal("run isolation")
	}
}
func TestLiveOrdersDontBackfill(t *testing.T) {
	w := connectedFixture(t)
	c := demo()
	start := time.Now().Truncate(time.Minute)
	seq := c.Bars[:robot.Warmup]
	for i := range seq {
		seq[i][0] = start.Add(time.Duration(i-19) * time.Minute).UnixMilli()
	}
	w.feed = func(context.Context, robot.Config, time.Time) ([]robot.Bar, error) { return seq, nil }
	c.Config.Source = "iex"
	c.Consent = true
	if w.Execute(ctx, c) == nil {
		t.Fatal("accepted user prices marked as live")
	}
	c.Bars = nil
	must(t, w, c)
	r := w.state.Run
	if r.Pending.Target != "long" || r.Bot.Fills > 0 {
		t.Fatal("expected intent only")
	}
	w.observe(start.Add(3*time.Minute), robot.Bar{start.Add(3 * time.Minute).UnixMilli(), 10300})
	if r.Bot.Fills > 0 || r.History[0].By != "sync" || w.state.Verify() != nil {
		t.Fatal("filled while absent")
	}
	mark := robot.Bar{start.Add(4 * time.Minute).UnixMilli(), 10400}
	w.observe(start.Add(4*time.Minute), mark)
	w.observe(start.Add(4*time.Minute), mark)
	if len(r.History) != 2 || r.Bot.Fills != 1 || w.state.Verify() != nil {
		t.Fatal("duplicate live order")
	}
	w.observe(start.Add(7*time.Minute), mark)
	if w.state.Status != "paused" || r.Bot.Fills != 1 {
		t.Fatal("traded on stale prices")
	}
}
func TestLiveModelForecastAndExit(t *testing.T) {
	w := connectedFixture(t)
	c := modelRun()
	c.Config.Source = "kraken"
	c.Config.Symbol = "BTCUSD"
	c.Config.Budget = 1
	start := time.Now()
	seq := c.Bars[:robot.Warmup]
	for i := range seq {
		seq[i][0] = start.Add(time.Duration(i-19) * time.Minute).UnixMilli()
	}
	w.feed = func(context.Context, robot.Config, time.Time) ([]robot.Bar, error) { return seq, nil }
	w.model = func(_ context.Context, engine, name string, f robot.Facts) (robot.Decision, error) {
		if f.Horizon != 1 || f.Closes[19] != "$101.90" {
			t.Error("bad horizon or input")
		}
		return robot.Decision{Target: "long", Reason: "Paper forecast"}, nil
	}
	c.Bars = nil
	must(t, w, c)
	r := w.state.Run
	if w.state.Verify() != nil || !r.NeedsModel() {
		t.Fatal("no initial review")
	}
	w.tick(start.Add(time.Second))
	if w.state.Verify() != nil || r.Pending == nil || r.Pending.By != "local" || r.Bot.Fills > 0 {
		t.Fatal("decision did not wait for the close")
	}
	w.observe(start.Add(time.Minute), robot.Bar{start.Add(time.Minute).UnixMilli(), 10191})
	if w.state.Verify() != nil || r.Bot.Fills != 1 || r.Pending.End != "budget" {
		t.Fatal("did not schedule exit")
	}
	w.observe(start.Add(2*time.Minute), robot.Bar{start.Add(2 * time.Minute).UnixMilli(), 10192})
	if w.state.Running() || w.state.Verify() != nil || r.Bot.Fills != 2 || r.Bot.Qty != 0 || w.state.Requests != 1 {
		t.Fatal("live forecast did not finish")
	}
}
func TestEndRun(t *testing.T) {
	w := fixture(t)
	must(t, w, demo())
	w.tick(time.Now().Add(time.Second))
	must(t, w, action(w, "pause"))
	must(t, w, action(w, "finish"))
	r := w.state.Run
	if r.Done != "ended" || r.Bot.Fills != 2 || r.Bot.Qty > 0 || w.state.Verify() != nil {
		t.Fatal("bad exit")
	}
}
func TestHTTPBoundary(t *testing.T) {
	w := fixture(t)
	request := func(body string, media string, tag string) *httptest.ResponseRecorder {
		m := "GET"
		if body != "" {
			m = "POST"
		}
		r := httptest.NewRequest(m, "http://127.0.0.1/api/bot", strings.NewReader(body))
		r.Header.Set("Content-Type", media)
		r.Header.Set("If-None-Match", tag)
		resp := httptest.NewRecorder()
		w.ServeHTTP(resp, r)
		return resp
	}
	fresh := request("", "", "")
	tag := fresh.Header().Get("ETag")
	if tag == "" || request("", "", tag).Code != http.StatusNotModified {
		t.Fatal("bad conditional GET")
	}
	if request("{}", "text/plain", "").Code != 415 {
		t.Fatal("content type")
	}
	for _, body := range []string{`{"qty":10}`, `{"action":"start","provider":"https://example.org/"}`, `{} {}`, `{"action":"fill"}`} {
		if request(body, "application/json", "").Code < 400 {
			t.Fatal("accepted", body)
		}
	}
	b, _ := json.Marshal(demo())
	if request(string(b), "application/json", "").Code != 200 || request(string(b), "application/json", "").Code != 409 {
		t.Fatal("duplicate POST")
	}
	if request("", "", tag).Code != 200 {
		t.Fatal("did not invalidate GET")
	}
}

func TestSyntheticPolicyRejectsConnectedAndCSV(t *testing.T) {
	for _, source := range []string{"csv", "iex", "kraken", "btc-history", "unknown"} {
		w := fixture(t)
		c := demo()
		c.Config.Source, c.Consent = source, true
		if w.Execute(ctx, c) == nil || w.state.Run != nil {
			t.Fatalf("accepted prohibited source %s", source)
		}
	}
	for _, engine := range []string{"local", "codex", "gemini", "unknown"} {
		w := fixture(t)
		c := demo()
		c.Config.Engine, c.Config.Budget, c.Consent = engine, 1, true
		b, _ := json.Marshal(c)
		req := httptest.NewRequest("POST", "/api/bot", bytes.NewReader(b))
		req.Header.Set("Content-Type", "application/json")
		resp := httptest.NewRecorder()
		w.ServeHTTP(resp, req)
		if resp.Code != http.StatusConflict || w.state.Run != nil {
			t.Fatalf("accepted prohibited engine %s: %d", engine, resp.Code)
		}
	}
}

func TestSyntheticPolicyPreservesDisallowedSavedRun(t *testing.T) {
	w := connectedFixture(t)
	must(t, w, modelRun()) // Only saves the session; no adapter invocation.
	before, err := os.ReadFile(w.file)
	if err != nil { t.Fatal(err) }
	reopened := Open(ctx, w.file, w.save)
	if reopened.blocked == nil || reopened.Execute(ctx, action(reopened, "resume")) == nil {
		t.Fatal("disallowed saved run was accepted")
	}
	reopened.tick(time.Now().Add(time.Second))
	after, err := os.ReadFile(w.file)
	if err != nil || !bytes.Equal(before, after) { t.Fatal("saved run changed") }
}

func TestCancelledWorkerRejectsNewWork(t *testing.T) {
	q, cancel := context.WithCancel(ctx)
	file := filepath.Join(t.TempDir(), "paper-bot.json")
	w := Open(q, file, func(path string, b []byte) error { return os.WriteFile(path, b, 0600) })
	cancel()
	if w.Execute(ctx, demo()) == nil || w.state.Run != nil {
		t.Fatal("cancelled worker accepted a start")
	}
	if _, err := os.Stat(file); !os.IsNotExist(err) { t.Fatal("cancelled worker wrote state") }
}
