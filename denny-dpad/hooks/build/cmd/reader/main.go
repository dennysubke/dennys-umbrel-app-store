// The reader is the only process with a host socket. It has no network.
// SPDX-License-Identifier: GPL-3.0-only
package main

import (
	"context"
	"encoding/json"
	"io"
	"log"
	"net"
	"net/http"
	"net/url"
	"os"
	"regexp"
	"strconv"
	"time"
)

const localSocket = "/bridge/docker.sock"

func transport(path string) *http.Transport {
	return &http.Transport{
		DialContext: func(ctx context.Context, _, _ string) (net.Conn, error) {
			return (&net.Dialer{Timeout: 4 * time.Second}).DialContext(ctx, "unix", path)
		},
		ResponseHeaderTimeout: 15 * time.Second, DisableCompression: true, IdleConnTimeout: 20 * time.Second,
	}
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "health" {
		c := http.Client{Transport: transport(localSocket), Timeout: 3 * time.Second}
		r, err := c.Head("http://engine/_ping")
		if err != nil || r.StatusCode != 200 {
			os.Exit(1)
		}
		r.Body.Close()
		return
	}
	if err := os.Remove(localSocket); err != nil && !os.IsNotExist(err) {
		log.Fatal(err)
	}
	listener, err := net.Listen("unix", localSocket)
	if err != nil {
		log.Fatal(err)
	}
	// The shared volume belongs to this project only. The client runs as uid 1000.
	if err = os.Chmod(localSocket, 0666); err != nil {
		log.Fatal(err)
	}
	server := http.Server{Handler: reader{transport("/var/run/docker.sock")}, ReadHeaderTimeout: 5 * time.Second, MaxHeaderBytes: 8192, IdleTimeout: 30 * time.Second}
	log.Fatal(server.Serve(listener))
}

type reader struct{ engine http.RoundTripper }

var (
	version   = regexp.MustCompile(`^/v1\.[0-9]{2}/`)
	container = regexp.MustCompile(`^/containers/[0-9a-f]{12,64}/(json|stats|logs)$`)
	image     = regexp.MustCompile(`^/images/sha256:[0-9a-f]{64}/(json|history)$`)
	network   = regexp.MustCompile(`^/networks/[0-9a-f]{12,64}$`)
	volume    = regexp.MustCompile(`^/volumes/[a-zA-Z0-9][a-zA-Z0-9_.-]{0,254}$`)
	health    = regexp.MustCompile(`^\{"health":\["(healthy|unhealthy|starting)"\]\}$`)
	event     = regexp.MustCompile(`^(create|start|stop|restart|die|destroy|pause|unpause|rename|health_status(: (healthy|unhealthy|starting))?|oom|kill|update)$`)
	since     = regexp.MustCompile(`^[0-9]{1,12}(\.[0-9]{1,9})?$`)
)

func enabled(s string) bool { return s == "1" || s == "true" }

// Only canonical paths are matched. Construct a new request with known query
// parameters. Never pass on request bodies, headers, methods or arbitrary URLs.
func route(path string, input url.Values) (string, url.Values) {
	q := url.Values{}
	switch path {
	case "/_ping", "/info", "/version", "/images/json", "/volumes", "/networks":
		return path, q
	case "/containers/json":
		if enabled(input.Get("all")) {
			q.Set("all", "1")
		}
		if f := input.Get("filters"); f != "" {
			if !health.MatchString(f) {
				return "", nil
			}
			q.Set("filters", f)
		}
		return path, q
	case "/events":
		q.Set("filters", `{"type":["container"],"event":["create","start","stop","restart","die","destroy","pause","unpause","rename","health_status","oom","kill","update"]}`)
		return path, q
	}
	if m := container.FindStringSubmatch(path); m != nil {
		switch m[1] {
		case "stats":
			if stream := input.Get("stream"); stream == "0" || stream == "false" {
				q.Set("stream", "0")
			}
		case "logs":
			for _, key := range []string{"stdout", "stderr", "timestamps", "follow"} {
				if enabled(input.Get(key)) {
					q.Set(key, "1")
				}
			}
			if ts := input.Get("since"); since.MatchString(ts) {
				q.Set("since", ts)
			}
			n, err := strconv.Atoi(input.Get("tail"))
			if err != nil || n < 0 || n > 2000 {
				n = 2000
			}
			q.Set("tail", strconv.Itoa(n))
		}
		return "container-" + m[1], q
	}
	if m := image.FindStringSubmatch(path); m != nil {
		return "image-" + m[1], q
	}
	if network.MatchString(path) {
		return "network", q
	}
	if volume.MatchString(path) {
		return "volume", q
	}
	return "", nil
}

func reject(w http.ResponseWriter, status int) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	if status == 403 {
		io.WriteString(w, `{"message":"Unavailable in the read-only Umbrel monitor"}`)
	} else {
		io.WriteString(w, `{"message":"Docker data unavailable"}`)
	}
}

func (s reader) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	path := version.ReplaceAllString(r.URL.Path, "/")
	kind, q := route(path, r.URL.Query())
	if kind == "" || (r.Method != "GET" && !(r.Method == "HEAD" && kind == "/_ping")) ||
		r.ContentLength != 0 || len(r.TransferEncoding) != 0 || r.URL.IsAbs() || r.URL.RawPath != "" || r.Header.Get("Upgrade") != "" {
		reject(w, 403)
		return
	}
	req, err := http.NewRequestWithContext(r.Context(), r.Method, "http://engine"+r.URL.Path, nil)
	if err != nil {
		reject(w, 403)
		return
	}
	req.URL.RawQuery = q.Encode()
	res, err := s.engine.RoundTrip(req)
	if err != nil {
		reject(w, 502)
		return
	}
	defer res.Body.Close()
	if res.StatusCode != 200 {
		reject(w, res.StatusCode)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	switch kind {
	case "/_ping":
		for _, k := range []string{"Api-Version", "Ostype"} {
			if v := res.Header.Get(k); v != "" {
				w.Header().Set(k, v)
			}
		}
		w.Header().Set("Content-Type", "text/plain")
		w.WriteHeader(200)
		if r.Method == "GET" {
			io.WriteString(w, "OK")
		}
	case "container-stats", "container-logs":
		// Keep Docker's log multiplexing headers intact. Logs can contain secrets.
		if kind == "container-logs" {
			w.Header().Set("Content-Type", "application/vnd.docker.raw-stream")
		}
		flush := http.NewResponseController(w)
		flush.Flush()
		buf := make([]byte, 32768)
		for {
			n, err := res.Body.Read(buf)
			if n > 0 {
				if _, e := w.Write(buf[:n]); e != nil || flush.Flush() != nil {
					return
				}
			}
			if err != nil {
				return
			}
		}
	case "/events":
		dec := json.NewDecoder(res.Body)
		dec.UseNumber()
		enc := json.NewEncoder(w)
		flush := http.NewResponseController(w)
		flush.Flush()
		for {
			var m object
			if dec.Decode(&m) != nil {
				return
			}
			action, _ := m["Action"].(string)
			if m["Type"] != "container" || !event.MatchString(action) {
				continue
			}
			item := pick(m, "Type Action time timeNano scope")
			actor := obj(m["Actor"])
			item["Actor"] = object{"ID": actor["ID"], "Attributes": pick(actor["Attributes"], "name image exitCode signal "+compose)}
			if enc.Encode(item) != nil || flush.Flush() != nil {
				return
			}
		}
	default:
		var raw any
		dec := json.NewDecoder(io.LimitReader(res.Body, 32<<20))
		dec.UseNumber()
		if dec.Decode(&raw) != nil {
			reject(w, 502)
			return
		}
		json.NewEncoder(w).Encode(project(kind, raw))
	}
}
