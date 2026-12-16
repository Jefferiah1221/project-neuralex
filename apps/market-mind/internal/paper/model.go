package paper

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"runtime"
	"strconv"
	"strings"
	"time"

	"marketmind.local/desktop/internal/robot"
)

type Adviser func(context.Context, string, string, robot.Facts) (robot.Decision, error)

const schema = `{"type":"object","additionalProperties":false,"required":["target","reason"],"properties":{"target":{"type":"string","enum":["long","cash"]},"reason":{"type":"string"}}}`
const prompt = `You are a classifier in a fictional paper simulation with no brokerage access.
Choose a position target from anonymous, completed price bars ordered oldest to newest.
Each closes_usd value is a dollar amount. Describe the pattern in words without
quoting numbers or predicting a guaranteed outcome.
"long" means hold one capped position, "cash" means hold none. Keeping the current
target has no fee. A change fills at the next close with the given costs in basis
points. A loss is possible. Use only the supplied numbers. Do not call tools or
give investing advice. Reply only with a JSON object with keys "target" (long or
cash) and "reason" (one plain sentence under 140 characters about these closes).
Input: `

var badAnswer = errors.New("The model returned an invalid decision. No order was placed.")
var noLocal = errors.New("Local model unavailable. Check the loopback model service or start an on-device run.")
var noCodex = errors.New("Codex CLI with ChatGPT sign-in is required. The on-device strategies need no sign-in.")
var validModel = regexp.MustCompile("^[A-Za-z0-9_.:/-]{1,100}$")

func localName() string {
	if s := os.Getenv("MARKET_MIND_MODEL"); s != "" {
		if validModel.MatchString(s) {
			return s
		}
		return ""
	}
	return "halogen-qwen4-35b-a3b"
}
func localPort() int {
	if s := os.Getenv("MARKET_MIND_MODEL_PORT"); s != "" {
		p, err := strconv.Atoi(s)
		if err == nil && p >= 1024 && p <= 65535 {
			return p
		}
		return 0
	}
	return 18150
}
func provider(engine string) string {
	switch engine {
	case "local":
		return localName()
	case "codex":
		return "Codex CLI"
	case "gemini":
		return geminiName()
	case "neighbors":
		return "7 nearest neighbors"
	default:
		return "5/20 moving averages"
	}
}
func decide(ctx context.Context, engine, name string, facts robot.Facts) (robot.Decision, error) {
	input, _ := json.Marshal(facts)
	msg := prompt + string(input)
	var raw []byte
	var err error
	switch engine {
	case "local":
		raw, err = askLocal(ctx, name, msg)
	case "codex":
		raw, err = askCodex(ctx, msg)
	case "gemini":
		raw, err = askGemini(ctx, name, msg)
	default:
		return robot.Decision{}, badAnswer
	}
	if err != nil {
		return robot.Decision{}, err
	}
	return parseDecision(raw)
}
func parseDecision(raw []byte) (robot.Decision, error) {
	// Read exactly one object. Reject extra keys, repeat keys, tool calls,
	// markdown, multiple objects and alternative spellings of field names.
	invalid := func() (robot.Decision, error) { return robot.Decision{}, badAnswer }
	if len(raw) > 4096 {
		return invalid()
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	if t, e := d.Token(); e != nil || t != json.Delim('{') {
		return invalid()
	}
	var v robot.Decision
	seen := map[string]bool{}
	for d.More() {
		token, e := d.Token()
		key, ok := token.(string)
		if e != nil || !ok || seen[key] {
			return invalid()
		}
		seen[key] = true
		switch key {
		case "target":
			e = d.Decode(&v.Target)
		case "reason":
			e = d.Decode(&v.Reason)
		default:
			return invalid()
		}
		if e != nil {
			return invalid()
		}
	}
	if t, e := d.Token(); e != nil || t != json.Delim('}') || d.Decode(new(any)) != io.EOF || !v.Valid() {
		return invalid()
	}
	return v, nil
}
func askLocal(ctx context.Context, name, msg string) ([]byte, error) {
	if !validModel.MatchString(name) || localPort() == 0 {
		return nil, noLocal
	}
	body, _ := json.Marshal(map[string]any{
		"model": name, "temperature": 0, "max_tokens": 512,
		"response_format":      map[string]string{"type": "json_object"},
		"chat_template_kwargs": map[string]bool{"enable_thinking": false},
		"messages":             []map[string]string{{"role": "user", "content": msg}},
	})
	req, _ := http.NewRequestWithContext(ctx, http.MethodPost, "http://127.0.0.1:"+strconv.Itoa(localPort())+"/v1/chat/completions", bytes.NewReader(body))
	req.Header.Set("Content-Type", "application/json")
	res, err := client.Do(req)
	if err != nil {
		return nil, noLocal
	}
	defer res.Body.Close()
	if res.StatusCode != 200 {
		return nil, noLocal
	}
	var data struct {
		Choices []struct {
			Message struct {
				Content string            `json:"content"`
				Tools   []json.RawMessage `json:"tool_calls"`
			} `json:"message"`
			Finish string `json:"finish_reason"`
		} `json:"choices"`
	}
	if json.NewDecoder(io.LimitReader(res.Body, 128<<10)).Decode(&data) != nil || len(data.Choices) != 1 ||
		len(data.Choices[0].Message.Tools) > 0 || data.Choices[0].Finish != "stop" {
		return nil, badAnswer
	}
	return []byte(data.Choices[0].Message.Content), nil
}

func codexPath() string { return clientPath("codex") }
func clientPath(name string) string {
	if runtime.GOOS == "windows" {
		name += ".exe"
	}
	if path, err := exec.LookPath(name); err == nil && filepath.IsAbs(path) {
		return path
	}
	home, err := os.UserHomeDir()
	if err != nil {
		return ""
	}
	for _, dir := range []string{filepath.Join(home, ".local", "bin"), filepath.Join(home, ".codex", "bin"), "/opt/homebrew/bin", "/usr/local/bin"} {
		path := filepath.Join(dir, name)
		if !filepath.IsAbs(path) {
			continue
		}
		if _, err := exec.LookPath(path); err == nil {
			return path
		}
	}
	return ""
}
func cli(ctx context.Context, dir, path string, args ...string) *exec.Cmd {
	cmd := exec.CommandContext(ctx, path, args...)
	cmd.Dir = dir
	cmd.WaitDelay = 2 * time.Second
	// Do not inherit API keys, broker credentials or a custom remote endpoint.
	cmd.Env = []string{}
	for _, name := range []string{"HOME", "USERPROFILE", "PATH", "SystemRoot", "LOCALAPPDATA", "APPDATA", "TMPDIR", "TMP", "TEMP", "LANG"} {
		if v, ok := os.LookupEnv(name); ok {
			cmd.Env = append(cmd.Env, name+"="+v)
		}
	}
	return cmd
}
func askCodex(ctx context.Context, msg string) ([]byte, error) {
	path := codexPath()
	if path == "" {
		return nil, noCodex
	}
	dir, err := os.MkdirTemp("", "market-mind-review-*")
	if err != nil {
		return nil, noCodex
	}
	defer os.RemoveAll(dir)
	in, out := filepath.Join(dir, "schema.json"), filepath.Join(dir, "decision.json")
	if os.WriteFile(in, []byte(schema), 0600) != nil {
		return nil, noCodex
	}
	status, err := cli(ctx, dir, path, "login", "status").CombinedOutput()
	if err != nil || !strings.Contains(strings.ToLower(string(status)), "logged in using chatgpt") {
		return nil, noCodex
	}
	cmd := cli(ctx, dir, path, "exec", "--ephemeral", "--ignore-user-config", "--skip-git-repo-check",
		"--sandbox", "read-only", "--disable", "shell_tool", "--disable", "apps", "--disable", "plugins",
		"--disable", "hooks", "--disable", "memories", "--disable", "multi_agent",
		"-c", "approval_policy=\"never\"", "-c", "project_doc_max_bytes=0", "-c", "web_search=\"disabled\"",
		"-c", "forced_login_method=\"chatgpt\"", "--output-schema", in, "--output-last-message", out, "-")
	cmd.Stdin = strings.NewReader(msg)
	if cmd.Run() != nil {
		return nil, errors.New("Codex could not complete this review. Check the CLI, subscription limits and connection.")
	}
	f, e := os.Open(out)
	if e != nil {
		return nil, badAnswer
	}
	defer f.Close()
	return io.ReadAll(io.LimitReader(f, 4097))
}
