package main

import (
	"net/http/httptest"
	"testing"
	"time"
)

func TestOneUseSession(t *testing.T) {
	t.Setenv("PUBLIC_ORIGIN", "https://umbrel.local:18282")
	for _, origin := range []string{"", "https://other.invalid", "http://umbrel.local:18282", "https://umbrel.local:18282"} {
		req := httptest.NewRequest("POST", "/session", nil)
		req.Header.Set("Origin", origin)
		req.Header.Set("X-Terminal", "open")
		w := httptest.NewRecorder()
		ticket(w, req)
		if origin == "https://umbrel.local:18282" {
			key := w.Body.String()
			if w.Code != 200 || len(key) != 64 || !claim(key) || claim(key) {
				t.Fatal("ticket must be usable exactly once")
			}
		} else if w.Code != 403 {
			t.Fatal("accepted wrong origin")
		}
	}
	tickets["old"] = time.Now().Add(-1 * time.Minute)
	if claim("old") {
		t.Fatal("expired ticket accepted")
	}
}
