package paper

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"os"
	"regexp"
)

// No service key or credentials file is read by the simulator. Only an
// explicitly selected, installed Antigravity CLI runs, in its own work folder.
var noGemini = errors.New("Gemini review unavailable. Check the Antigravity CLI, Google sign-in, model and quota. No order was placed.")
var geminiSlug = regexp.MustCompile("^gemini-[a-z0-9][a-z0-9-]{0,79}$")

func geminiName() string {
	if s := os.Getenv("MARKET_MIND_GEMINI_MODEL"); s != "" {
		if !geminiSlug.MatchString(s) {
			return ""
		}
		return s
	}
	return "gemini-4-hydrogen-medium"
}

// Per-process permission denials. Do not modify a user's CLI config.
// A cloud review is limited to synthetic or user-supplied replay bars.
const geminiSettings = `{"permissions":{"allow":[],"deny":["read_file(*)","write_file(*)","read_url(*)","execute_url(*)","download_url(*)","command(*)","mcp(*)"]}}`

func askGemini(ctx context.Context, name, msg string) ([]byte, error) {
	path := clientPath("agy")
	if path == "" || !geminiSlug.MatchString(name) || name != geminiName() {
		return nil, noGemini
	}
	dir, err := os.MkdirTemp("", "market-mind-gemini-*")
	if err != nil {
		return nil, noGemini
	}
	defer os.RemoveAll(dir)
	cmd := cli(ctx, dir, path, "--input-format", "stream-json", "--output-format", "stream-json",
		"--json-schema", schema, "--model", name, "--mode", "plan", "--disable-slash-commands",
		"--settings", geminiSettings, "--print-timeout", "75s")
	// Send anonymous facts via stdin. No price data in command line arguments.
	input, _ := json.Marshal(map[string]any{"event": "user", "message": map[string]string{"content": msg}})
	cmd.Stdin = bytes.NewReader(append(input, '\n'))
	out, err := cmd.StdoutPipe()
	if err != nil || cmd.Start() != nil {
		return nil, noGemini
	}
	raw, readErr := io.ReadAll(io.LimitReader(out, 1<<20+1))
	if readErr != nil || len(raw) > 1<<20 {
		_ = cmd.Process.Kill()
		_ = cmd.Wait()
		return nil, badAnswer
	}
	if cmd.Wait() != nil {
		return nil, noGemini
	}
	return geminiResult(raw)
}

func geminiResult(raw []byte) ([]byte, error) {
	sc := bufio.NewScanner(bytes.NewReader(raw))
	sc.Buffer(nil, 1<<20)
	initialized := false
	var result json.RawMessage
	for sc.Scan() {
		var e struct {
			Event string `json:"event"`
			Init  struct {
				Permission string `json:"permission_mode"`
			} `json:"init"`
			Step struct {
				Kind string `json:"step_type"`
			} `json:"step_update"`
			Result struct {
				Status string          `json:"status"`
				Turns  int             `json:"num_turns"`
				Output json.RawMessage `json:"structured_output"`
			} `json:"result"`
		}
		if len(bytes.TrimSpace(sc.Bytes())) == 0 {
			continue
		}
		if result != nil || json.Unmarshal(sc.Bytes(), &e) != nil {
			return nil, badAnswer
		}
		switch e.Event {
		case "init":
			if initialized || e.Init.Permission == "always-proceed" {
				return nil, badAnswer
			}
			initialized = true
		case "step_update":
			if !initialized || (e.Step.Kind != "user_input" && e.Step.Kind != "agent_response" && e.Step.Kind != "checkpoint") {
				return nil, badAnswer
			}
		case "result":
			if !initialized || e.Result.Status != "SUCCESS" || e.Result.Turns != 1 || len(e.Result.Output) == 0 {
				return nil, noGemini
			}
			result = e.Result.Output
		default:
			return nil, badAnswer
		}
	}
	if sc.Err() != nil || len(result) == 0 {
		return nil, badAnswer
	}
	return result, nil
}
