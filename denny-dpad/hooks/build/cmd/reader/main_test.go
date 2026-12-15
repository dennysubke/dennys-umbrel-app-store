package main

import (
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

type fake func(*http.Request) (*http.Response, error)

func (f fake) RoundTrip(r *http.Request) (*http.Response, error) { return f(r) }
func response(body string) *http.Response {
	return &http.Response{StatusCode: 200, Body: io.NopCloser(strings.NewReader(body))}
}

func TestOnlyExpectedReads(t *testing.T) {
	s := reader{fake(func(r *http.Request) (*http.Response, error) {
		t.Fatalf("unexpected request to engine: %s %s", r.Method, r.URL)
		return nil, nil
	})}
	for _, example := range []string{"POST /v1.52/containers/abc123456789/restart", "DELETE /containers/abc123456789", "GET /containers/abc123456789/archive", "GET /containers/abc123456789/export", "GET /containers/abc123456789/top", "GET /images/get", "GET /containers/json?filters=unknown", "GET /v1.52/containers/%2Fjson", "GET /secrets", "HEAD /containers/json", "GET /volumes/../secrets"} {
		method, path, _ := strings.Cut(example, " ")
		w := httptest.NewRecorder()
		s.ServeHTTP(w, httptest.NewRequest(method, path, nil))
		if w.Code != 403 {
			t.Fatalf("%s got %d", example, w.Code)
		}
	}
}

func TestReadProjection(t *testing.T) {
	s := reader{fake(func(r *http.Request) (*http.Response, error) {
		if len(r.Header) > 0 || r.Body != nil || r.URL.RawQuery != "all=1" {
			t.Fatal("request was not reconstructed")
		}
		return response(`[{"Id":"id","Names":["/web"],"Labels":{"com.docker.compose.project":"demo","password":"private"},"Command":"private","Mounts":[{"Source":"private"}],"Config":{"Env":["private"]},"State":{"Health":{"Log":["private"]}}}]`), nil
	})}
	r := httptest.NewRequest("GET", "/v1.52/containers/json?all=true&size=1", nil)
	r.Header.Set("Authorization", "private")
	w := httptest.NewRecorder()
	s.ServeHTTP(w, r)
	body := w.Body.String()
	if w.Code != 200 || strings.Contains(body, "private") || !strings.Contains(body, "demo") || !strings.Contains(body, "/web") {
		t.Fatal("unexpected summary")
	}
}
func TestStreamPolicy(t *testing.T) {
	s := reader{fake(func(r *http.Request) (*http.Response, error) {
		if r.URL.Path == "/events" {
			return response(`{"Type":"container","Action":"exec_create: private"}{"Type":"container","Action":"start","Actor":{"ID":"123","Attributes":{"name":"web","token":"private"}}}`), nil
		}
		if r.URL.Query().Get("tail") != "2000" || r.URL.Query().Has("details") {
			t.Fatal("unsafe log options")
		}
		return response("log line"), nil
	})}
	for _, path := range []string{"/events", "/containers/abc123456789/logs?details=1&tail=all"} {
		w := httptest.NewRecorder()
		s.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		if w.Code != 200 || strings.Contains(w.Body.String(), "private") || w.Body.Len() == 0 {
			t.Fatal("unexpected stream output")
		}
	}
}
