# VeloAtlas - Biksharing Infrastructure Analsysis

VeloAtlas is an open-source research prototype designed to explore how urban cycling infrastructure and shared-bike mobility can be analyzed together in Montréal. The platform combines a Next.js interactive web atlas, a Go REST API, specialized Rust network analysis engines, and Python data acquisition and processing pipelines.

> **Important provenance notice**: The web application and API still use an illustrative synthetic fixture and do not present empirical findings. Separately, the opt-in BIXI 2024 processing pipeline can produce local observed trip Parquet; those files are not served by the app. No OSM or municipal data are currently connected.

![VeloAtlas Interactive Cycling Network Atlas](docs/screenshots/overview.png)

---

## The Problem It Solves

Studying municipal bike-sharing systems (such as BIXI) alongside cycling infrastructure presents major methodological and technical hurdles:

- **Observational limits**: Origin–destination (OD) trip records indicate where trips started and ended, but do not record the physical paths cyclists took.
- **Temporal misalignment**: Current infrastructure layers cannot be presumed to reflect historical riding conditions without aligned historical snapshots.
- **Topology vs. safety**: Graph connectivity reflects network reachability under graph definitions, not road safety or convenience.
- **Data integrity**: Ingesting public open data requires strict reproducibility, schema validation, rate-limiting, and clear licensing attribution.

VeloAtlas provides a transparent, end-to-end framework that couples interactive network visualization with strict research safeguards, verifiable schema fingerprinting, and clear methodological boundaries.

---

## System Architecture

VeloAtlas is structured into modular components across web, API, data pipelines, and computational engines:

```
┌──────────────────────────────────────────────────────────────┐
│                   Next.js Web Application                     │
│  (React 19, TypeScript, Tailwind CSS, TanStack Query/Table,  │
│         D3.js, ECharts, MapLibre GL JS, deck.gl, Zustand)    │
└──────────────────────────────┬───────────────────────────────┘
                               │ HTTP / Reverse Proxy (:3000)
┌──────────────────────────────▼───────────────────────────────┐
│                     VeloAtlas Go API Server                   │
│   (net/http, slog, pgx/v5 connection pool, security headers)  │
└──────────────────────────────┬───────────────────────────────┘
                               │ (Optional DB)
┌──────────────────────────────▼───────────────────────────────┐
│               PostGIS / PostgreSQL Database                   │
│         (Schema migrations with cmd/migrate runner)          │
└──────────────────────────────────────────────────────────────┘

┌────────────────────────────────┬─────────────────────────────┐
│    Python Data Pipelines       │     Rust Analysis Engines   │
│ • pipelines/acquisition/       │ • engines/network-analyzer/ │
│   inspect_sources.py           │   (petgraph union-find)     │
│   download_bixi.py             │ • engines/trip-processor/   │
│ • pipelines/trips/             │   (polars CSV inspection)   │
│   process_bixi_2024.py         │                             │
│ • pipelines/infrastructure/    │                             │
│   extract_osm.py (OSMnx)       │                             │
└────────────────────────────────┴─────────────────────────────┘
```

---

## Visual Showcase & Features

### 1. Interactive Cycling Network Atlas

The primary dashboard provides a synchronized view of schematic network topology, station activity, and infrastructure metrics. Stations can be inspected, searched, and filtered by illustrative trip thresholds in real time.

![VeloAtlas Overview](docs/screenshots/overview.png)

### 2. Station Inspection & Topological Connectivity

Selecting any station highlights its position on the schematic canvas, details its illustrative trip volume, displays associated protected infrastructure kilometers, and indicates whether it is connected or isolated in the fixture graph.

![Station Inspection](docs/screenshots/station-selection.png)

### 3. Dynamic Search and Activity Filtering

Filter stations by name or ID while adjusting minimum activity thresholds. The metrics panel ("Stations in view", "Illustrative activity", "Connected in fixture") and the activity chart instantly update to reflect the active subset.

![Search and Filtering](docs/screenshots/search-and-filter.png)

### 4. Comparative Station Data Table

The station table, powered by TanStack Table and D3 scale bars, displays station identifiers, names, illustrative trip counts with proportional visual bars, protected infrastructure distance, and fixture graph connectivity badges.

![Station Data Table](docs/screenshots/station-table.png)

### 5. Research Methodology & Interpretation Safeguards

A dedicated methodology section emphasizes that observational association does not imply causation, route assignment requires explicit assumptions, and infrastructure classifications must be carefully validated.

![Methodology Guide](docs/screenshots/methodology.png)

### 6. Rust Engines & Pipeline Tools

High-performance command-line utilities provide standalone capabilities for network topology analysis and source schema fingerprinting.

![CLI and Engines Demonstration](docs/screenshots/cli-demo.png)

---

## Key Features

- **Interactive Atlas Frontend**: Built with Next.js 16 (Turbopack/webpack), React 19, Tailwind CSS, and shadcn/ui primitives.
- **Data Visualizations**: Integrated ECharts and D3.js activity and infrastructure charts with separate scales and custom tooltips.
- **Map & Schematic Visualizations**: Schematic network renderer with node selection and support for geographic datasets via MapLibre GL JS and deck.gl.
- **Go REST API**: Lightweight, dependency-minimal Go service providing `/api/v1/health`, `/api/v1/ready`, `/api/v1/atlas`, `/api/v1/overview`, `/api/v1/filters`, `/api/v1/datasets`, and `/api/v1/coverage`.
- **Rust Topology Analyzer**: `veloatlas-network-analyzer` uses `petgraph` union-find algorithms to compute connected components, isolated clusters, and graph integrity metrics.
- **Rust Trip Inspector**: `veloatlas-trip-processor` leverages `polars` for fast CSV schema and record validation without inferring column meanings prematurely.
- **Source Integrity & Acquisition Pipelines**:
  - `inspect_sources.py`: Inspects CSV, TSV, and ZIP archives, computing SHA-256 checksums, header structures, and schema fingerprints without extracting archives.
  - `download_bixi.py`: Discover and optionally download annual BIXI trip archives with automated provenance recording and strict host validation.
  - `process_bixi_2024.py`: Streams the inspected 2024 archive to local-time partitioned Parquet, validates records, and quarantines rejected rows. Station identities remain unresolved because the source has no stable station IDs.
  - `extract_osm.py`: Extracts bounded OpenStreetMap cycling infrastructure snapshots to GeoParquet with strict area limits, conservative tag-based classifications, and ODbL attribution.

---

## Quick Start

### Prerequisites

- **Go**: 1.27+ (as specified in [`go.mod`](go.mod))
- **Node.js**: v22+
- **pnpm**: 10.6.3+
- **Python**: 3.12+ and [`uv`](https://docs.astral.sh/uv/)
- **Rust**: Stable toolchain (`cargo`, `rustc`)

### 1. Setup

Install all workspace dependencies across Node, Python, and Playwright:

```sh
make setup
```

### 2. Start the Application

Launch the Go REST API and Next.js development server simultaneously:

```sh
make demo
```

Once running:

- **Web application**: [http://127.0.0.1:3000](http://127.0.0.1:3000)
- **Go API server**: [http://127.0.0.1:8080](http://127.0.0.1:8080)

To customize the Go API listen address, set `VELOATLAS_ADDR` (e.g. `VELOATLAS_ADDR=":8081"`).

---

## Command-Line & Pipeline Usage

### Network Topology Analysis (Rust)

Run the network analyzer on an infrastructure graph JSON file:

```sh
./engines/network-analyzer/target/release/veloatlas-network-analyzer data/fixtures/network-example.json
```

Example output:

```json
{
  "source_snapshot": "synthetic-demo-network-v1",
  "analysis_version": "1.0",
  "evidence_quality": "derived_topology",
  "component_count": 2,
  "components": [
    { "id": 0, "node_count": 4, "nodes": ["D-01", "D-02", "D-03", "D-05"] },
    { "id": 1, "node_count": 1, "nodes": ["D-04"] }
  ],
  "warnings": [
    "Connected components describe graph topology, not route convenience or safety.",
    "Provide a versioned source snapshot; this tool does not acquire or classify infrastructure."
  ]
}
```

### Trip Data Inspection (Rust)

Inspect CSV file dimensions, column names, and structure:

```sh
./engines/trip-processor/target/release/veloatlas-trip-processor data/fixtures/source-inspection-example.csv
```

### Source Schema & Integrity Inspection (Python)

Compute file checksums, record counts, and schema fingerprints:

```sh
python3 pipelines/acquisition/inspect_sources.py data/fixtures/source-inspection-example.csv \
  --dataset-name synthetic-schema-example \
  --output /tmp/veloatlas-source-inspection.json
```

### Discover BIXI Annual Open Data (Python)

Check available annual BIXI data archives with `--dry-run`:

```sh
python3 pipelines/acquisition/download_bixi.py 2024 --dry-run
```

Omit `--dry-run` to download the archive to the Git-ignored `data/raw/bixi/` directory with an accompanying JSON provenance manifest.

Normalize the inspected BIXI 2024 schema into `data/processed/bixi-2024/`:

```sh
make process-bixi-2024
```

This writes month-partitioned Parquet and `rejected-records.csv`. It does not resolve canonical station identities or connect the observed trips to the synthetic application/API.

---

## API Reference

The Go API serves the following endpoints (contract documented in [docs/openapi.yaml](docs/openapi.yaml) and [docs/api.md](docs/api.md)):

| Method | Endpoint                      | Description                                                      |
| :----- | :---------------------------- | :--------------------------------------------------------------- |
| `GET`  | `/api/v1/health`              | Service liveness probe.                                          |
| `GET`  | `/api/v1/ready`               | Service readiness probe (validates database if configured).      |
| `GET`  | `/api/v1/overview`            | Summary counts and connectivity statistics for fixture stations. |
| `GET`  | `/api/v1/atlas?q=&min_trips=` | Filtered stations, segments, and metadata.                       |
| `GET`  | `/api/v1/filters`             | Permitted filter ranges and infrastructure classification types. |
| `GET`  | `/api/v1/datasets`            | Metadata on registered datasets and snapshot identifiers.        |
| `GET`  | `/api/v1/coverage`            | Temporal coverage dates for loaded datasets.                     |

### Sample Request & Response

```sh
curl -s "http://127.0.0.1:8080/api/v1/atlas?min_trips=200"
```

```json
{
  "label": "SYNTHETIC DEMONSTRATION — NOT OBSERVED BIXI OR OSM DATA",
  "description": "Illustrative values and schematic locations only. No real research results are represented.",
  "metadata": {
    "dataset_snapshot": "synthetic-demo-v1",
    "analysis_version": "demo-1",
    "sample_size": 2,
    "metric_definition": "All counts, infrastructure lengths, station positions, and graph labels are illustrative fixture values; none are observed measurements.",
    "evidence_quality": "synthetic_demo",
    "warnings": [
      "No real BIXI or OpenStreetMap data are loaded.",
      "Station positions are schematic and not geographically accurate.",
      "Origin-destination activity does not describe paths ridden.",
      "Graph connectivity does not measure safety."
    ]
  },
  "stations": [
    {
      "id": "D-02",
      "name": "Market North (demo)",
      "x": 246,
      "y": 105,
      "trips": 231,
      "protected_km": 1.8,
      "connected": true
    },
    {
      "id": "D-03",
      "name": "Central Loop (demo)",
      "x": 334,
      "y": 222,
      "trips": 305,
      "protected_km": 3.1,
      "connected": true
    }
  ],
  "segments": [
    { "a": "D-01", "b": "D-02", "class": "protected" },
    { "a": "D-02", "b": "D-03", "class": "painted" },
    { "a": "D-03", "b": "D-05", "class": "protected" },
    { "a": "D-01", "b": "D-03", "class": "shared" }
  ]
}
```

---

## Verification & Testing

The repository maintains automated test suites across Go, Python, TypeScript, and Rust:

```sh
# Run all unit and integration test suites
make test

# Run end-to-end browser tests with Playwright
make test-e2e

# Run linters and formatting checks (Go, Rust, Biome)
make lint

# Run TypeScript and Go type-checking
make typecheck

# Build all production binaries and web bundles
make build

# Regenerate showcase screenshots
make screenshots
```

---

## Optional Database Setup (PostGIS)

For database-backed environments:

1. Copy `.env.example` to `.env`.
2. Configure `POSTGRES_PASSWORD` and `DATABASE_URL`.
3. Start the PostGIS container:
   ```sh
   make db-up
   ```
4. Execute SQL migrations:
   ```sh
   make db-migrate-up
   ```

---

## Research Interpretation & Limitations

- **No Causal Inferences**: Observational comparisons between infrastructure and bike-share activity do not demonstrate causality. Station capacity, topography, weather, employment density, transit proximity, and demographics are influential confounders.
- **Route Indeterminacy**: BIXI trip records contain start/end points and durations, but not the physical routes ridden.
- **Historical Conditions**: Present-day OpenStreetMap features cannot be presumed to have existed during earlier trip periods without validated historical snapshots.
- **Synthetic Data**: All station coordinates, trip counts, and connectivity indicators in the current release are synthetic fixture data.

For detailed methodological discussions, consult:

- [Methodology & Principles](docs/methodology.md)
- [Research Limitations](docs/limitations.md)
- [Data Contracts](docs/data-contracts.md)
- [Reproducibility Guide](docs/reproducibility.md)

---

## Data Sources & Licensing

- **Code License**: Distributed under the [MIT License](LICENSE).
- **BIXI Montréal Open Data**: Subject to BIXI terms and attribution ([bixi.com/en/open-data](https://bixi.com/en/open-data)).
- **OpenStreetMap Data**: OpenStreetMap data is licensed under the [Open Database License (ODbL)](https://www.openstreetmap.org/copyright).
- **City of Montréal Open Data**: Subject to Ville de Montréal terms ([Données ouvertes Montréal](https://open.canada.ca/data/en/dataset/5ea29f40-1b5b-4f34-85b3-7c67088ff536)).

---

## Contributing

Contributions, bug reports, and research discussions are welcome. Please review:

- [CONTRIBUTING.md](CONTRIBUTING.md)
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)
- [SECURITY.md](.github/SECURITY.md)

## License & Custom Work

[![Hire me](https://img.shields.io/badge/Open%20to%20work-work%40withrana.com-brightgreen)](mailto:work@withrana.com) [![LinkedIn](https://img.shields.io/badge/LinkedIn-workwithrana-0A66C2?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/workwithrana)
[![Upwork](https://img.shields.io/badge/Upwork-Hire%20Me-14A800?style=flat&logo=upwork&logoColor=white)](https://www.upwork.com/freelancers/~01bbcf6edb91a8df5f)
[![Contra](https://img.shields.io/badge/Contra-Hire%20Me-000000?style=flat)](https://contra.com/ranajahanzaib/)

**License:** MIT, see [LICENSE](LICENSE). Free for personal, academic, and commercial use.

**Author:** Rana Jahanzaib

**Need this built for your stack?** Email me what you’re working on: work@withrana.com
