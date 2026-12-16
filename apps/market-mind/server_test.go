package main

import (
	"context"
	"time"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
)

const target = "127.0.0.1:17826"
const root = "http://" + target
const sample = `{"version":1,"active":"demo","accounts":{"demo":{}}}`

func send(h http.Handler, method, endpoint, content, rev, origin string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(method, root+endpoint, strings.NewReader(content))
	r.Header.Set("X-Market-Mind", "local")
	r.Header.Set("If-Match", rev)
	r.Header.Set("Origin", origin)
	r.Header.Set("Content-Type", "application/json")
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	return w
}

func TestLocalBoundary(t *testing.T) {
	h := handler(target, filepath.Join(t.TempDir(), "data.json"), make(chan struct{}, 1))
	for _, endpoint := range []string{"/api/state", "/api/stop", "/api/bot"} {
		if w := send(h, "POST", endpoint, "", "", "https://example.org"); w.Code != 403 {
			t.Fatal(w.Code)
		}
		r := httptest.NewRequest("GET", root+endpoint, nil)
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 403 {
			t.Fatal(w.Code)
		}
	}
	for _, path := range []string{"/server.go", "/assets/", "/api/anything", "/../go.mod"} {
		if w := send(h, "GET", path, "", "", ""); w.Code != 404 {
			t.Fatalf("%s status %d", path, w.Code)
		}
	}
	r := httptest.NewRequest("GET", "http://example.org/", nil)
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 403 {
		t.Fatal(w.Code)
	}
	if w := send(h, "GET", "/", "", "", ""); w.Code != 200 || !strings.Contains(w.Body.String(), "Market Mind") || w.Header().Get("Content-Security-Policy") == "" {
		t.Fatal("missing UI")
	}
}

func TestPersistenceAndStaleTabs(t *testing.T) {
	f := filepath.Join(t.TempDir(), "account.json")
	h := handler(target, f, nil)
	fresh := send(h, "GET", "/api/state", "", "", "")
	if fresh.Body.String() != "null" {
		t.Fatal(fresh.Body.String())
	}
	rev := fresh.Header().Get("ETag")
	for _, invalid := range []string{"", "BAD", "[]", "{}", `{"version":1,"accounts":{}}`} {
		if w := send(h, "PUT", "/api/state", invalid, rev, root); w.Code != 400 {
			t.Fatal(w.Code)
		}
	}
	var wg sync.WaitGroup
	result := make(chan int, 2)
	for i := 0; i < 2; i++ {
		wg.Add(1)
		go func() { defer wg.Done(); result <- send(h, "PUT", "/api/state", sample, rev, root).Code }()
	}
	wg.Wait()
	first, second := <-result, <-result
	if !(first == 204 && second == 412 || first == 412 && second == 204) {
		t.Fatal(first, second)
	}
	h = handler(target, f, nil)
	current := send(h, "GET", "/api/state", "", "", "")
	if current.Body.String() != sample || current.Header().Get("ETag") == rev {
		t.Fatal("saved state was lost")
	}
	if w := send(h, "PUT", "/api/state", sample, current.Header().Get("ETag"), ""); w.Code != 403 {
		t.Fatal(w.Code)
	}
	if w := send(h, "PUT", "/api/state", strings.ReplaceAll(sample, "demo", "practice"), current.Header().Get("ETag"), root); w.Code != 204 {
		t.Fatal(w.Code)
	}
}

func TestDamagedFilePreserved(t *testing.T) {
	f := filepath.Join(t.TempDir(), "account.json")
	if err := os.WriteFile(f, []byte("broken"), 0600); err != nil {
		t.Fatal(err)
	}
	h := handler(target, f, nil)
	if w := send(h, "GET", "/api/state", "", "", ""); w.Code != 500 {
		t.Fatal(w.Code)
	}
	if w := send(h, "PUT", "/api/state", sample, revision([]byte("broken")), root); w.Code != 500 {
		t.Fatal(w.Code)
	}
	if b, _ := os.ReadFile(f); string(b) != "broken" {
		t.Fatal("damaged account overwritten")
	}
}

func TestBotJoinWaitsForCleanup(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	cleaning := make(chan struct{})
	release := make(chan struct{})
	joined := make(chan struct{})
	var once sync.Once
	unblock := func() { once.Do(func(){ close(release) }) }
	defer unblock()
	defer cancel()
	done := startBotLoop(func(){
		<-ctx.Done()
		close(cleaning)
		<-release
	})
	go func(){ stopAndJoinBot(cancel, done); close(joined) }()
	select {
	case <-cleaning:
	case <-time.After(time.Second): t.Fatal("worker did not receive cancellation")
	}
	select {
	case <-joined: t.Fatal("returned before cleanup")
	default:
	}
	unblock()
	select {
	case <-joined:
	case <-time.After(time.Second): t.Fatal("cleanup not joined")
	}
}
