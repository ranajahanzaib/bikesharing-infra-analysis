package main

import (
	"context"
	"encoding/json"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"strings"
	"syscall"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

type station struct {
	ID          string  `json:"id"`
	Name        string  `json:"name"`
	X           float64 `json:"x"`
	Y           float64 `json:"y"`
	Trips       int     `json:"trips"`
	ProtectedKm float64 `json:"protected_km"`
	Connected   bool    `json:"connected"`
}
type segment struct {
	A     string `json:"a"`
	B     string `json:"b"`
	Class string `json:"class"`
}
type metadata struct {
	DatasetSnapshot  string   `json:"dataset_snapshot"`
	AnalysisVersion  string   `json:"analysis_version"`
	EffectiveDate    *string  `json:"effective_date"`
	CoverageStart    *string  `json:"coverage_start"`
	CoverageEnd      *string  `json:"coverage_end"`
	SampleSize       int      `json:"sample_size"`
	MetricDefinition string   `json:"metric_definition"`
	EvidenceQuality  string   `json:"evidence_quality"`
	Warnings         []string `json:"warnings"`
}
type dataset struct {
	Label       string    `json:"label"`
	Description string    `json:"description"`
	Metadata    metadata  `json:"metadata"`
	Stations    []station `json:"stations"`
	Segments    []segment `json:"segments"`
}

var warnings = []string{
	"No real BIXI or OpenStreetMap data are loaded.",
	"Station positions are schematic and not geographically accurate.",
	"Origin-destination activity does not describe paths ridden.",
	"Graph connectivity does not measure safety.",
}

// This deterministic fixture exists only to exercise the demo application.
var demo = dataset{
	Label:       "SYNTHETIC DEMONSTRATION — NOT OBSERVED BIXI OR OSM DATA",
	Description: "Illustrative values and schematic locations only. No real research results are represented.",
	Metadata:    metadata{DatasetSnapshot: "synthetic-demo-v1", AnalysisVersion: "demo-1", SampleSize: 5, MetricDefinition: "All counts, infrastructure lengths, station positions, and graph labels are illustrative fixture values; none are observed measurements.", EvidenceQuality: "synthetic_demo", Warnings: warnings},
	Stations: []station{
		{ID: "D-01", Name: "Canal West (demo)", X: 116, Y: 180, Trips: 184, ProtectedKm: 2.4, Connected: true},
		{ID: "D-02", Name: "Market North (demo)", X: 246, Y: 105, Trips: 231, ProtectedKm: 1.8, Connected: true},
		{ID: "D-03", Name: "Central Loop (demo)", X: 334, Y: 222, Trips: 305, ProtectedKm: 3.1, Connected: true},
		{ID: "D-04", Name: "Park East (demo)", X: 470, Y: 137, Trips: 96, ProtectedKm: .7, Connected: false},
		{ID: "D-05", Name: "River South (demo)", X: 535, Y: 270, Trips: 142, ProtectedKm: 1.2, Connected: true},
	},
	Segments: []segment{{"D-01", "D-02", "protected"}, {"D-02", "D-03", "painted"}, {"D-03", "D-05", "protected"}, {"D-01", "D-03", "shared"}},
}

func main() {
	addr := os.Getenv("VELOATLAS_ADDR")
	if addr == "" {
		addr = ":8080"
	}
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	var pool *pgxpool.Pool
	if connectionString := os.Getenv("DATABASE_URL"); connectionString != "" {
		config, err := pgxpool.ParseConfig(connectionString)
		if err != nil {
			logger.Error("invalid database configuration", "error", err)
			os.Exit(1)
		}
		pool, err = pgxpool.NewWithConfig(context.Background(), config)
		if err != nil {
			logger.Error("database connection failed", "error", err)
			os.Exit(1)
		}
		ctx, done := context.WithTimeout(context.Background(), 5*time.Second)
		defer done()
		if err := pool.Ping(ctx); err != nil {
			pool.Close()
			logger.Error("database is unavailable", "error", err)
			os.Exit(1)
		}
		defer pool.Close()
	}
	srv := &http.Server{Addr: addr, Handler: securityHeaders(newHandler(pool)), ReadHeaderTimeout: 5 * time.Second, IdleTimeout: 60 * time.Second}
	stop, cancel := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer cancel()
	go func() {
		<-stop.Done()
		ctx, done := context.WithTimeout(context.Background(), 10*time.Second)
		defer done()
		if err := srv.Shutdown(ctx); err != nil {
			logger.Error("graceful shutdown failed", "error", err)
		}
	}()
	logger.Info("VeloAtlas demonstration server starting", "address", addr)
	if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		logger.Error("server stopped", "error", err)
		os.Exit(1)
	}
}

func newHandler(pools ...*pgxpool.Pool) http.Handler {
	mux := http.NewServeMux()
	var pool *pgxpool.Pool
	if len(pools) > 0 {
		pool = pools[0]
	}
	health := func(w http.ResponseWriter, r *http.Request) {
		if !getOnly(w, r) {
			return
		}
		writeJSON(w, map[string]any{"status": "ok", "service": "veloatlas-api", "mode": "synthetic_demo"})
	}
	mux.HandleFunc("/api/health", health)
	mux.HandleFunc("/api/v1/health", health)
	mux.HandleFunc("/api/v1/ready", func(w http.ResponseWriter, r *http.Request) {
		if !getOnly(w, r) {
			return
		}
		if pool == nil {
			writeJSON(w, map[string]any{"status": "ok", "service": "veloatlas-api", "mode": "synthetic_demo", "database": "not_configured"})
			return
		}
		ctx, cancel := context.WithTimeout(r.Context(), 2*time.Second)
		defer cancel()
		if err := pool.Ping(ctx); err != nil {
			writeError(w, http.StatusServiceUnavailable, "database_unavailable", "Configured database is not ready")
			return
		}
		writeJSON(w, map[string]any{"status": "ok", "service": "veloatlas-api", "mode": "synthetic_demo", "database": "ready"})
	})
	mux.HandleFunc("/api/v1/datasets", func(w http.ResponseWriter, r *http.Request) {
		if !getOnly(w, r) {
			return
		}
		writeJSON(w, map[string]any{"datasets": []map[string]any{{"id": demo.Metadata.DatasetSnapshot, "kind": "synthetic_demo", "observed": false, "record_count": len(demo.Stations), "effective_date": nil, "coverage_start": nil, "coverage_end": nil}}, "warnings": warnings})
	})
	mux.HandleFunc("/api/v1/coverage", func(w http.ResponseWriter, r *http.Request) {
		if !getOnly(w, r) {
			return
		}
		writeJSON(w, map[string]any{"observed_data_available": false, "coverage_start": nil, "coverage_end": nil, "effective_date": nil, "message": "Coverage dates are unavailable because no observed datasets are loaded."})
	})
	mux.HandleFunc("/api/v1/data-quality", func(w http.ResponseWriter, r *http.Request) {
		if !getOnly(w, r) {
			return
		}
		writeJSON(w, map[string]any{"status": "not_applicable", "observed_record_count": 0, "synthetic_fixture_record_count": len(demo.Stations), "message": "Data quality metrics are not computed for the illustrative fixture."})
	})
	mux.HandleFunc("/api/v1/overview", func(w http.ResponseWriter, r *http.Request) {
		if !getOnly(w, r) {
			return
		}
		writeJSON(w, overview(demo.Stations))
	})
	mux.HandleFunc("/api/v1/filters", func(w http.ResponseWriter, r *http.Request) {
		if !getOnly(w, r) {
			return
		}
		writeJSON(w, map[string]any{"activity_threshold": map[string]any{"minimum": 0, "maximum": maxTrips(demo.Stations), "unit": "illustrative trips per fixture station"}, "infrastructure_classes": []string{"protected", "painted", "shared"}, "time_filters_available": false})
	})
	mux.HandleFunc("/api/v1/atlas", func(w http.ResponseWriter, r *http.Request) {
		if !getOnly(w, r) {
			return
		}
		out := demo
		out.Stations = append([]station(nil), demo.Stations...)
		q := strings.ToLower(strings.TrimSpace(r.URL.Query().Get("q")))
		if q != "" {
			out.Stations = nil
			for _, s := range demo.Stations {
				if strings.Contains(strings.ToLower(s.Name), q) || strings.Contains(strings.ToLower(s.ID), q) {
					out.Stations = append(out.Stations, s)
				}
			}
		}
		if raw := r.URL.Query().Get("min_trips"); raw != "" {
			min, err := strconv.Atoi(raw)
			if err != nil || min < 0 {
				writeError(w, http.StatusBadRequest, "invalid_query", "min_trips must be a non-negative integer")
				return
			}
			filtered := out.Stations[:0]
			for _, s := range out.Stations {
				if s.Trips >= min {
					filtered = append(filtered, s)
				}
			}
			out.Stations = filtered
		}
		out.Metadata.SampleSize = len(out.Stations)
		writeJSON(w, out)
	})
	mux.HandleFunc("/api/", func(w http.ResponseWriter, r *http.Request) {
		writeError(w, http.StatusNotFound, "not_found", "API route not found")
	})
	return mux
}

func overview(rows []station) map[string]any {
	trips, connected := 0, 0
	for _, s := range rows {
		trips += s.Trips
		if s.Connected {
			connected++
		}
	}
	share := 0.0
	if len(rows) > 0 {
		share = float64(connected) / float64(len(rows))
	}
	return map[string]any{"evidence_quality": "synthetic_demo", "station_count": len(rows), "illustrative_trip_count": trips, "connected_station_share": share, "metric_definition": "Counts are computed from the synthetic fixture; connected share is a fixture label, not a safety measure.", "warnings": warnings}
}
func maxTrips(rows []station) int {
	m := 0
	for _, s := range rows {
		if s.Trips > m {
			m = s.Trips
		}
	}
	return m
}
func getOnly(w http.ResponseWriter, r *http.Request) bool {
	if r.Method != http.MethodGet {
		writeError(w, http.StatusMethodNotAllowed, "method_not_allowed", "GET required")
		return false
	}
	return true
}
func writeError(w http.ResponseWriter, status int, code, message string) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": code, "message": message}})
}
func writeJSON(w http.ResponseWriter, v any) {
	w.Header().Set("Content-Type", "application/json; charset=utf-8")
	w.Header().Set("Cache-Control", "no-store")
	_ = json.NewEncoder(w).Encode(v)
}
func securityHeaders(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Referrer-Policy", "no-referrer")
		next.ServeHTTP(w, r)
	})
}
