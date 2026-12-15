package robot

import (
	"crypto/rand"
	"encoding/hex"
	"errors"
	"time"
)

// A session belongs to the simulator only. The browser supplies settings and
// commands. It cannot submit a fill, a portfolio balance, or a model response.
type Session struct {
	ID       string   `json:"id"`
	Rev      uint64   `json:"rev"`
	Run      *Run     `json:"run"`
	Status   string   `json:"status"`
	Fast     bool     `json:"fast"`
	Started  int64    `json:"started"`
	Updated  int64    `json:"updated"`
	Message  string   `json:"message"`
	Requests int      `json:"requests"`
	Provider string   `json:"provider"`
	Recent   []Result `json:"recent"`
}
type Result struct {
	Config  Config `json:"config"`
	Started int64  `json:"started"`
	Final   string `json:"final"`
	Steps   int    `json:"steps"`
	Net     int64  `json:"net"`
	Rules   int64  `json:"rules"`
	Hold    int64  `json:"hold"`
	Fills   int    `json:"fills"`
}
type Command struct {
	Action  string `json:"action"`
	ID      string `json:"id"`
	Rev     uint64 `json:"rev"`
	Config  Config `json:"config"`
	Bars    []Bar  `json:"bars"`
	Fast    bool   `json:"fast"`
	Consent bool   `json:"consent"`
}

func (s *Session) Running() bool { return s.Status == "running" }
func (s *Session) Check(cmd Command) error {
	// Allow Pause to win a race against a tick in the same run.
	if cmd.ID != s.ID || (cmd.Rev != s.Rev && !(cmd.Action == "pause" && s.Running())) {
		return errors.New("The bot has moved on. Check the latest state and try again.")
	}
	if cmd.Action == "start" {
		if s.Running() {
			return errors.New("Pause the active bot first.")
		}
		if err := cmd.Config.Check(); err != nil {
			return err
		}
		if (cmd.Config.Remote() || cmd.Config.Live() || cmd.Config.Source == "btc-history") && !cmd.Consent {
			return errors.New("Confirm the connection before starting.")
		}
		return nil
	}
	if s.Run == nil || s.Run.Done != "" {
		return errors.New("Start a new paper run first.")
	}
	return nil
}
func (s *Session) Start(cmd Command, provider string) error {
	if err := s.Check(cmd); err != nil {
		return err
	}
	r, err := New(cmd.Config, cmd.Bars)
	if err != nil {
		return err
	}
	if r.Config.Live() && !r.NeedsModel() {
		if err := r.Queue(nil); err != nil {
			return err
		}
	}
	var seed [12]byte
	if _, err := rand.Read(seed[:]); err != nil {
		return errors.New("Could not create a run ID.")
	}
	recent := s.Recent
	if p := s.Run; p != nil {
		recent = append([]Result{{p.Config, s.Started, p.Done, len(p.History), p.Bot.Equity - p.Config.Capital - p.Config.Overhead,
			p.Rules.Equity - p.Config.Capital, p.Hold.Equity - p.Config.Capital, p.Bot.Fills}}, recent...)
		recent = recent[:min(len(recent), 12)]
	}
	*s = Session{ID: hex.EncodeToString(seed[:]), Rev: s.Rev, Run: r, Status: "running", Started: time.Now().UnixMilli(),
		Fast: cmd.Fast && !r.Config.Live(), Provider: provider, Recent: recent}
	return nil
}
func (s *Session) Control(cmd Command) error {
	if err := s.Check(cmd); err != nil {
		return err
	}
	c := s.Run.Config
	switch cmd.Action {
	case "pause":
		s.Pause("")
	case "resume":
		if s.Running() {
			return errors.New("The bot is already running.")
		}
		if (c.Live() || c.Remote()) && !cmd.Consent {
			return errors.New("Confirm the connection to resume.")
		}
		if s.Run.NeedsModel() && s.Requests >= c.Budget {
			return errors.New("The request limit is reached. Start a new run.")
		}
		s.Status = "running"
		s.Message = ""
	case "finish":
		if s.Running() {
			return errors.New("Pause before ending a run.")
		}
		if c.Live() && !cmd.Consent {
			return errors.New("Confirm the price connection to close the run.")
		}
		if err := s.Run.CloseNext(); err != nil {
			return err
		}
		s.Message = ""
		if c.Live() {
			s.Status = "running"
			return nil
		}
		if err := s.Run.Settle(nil); err != nil {
			return err
		}
		s.Finish()
	case "step":
		if s.Running() || c.Live() || c.Remote() {
			return errors.New("Pause an on-device replay to step one bar.")
		}
		s.Message = ""
		return s.Advance(nil)
	default:
		return errors.New("Unknown paper command.")
	}
	return nil
}
func (s *Session) Pause(message string) {
	s.Status = "paused"
	s.Message = message
}
func (s *Session) Touch() { s.Rev++; s.Updated = time.Now().UnixMilli() }
func (s *Session) Finish() {
	if s.Run.Done != "" {
		s.Status = "finished"
		s.Message = ""
	}
}
func (s *Session) Advance(answer *Decision) error {
	if s.Run == nil || s.Run.Config.Live() {
		return errors.New("No active replay.")
	}
	if err := s.Run.Queue(answer); err != nil {
		return err
	}
	if err := s.Run.Settle(nil); err != nil {
		return err
	}
	s.Finish()
	return nil
}
func (s *Session) Batch() error {
	limit := 1
	if s.Fast {
		limit = 100
	}
	for i := 0; i < limit && s.Running() && !s.Run.NeedsModel(); i++ {
		if err := s.Advance(nil); err != nil {
			return err
		}
	}
	return nil
}
func (s *Session) Verify() error {
	bad := errors.New("Could not verify the saved bot. The original file is untouched.")
	if s.Run == nil || len(s.ID) != 24 || s.Rev < 1 || len(s.Recent) > 12 || s.Started <= 0 || s.Updated <= 0 {
		return bad
	}
	if _, err := hex.DecodeString(s.ID); err != nil {
		return bad
	}
	if (s.Status != "finished" && s.Status != "running" && s.Status != "paused") || (s.Status == "finished") != (s.Run.Done != "") {
		return bad
	}
	if (s.Run.Pending != nil) != (s.Run.Config.Live() && s.Run.Done == "" && !s.Run.NeedsModel()) {
		return bad
	}
	n := 0
	for _, v := range s.Run.History {
		if s.Run.Config.Remote() && v.By == s.Run.Config.Engine {
			n++
		}
	}
	if s.Requests < n || s.Requests > s.Run.Config.Budget {
		return bad
	}
	return s.Run.Verify()
}
