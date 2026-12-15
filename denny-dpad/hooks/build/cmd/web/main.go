// SPDX-License-Identifier: GPL-3.0-only
// Based on dpad by Sandeep Parekh (https://github.com/spar/dpad)
// This wrapper launches the unmodified upstream executable, never a shell.
package main

import (
	"crypto/rand"
	"encoding/hex"
	"log"
	"net/http"
	"net/url"
	"os"
	"os/exec"
	"strings"
	"sync"
	"time"

	"github.com/creack/pty"
	"github.com/gorilla/websocket"
)

var (
	slots   = make(chan struct{}, 4)
	tickets = map[string]time.Time{}
	lock    sync.Mutex
	upgrade = websocket.Upgrader{CheckOrigin: local, HandshakeTimeout: 5 * time.Second}
)

// Umbrel authenticates HTTP requests. Require an authenticated POST and a
// one-use ticket even if a reverse proxy handles WebSocket upgrades differently.
func local(r *http.Request) bool {
	origin := r.Header.Get("Origin")
	u, err := url.Parse(origin)
	if err != nil || u.Host == "" || u.User != nil || u.Path != "" || u.RawQuery != "" || u.Fragment != "" {
		return false
	}
	if u.Scheme != "https" && !(u.Scheme == "http" && u.Hostname() == "127.0.0.1") {
		return false
	}
	return strings.EqualFold(u.Host, r.Host) || strings.EqualFold(origin, os.Getenv("PUBLIC_ORIGIN"))
}

func ticket(w http.ResponseWriter, r *http.Request) {
	if !local(r) || r.Header.Get("X-Terminal") != "open" {
		http.Error(w, "Forbidden", 403)
		return
	}
	lock.Lock()
	defer lock.Unlock()
	now := time.Now()
	for k, end := range tickets {
		if now.After(end) {
			delete(tickets, k)
		}
	}
	if len(tickets) >= 32 || len(slots) == cap(slots) {
		http.Error(w, "Close another terminal and try again.", 429)
		return
	}
	var buf [32]byte
	rand.Read(buf[:])
	key := hex.EncodeToString(buf[:])
	tickets[key] = now.Add(20 * time.Second)
	w.Header().Set("Content-Type", "text/plain")
	w.Write([]byte(key))
}
func claim(key string) bool {
	lock.Lock()
	defer lock.Unlock()
	end := tickets[key]
	delete(tickets, key)
	return time.Now().Before(end)
}

type message struct {
	Ticket string `json:"ticket"`
	Data   string `json:"data"`
	Cols   uint16 `json:"cols"`
	Rows   uint16 `json:"rows"`
}

func (m message) size() *pty.Winsize {
	return &pty.Winsize{Cols: min(400, max(36, m.Cols)), Rows: min(140, max(10, m.Rows))}
}

func terminal(w http.ResponseWriter, r *http.Request) {
	if !local(r) {
		http.Error(w, "Forbidden", 403)
		return
	}
	ws, err := upgrade.Upgrade(w, r, nil)
	if err != nil {
		return
	}
	defer ws.Close()
	ws.SetReadLimit(16384)
	ws.SetReadDeadline(time.Now().Add(6 * time.Second))
	var first message
	if ws.ReadJSON(&first) != nil || !claim(first.Ticket) {
		return
	}
	select {
	case slots <- struct{}{}:
		defer func() { <-slots }()
	default:
		return
	}
	cmd := exec.Command("./dpad")
	cmd.Env = []string{"TERM=xterm-256color", "COLORTERM=truecolor", "LANG=C.UTF-8", "HOME=/nonexistent", "PATH=/nonexistent", "DPAD_CONFIG=./config.yaml", "DOCKER_HOST=unix:///bridge/docker.sock", "GOMAXPROCS=2"}
	pt, err := pty.StartWithSize(cmd, first.size())
	if err != nil {
		log.Print("Could not start terminal: ", err)
		return
	}
	defer func() { pt.Close(); cmd.Process.Kill(); cmd.Wait() }()
	go func() {
		defer ws.Close()
		buf := make([]byte, 32768)
		for {
			n, err := pt.Read(buf)
			if n > 0 {
				ws.SetWriteDeadline(time.Now().Add(12 * time.Second))
				if ws.WriteMessage(websocket.BinaryMessage, buf[:n]) != nil {
					return
				}
			}
			if err != nil {
				return
			}
		}
	}()
	// An idle client still sends heartbeats. Lost connections release the PTY.
	for {
		ws.SetReadDeadline(time.Now().Add(90 * time.Second))
		var m message
		if ws.ReadJSON(&m) != nil {
			return
		}
		if m.Cols != 0 && m.Rows != 0 {
			if pty.Setsize(pt, m.size()) != nil {
				return
			}
		}
		if m.Data != "" {
			if _, err = pt.WriteString(m.Data); err != nil {
				return
			}
		}
	}
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "health" {
		c := http.Client{Timeout: 3 * time.Second}
		r, err := c.Get("http://127.0.0.1:8080/health")
		if err != nil || r.StatusCode != 204 {
			os.Exit(1)
		}
		r.Body.Close()
		return
	}
	mux := http.NewServeMux()
	mux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) })
	mux.HandleFunc("POST /session", ticket)
	mux.HandleFunc("GET /terminal", terminal)
	mux.Handle("GET /", http.FileServer(http.Dir("web")))
	handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Security-Policy", "default-src 'self'; connect-src 'self' wss:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'; object-src 'none'")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Referrer-Policy", "no-referrer")
		mux.ServeHTTP(w, r)
	})
	server := http.Server{Addr: ":8080", Handler: handler, ReadHeaderTimeout: 5 * time.Second, IdleTimeout: 30 * time.Second, MaxHeaderBytes: 16384}
	log.Fatal(server.ListenAndServe())
}
