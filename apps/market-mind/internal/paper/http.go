package paper

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"

	"marketmind.local/desktop/internal/robot"
)

func problem(w http.ResponseWriter, code int, msg string) {
	w.WriteHeader(code)
	json.NewEncoder(w).Encode(map[string]string{"error": msg})
}

// The desktop router requires the local Host, same-origin writes and custom
// app header before dispatch. No browser-selected host, API key or path.
func (w *Worker) ServeHTTP(out http.ResponseWriter, req *http.Request) {
	out.Header().Set("Content-Type", "application/json")
	switch req.Method {
	case http.MethodGet:
	case http.MethodPost:
		if req.Header.Get("Content-Type") != "application/json" {
			problem(out, 415, "Expected a JSON command.")
			return
		}
		var cmd robot.Command
		dec := json.NewDecoder(http.MaxBytesReader(out, req.Body, 1<<20))
		dec.DisallowUnknownFields()
		if dec.Decode(&cmd) != nil || dec.Decode(new(any)) != io.EOF {
			problem(out, 400, "Invalid paper command.")
			return
		}
		if err := w.Execute(req.Context(), cmd); err != nil {
			problem(out, 409, err.Error())
			return
		}
	default:
		problem(out, 405, "Method not supported.")
		return
	}
	w.mu.Lock()
	if w.blocked != nil {
		msg := w.blocked.Error()
		w.mu.Unlock()
		problem(out, 500, msg)
		return
	}
	tag := fmt.Sprintf("\"%s-%d\"", w.state.ID, w.state.Rev)
	out.Header().Set("ETag", tag)
	if req.Method == http.MethodGet && req.Header.Get("If-None-Match") == tag {
		w.mu.Unlock()
		out.WriteHeader(304)
		return
	}
	data, _ := json.Marshal(map[string]any{"session": w.state, "features": map[string]any{
		"gemini": clientPath("agy") != "" && geminiName() != "", "geminiModel": geminiName(),
		"alpaca": hasAlpaca(), "local": localName(), "port": localPort(), "codex": codexPath() != "", "desktop": true,
	}})
	w.mu.Unlock()
	out.Write(data)
}
