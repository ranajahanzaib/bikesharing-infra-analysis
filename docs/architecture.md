# Architecture

## Implemented application

VeloAtlas currently runs as a Next.js web app and a separate Go API. The frontend uses TanStack Query to request the demonstration endpoints listed in the [API reference](api.md); Next.js rewrites `/api/*` to the Go service in local development. The Go fixture lives in process memory, and visible totals are computed from filtered API responses. Station positions are schematic canvas coordinates, not geographic locations.

The source inspection command is a separate Python standard-library utility. It reads local CSV, TSV, and ZIP inputs, reports file integrity and header information, and writes a JSON manifest. The BIXI 2024 adapter streams the inspected archive into local-time, month-partitioned Parquet and quarantines rejected rows. It retains station source names and coordinates but does not invent canonical station IDs. The opt-in OSM extraction command uses OSMnx, GeoPandas, Shapely, and PyProj to save bounded current-source features with conservative rule-based and directional classifications. Python statistical dependencies are locked with uv but are not yet used for analysis. The Rust trip CLI uses Polars to inspect CSV headers and row counts without inferring fields. The Rust network CLI uses petgraph to compute connected components from a caller-supplied, versioned JSON edge list; it does not acquire or classify infrastructure.

## Research data boundary

The intended analytical data flow is source files and provenance manifests → schema-aware normalization → validated analytical files → spatial and statistical processing → serving tables and API responses → user interface. Each derived output should retain source identifiers, source and effective dates, processing version, metric definitions, and warnings. Distinct source representations should remain traceable rather than silently overwriting one another.

The database schema and versioned migrations exist, and the API can check database connectivity, but atlas responses are not database-backed. The network CLI currently computes connected components from supplied JSON; it does not build a cycling network from geospatial source data. The BIXI processor does not resolve station identities or load its outputs into PostGIS. A tile service and statistical analysis remain unimplemented. MapLibre and deck.gl are integrated for geographically referenced features, but the synthetic fixture intentionally uses a schematic view and is not passed to a geographic renderer.

## Technology boundaries

The Go API routes with the standard library and uses pgx to check an optional PostGIS connection. Goose applies the versioned schema migration through the standalone `cmd/migrate` command. The web workspace is managed with pnpm and uses the dependencies recorded in its lockfile. Python dependencies are resolved and locked with uv; Rust engine dependencies are locked with Cargo. Docker Compose provisions a PostGIS database. Observed-data ingestion and analysis pipelines remain unimplemented.
