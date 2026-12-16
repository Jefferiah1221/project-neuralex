// Market Mind serves the embedded paper simulator on this device only.
package main

import (
	"bytes"
	"context"
	"crypto/sha256"
	"embed"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"io/fs"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"os/signal"
	"path/filepath"
	"runtime"
	"strconv"
	"time"

	"marketmind.local/desktop/internal/paper"
)

//go:embed web
var files embed.FS

const maxSize = 12 << 20

type storage struct {
	file   string
	access chan struct{}
}

func newStorage(path string) *storage {
	return &storage{file: path, access: make(chan struct{}, 1)}
}

func revision(b []byte) string { return fmt.Sprintf("%q", fmt.Sprintf("%x", sha256.Sum256(b))) }

func save(path string, data []byte) error {
	f, err := os.CreateTemp(filepath.Dir(path), ".account-*")
	if err != nil {
		return err
	}
	defer os.Remove(f.Name())
	if _, err = f.Write(data); err == nil {
		err = f.Sync()
	}
	if e := f.Close(); err == nil {
		err = e
	}
	if err != nil {
		return err
	}
	return os.Rename(f.Name(), path)
}

func (s *storage) state(w http.ResponseWriter, r *http.Request) {
	if r.Method != http.MethodGet && r.Method != http.MethodPut {
		http.Error(w, "Method not supported", 405)
		return
	}
	var next []byte
	var err error
	if r.Method == http.MethodPut {
		if r.Header.Get("Content-Type") != "application/json" {
			http.Error(w, "Expected JSON", 415)
			return
		}
		next, err = io.ReadAll(http.MaxBytesReader(w, r.Body, maxSize))
		if err != nil {
			http.Error(w, "Account exceeds local storage limit", 413)
			return
		}
		next = bytes.TrimSpace(next)
		var check struct {
			Version  int
			Active   string
			Accounts map[string]json.RawMessage
		}
		if len(next) == 0 || next[0] != '{' || json.Unmarshal(next, &check) != nil || check.Version != 1 || len(check.Accounts[check.Active]) == 0 {
			http.Error(w, "Invalid account", 400)
			return
		}
	}
	s.access <- struct{}{}
	defer func() { <-s.access }()
	b, err := os.ReadFile(s.file)
	if os.IsNotExist(err) {
		b = []byte("null")
	} else if err != nil || !json.Valid(b) {
		http.Error(w, "Unable to open local account. The saved file has been preserved.", 500)
		return
	}
	if r.Method == http.MethodPut {
		if r.Header.Get("If-Match") != revision(b) {
			http.Error(w, "Another tab has changed the account. Reload before continuing.", 412)
			return
		}
		if err := save(s.file, next); err != nil {
			http.Error(w, "Cannot save local account", 500)
			return
		}
		b = next
	}
	w.Header().Set("ETag", revision(b))
	w.Header().Set("Content-Type", "application/json")
	if r.Method == http.MethodPut {
		w.WriteHeader(204)
		return
	}
	w.Write(b)
}

func handler(addr, file string, stop chan<- struct{}) http.Handler {
	return serveWithBot(addr, file, stop, paper.Open(context.Background(), filepath.Join(filepath.Dir(file), "paper-bot.json"), save))
}
func serveWithBot(addr, file string, stop chan<- struct{}, bot *paper.Worker) http.Handler {
	web, err := fs.Sub(files, "web")
	if err != nil {
		panic(err)
	}
	assets := http.FileServerFS(web)
	db := newStorage(file)
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		h := w.Header()
		h.Set("Cache-Control", "no-store")
		h.Set("X-Content-Type-Options", "nosniff")
		h.Set("Referrer-Policy", "no-referrer")
		h.Set("X-Frame-Options", "DENY")
		h.Set("Content-Security-Policy", "default-src 'none'; connect-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
		origin := r.Header.Get("Origin")
		if r.Host != addr || (origin != "" && origin != "http://"+addr) {
			http.Error(w, "Local access only", 403)
			return
		}
		switch r.URL.Path {
		case "/api/ping":
			if r.Method != http.MethodGet {
				http.Error(w, "Method not supported", 405)
				return
			}
			io.WriteString(w, "market-mind-local-v1")
		case "/api/state", "/api/stop", "/api/bot":
			if r.Header.Get("X-Market-Mind") != "local" || (r.Method != http.MethodGet && origin != "http://"+addr) {
				http.Error(w, "Use Market Mind locally", 403)
				return
			}
			if r.URL.Path == "/api/bot" {
				bot.ServeHTTP(w, r)
				return
			}
			if r.URL.Path == "/api/state" {
				db.state(w, r)
				return
			}
			if r.Method != http.MethodPost {
				http.Error(w, "Method not supported", 405)
				return
			}
			w.WriteHeader(204)
			select {
			case stop <- struct{}{}:
			default:
			}
		default:
			if r.Method != http.MethodGet && r.Method != http.MethodHead {
				http.Error(w, "Method not supported", 405)
				return
			}
			if path := r.URL.Path; path != "/" {
				stat, err := fs.Stat(web, path[1:])
				if err != nil || stat.IsDir() {
					http.NotFound(w, r)
					return
				}
			}
			assets.ServeHTTP(w, r)
		}
	})
}

func launch(location string) {
	var p *exec.Cmd
	switch runtime.GOOS {
	case "darwin":
		p = exec.Command("/usr/bin/open", location)
	case "windows":
		p = exec.Command(filepath.Join(os.Getenv("SystemRoot"), "System32", "rundll32.exe"), "url.dll,FileProtocolHandler", location)
	default:
		p = exec.Command("xdg-open", location)
	}
	if err := p.Run(); err != nil {
		displayProblem("Open " + location + " in your browser.")
	}
}

func existing(addr string) bool {
	c := http.Client{Timeout: 700 * time.Millisecond, Transport: &http.Transport{}, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	resp, err := c.Get("http://" + addr + "/api/ping")
	if err != nil {
		return false
	}
	defer resp.Body.Close()
	body, _ := io.ReadAll(io.LimitReader(resp.Body, 64))
	return resp.StatusCode == 200 && string(body) == "market-mind-local-v1"
}

func startBotLoop(loop func()) <-chan struct{} {
	done := make(chan struct{})
	go func() { defer close(done); loop() }()
	return done
}
func stopAndJoinBot(cancel context.CancelFunc, done <-chan struct{}) {
	cancel()
	<-done
}
func start() error {
	dir, err := os.UserConfigDir()
	if runtime.GOOS == "windows" && os.Getenv("LOCALAPPDATA") != "" {
		dir = os.Getenv("LOCALAPPDATA")
		err = nil
	}
	if err != nil {
		return errors.New("Market Mind could not find your account folder.")
	}
	dir = filepath.Join(dir, "Market Mind Bot")
	if override := os.Getenv("MARKET_MIND_HOME"); override != "" {
		dir = override
	}
	if err = os.MkdirAll(dir, 0700); err != nil {
		return errors.New("Market Mind could not create its data folder. Check your storage and permissions.")
	}
	port := 17827
	if s := os.Getenv("MARKET_MIND_PORT"); s != "" {
		port, err = strconv.Atoi(s)
		if err != nil || port < 0 || port > 65535 {
			return errors.New("Invalid local port. Check MARKET_MIND_PORT.")
		}
	}
	addr := net.JoinHostPort("127.0.0.1", strconv.Itoa(port))
	auto := os.Getenv("MARKET_MIND_NO_OPEN") != "1"
	listener, err := net.Listen("tcp4", addr)
	if err != nil {
		if existing(addr) {
			if auto {
				launch("http://" + addr + "/")
			}
			return nil
		}
		return errors.New("Local port unavailable. Close the program using " + addr + " or choose another with MARKET_MIND_PORT.")
	}
	defer listener.Close()
	addr = listener.Addr().String()
	link := url.URL{Scheme: "http", Host: addr, Path: "/"}
	stop := make(chan struct{}, 1)
	done := make(chan os.Signal, 1)
	signal.Notify(done, os.Interrupt)
	defer signal.Stop(done)
	workerCtx, stopBot := context.WithCancel(context.Background())
	bot := paper.Open(workerCtx, filepath.Join(dir, "paper-bot.json"), save)
	workerDone := startBotLoop(bot.Loop)
	defer stopAndJoinBot(stopBot, workerDone)
	srv := &http.Server{BaseContext: func(net.Listener) context.Context { return workerCtx }, Handler: serveWithBot(addr, filepath.Join(dir, "account.json"), stop, bot), ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout: 12 * time.Second, WriteTimeout: 15 * time.Second, IdleTimeout: 45 * time.Second, MaxHeaderBytes: 16384}
	failed := make(chan error, 1)
	go func() {
		if e := srv.Serve(listener); e != nil && e != http.ErrServerClosed {
			failed <- e
		}
	}()
	fmt.Println("Market Mind | Local paper trading")
	fmt.Println(link.String())
	fmt.Println("Keep this window open. To stop, use Settings in Market Mind or press Ctrl+C.")
	if auto {
		go launch(link.String())
	}
	var serveErr error
	select {
	case <-done:
	case <-stop:
	case serveErr = <-failed:
	}
	stopBot()
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	shutdownErr := srv.Shutdown(ctx)
	if shutdownErr != nil {
		shutdownErr = errors.Join(shutdownErr, srv.Close())
	}
	// The deferred join must finish even on server errors. Connected adapters
	// are disabled; a blocked OS disk operation could still delay shutdown.
	return errors.Join(serveErr, shutdownErr)
}

// Let Finder launch a fresh opener when the last browser tab has been closed.
// The worker is independent of the short-lived application instance.
func main() {
	if runtime.GOOS == "darwin" && os.Getenv("MARKET_MIND_NO_OPEN") != "1" && len(os.Args) == 1 {
		if self, err := os.Executable(); err == nil {
			p := exec.Command(self, "--serve")
			if p.Start() == nil {
				return
			}
		}
	}
	if e := start(); e != nil {
		if os.Getenv("MARKET_MIND_NO_OPEN") == "1" {
			log.Fatal(e)
		}
		displayProblem(e.Error())
		os.Exit(1)
	}
}
