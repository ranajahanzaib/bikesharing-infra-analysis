package main

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"testing"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

func TestAtlasReturnsExplicitSyntheticDataset(t *testing.T) {
	r := httptest.NewRequest("GET", "/api/v1/atlas", nil)
	w := httptest.NewRecorder()
	newHandler().ServeHTTP(w, r)
	var got dataset
	if err := json.Unmarshal(w.Body.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	if len(got.Stations) != 5 || len(got.Segments) != 4 {
		t.Fatalf("unexpected fixture size: %d stations, %d segments", len(got.Stations), len(got.Segments))
	}
	if got.Label == "" {
		t.Fatal("demo must disclose its synthetic status")
	}
}

func TestAtlasFiltersAndRejectsInvalidThreshold(t *testing.T) {
	handler := newHandler()
	w := httptest.NewRecorder()
	handler.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/atlas?q=central&min_trips=200", nil))
	var got dataset
	if err := json.Unmarshal(w.Body.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	if w.Code != http.StatusOK || len(got.Stations) != 1 || got.Stations[0].ID != "D-03" {
		t.Fatalf("unexpected filtered response: status %d, %+v", w.Code, got.Stations)
	}
	w = httptest.NewRecorder()
	handler.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/atlas?min_trips=nope", nil))
	if w.Code != http.StatusBadRequest {
		t.Fatalf("expected 400 for invalid threshold, got %d", w.Code)
	}
}

func TestDemoMetadataAndOverviewAreExplicit(t *testing.T) {
	server := newHandler()
	for _, path := range []string{"/api/v1/datasets", "/api/v1/coverage", "/api/v1/data-quality", "/api/v1/overview", "/api/v1/filters", "/api/v1/health", "/api/v1/ready"} {
		w := httptest.NewRecorder()
		server.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		if w.Code != http.StatusOK {
			t.Errorf("%s returned %d", path, w.Code)
		}
	}
	w := httptest.NewRecorder()
	server.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/api/v1/overview", nil))
	var got map[string]any
	if err := json.Unmarshal(w.Body.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	if got["evidence_quality"] != "synthetic_demo" || got["illustrative_trip_count"] != float64(958) {
		t.Fatalf("unexpected computed overview: %#v", got)
	}
}

func TestUnknownAPIRouteAndMethodReturnStructuredErrors(t *testing.T) {
	server := newHandler()
	for _, tc := range []struct {
		method, path string
		status       int
	}{{http.MethodGet, "/api/v1/nope", http.StatusNotFound}, {http.MethodPost, "/api/v1/atlas", http.StatusMethodNotAllowed}} {
		w := httptest.NewRecorder()
		server.ServeHTTP(w, httptest.NewRequest(tc.method, tc.path, nil))
		if w.Code != tc.status {
			t.Errorf("%s %s: got %d, want %d", tc.method, tc.path, w.Code, tc.status)
		}
		var body map[string]any
		if err := json.Unmarshal(w.Body.Bytes(), &body); err != nil {
			t.Errorf("error response is not JSON: %v", err)
		}
	}
}

func TestFilteringDoesNotMutateSharedDemoFixture(t *testing.T) {
	server := newHandler()
	w := httptest.NewRecorder()
	server.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/api/v1/atlas?min_trips=200", nil))
	w = httptest.NewRecorder()
	server.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/api/v1/atlas", nil))
	var got dataset
	if err := json.Unmarshal(w.Body.Bytes(), &got); err != nil {
		t.Fatal(err)
	}
	if len(got.Stations) != 5 {
		t.Fatalf("filter request mutated shared fixture: got %d stations", len(got.Stations))
	}
}

func TestRootIsNotAnAPIRoute(t *testing.T) {
	w := httptest.NewRecorder()
	securityHeaders(newHandler()).ServeHTTP(w, httptest.NewRequest("GET", "/", nil))
	if w.Code != http.StatusNotFound {
		t.Fatalf("expected API-only server to return 404 at root, got %d", w.Code)
	}
	if got := w.Header().Get("X-Content-Type-Options"); got != "nosniff" {
		t.Fatalf("expected security header, got %q", got)
	}
}

func TestReadinessChecksConfiguredDatabase(t *testing.T) {
	connectionString := os.Getenv("DATABASE_URL")
	if connectionString == "" {
		t.Skip("DATABASE_URL is not configured")
	}
	pool, err := pgxpool.New(context.Background(), connectionString)
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()

	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	if err := pool.Ping(ctx); err != nil {
		t.Fatal(err)
	}
	w := httptest.NewRecorder()
	newHandler(pool).ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/api/v1/ready", nil))
	if w.Code != http.StatusOK {
		t.Fatalf("expected ready response, got %d", w.Code)
	}
	var body map[string]any
	if err := json.Unmarshal(w.Body.Bytes(), &body); err != nil {
		t.Fatal(err)
	}
	if body["database"] != "ready" {
		t.Fatalf("database readiness was not reported: %#v", body)
	}
}
