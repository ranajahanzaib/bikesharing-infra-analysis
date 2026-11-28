# Data pipeline

The repository includes an opt-in annual BIXI archive downloader and a separate local source-inspection stage. Downloading does not extract, normalize, or analyze the archive.

## BIXI annual archive acquisition

The downloader reads the official BIXI open-data page, discovers the ZIP link for the requested year, and accepts HTTPS links only from BIXI hosts. It supports bounded downloads with retries and HTTP range resumption. The archive is published only after ZIP validation and SHA-256 calculation; a JSON manifest records the source URL, attribution license, download time, file size, and checksum. Coverage dates and schema remain unset until the archive contents are inspected. Downloads are opt-in and stored under the Git-ignored `data/raw/bixi/` directory.

Preview the source link without downloading:

```sh
python3 pipelines/acquisition/download_bixi.py 2024 --dry-run
```

Download an archive with the default 8 GiB limit:

```sh
python3 pipelines/acquisition/download_bixi.py 2024
```

The downloader uses the current link published on BIXI’s page; the year describes the archive selected there and does not assert a verified trip coverage interval. The locally processed 2024 archive contains 13,275,326 source rows. Valid parsed timestamps span `2024-01-01T05:00:27.422Z` through `2025-01-01T06:59:05.019Z`; these are the observed event bounds, not an infrastructure effective date. Its CSV header is `STARTSTATIONNAME`, `STARTSTATIONARRONDISSEMENT`, `STARTSTATIONLATITUDE`, `STARTSTATIONLONGITUDE`, `ENDSTATIONNAME`, `ENDSTATIONARRONDISSEMENT`, `ENDSTATIONLATITUDE`, `ENDSTATIONLONGITUDE`, `STARTTIMEMS`, and `ENDTIMEMS`.

The inspected 2024 file provides station names and coordinates, not stable station identifiers. A canonical station ID must not be inferred from names alone because names can change and stations can move. The version-specific Python adapter at `pipelines/trips/process_bixi_2024.py` validates the exact inspected header, streams the CSV member without extracting it to disk, parses Unix-millisecond timestamps, checks coordinates and trip durations, and writes accepted trips to Parquet partitioned by Montréal local year and month. Batch fragments are compacted to one deterministic Parquet file per month. It retains the original station names, boroughs, and coordinates and marks station identity as unresolved; it does not infer stable station IDs or deduplicate rows without a source trip key.

Run it after acquiring the archive:

```sh
make process-bixi-2024
```

The default output is `data/processed/bixi-2024/` and is Git-ignored. A non-empty output directory is refused so an existing run is not silently overwritten. The observed run retained 13,197,438 rows and rejected 77,888 (73,663 with missing required values and 4,225 with invalid durations). `manifest.json` records the source archive checksum and download time, observed timestamp coverage, processed/rejected counts, schema, and limitations. Rejected rows are written with their source record number and rejection reason to `rejected-records.csv`. A monthly departures/arrivals summary is also written to `station-location-monthly-activity.parquet`, grouped by exact source name, arrondissement, and coordinates. Those groups are location labels for that month, not canonical or longitudinal station identities. Straight-line endpoint distance is geodesic distance, not distance traveled. The adapter does not load data into PostGIS or replace the synthetic API fixture.

## OpenStreetMap infrastructure extraction

The OSM extractor accepts a local polygon boundary so it does not geocode an unbounded place query. It transforms the boundary to EPSG:4326, rejects non-polygon or greater-than-1,000 km² areas, requests a documented set of cycling and relevant road tags through OSMnx, and writes source features plus conservative classifications to GeoParquet. Original tags are retained, alongside the applied rule, evidence quality, and left/right/both classifications. `highway=cycleway` and `cycleway=track` are classified as dedicated, not automatically as protected; `protected` requires an explicit physical-separation tag from a conservative allowlist. Request caching and Overpass rate limiting are enabled. A checksum manifest records the boundary, query tags, attribution, extraction time, and file checksum. The extractor does not request a historical snapshot; the result must not be interpreted as historical infrastructure.

```sh
python3 pipelines/infrastructure/extract_osm.py path/to/montreal-boundary.geojson
```

Provide a boundary with a declared CRS. Raw output and request cache files are Git-ignored. Reuse the cached output for repeated analyses; use `--force` only when a refreshed snapshot is intended.

## Local source inspection

The source inspector accepts CSV, TSV, and ZIP inputs without extracting archive contents. It records the file SHA-256, exact header names, a header-derived schema fingerprint, record count, rows with a field-count mismatch, delimiter, encoding, inspection time, and any source/license/date metadata supplied on the command line. It leaves `downloaded_at` null because it inspects local files and does not download them. For ZIP files, it rejects unsafe member paths, symlinks, nested archives, excessive expanded size, and suspicious compression ratios.

Example:

```sh
python3 pipelines/acquisition/inspect_sources.py data/fixtures/source-inspection-example.csv \
  --dataset-name synthetic-schema-example \
  --output /tmp/veloatlas-source-inspection.json
```

The example fixture is synthetic and does not model a BIXI file schema.

The manifest uses `processing_status: inspected_schema_only`. This describes structural inspection; it does not certify the dataset, map fields, or remove records. The source inspector leaves CSV headers unchanged and does not infer trip fields.

Raw, staged, and processed data directories are excluded from Git. Repository fixtures are small and carry explicit provenance, license, and synthetic or observed labels.

## Reproducible data processing

Any published analytical input should retain its source URL, license, acquisition time, effective date, coverage interval, checksum, byte size, schema version, pipeline version, record counts, and processing outcome. Historical schema adapters must be based on inspected source files. Malformed records need explicit rejection reasons, and resumable processing should not modify the original source files.

OpenStreetMap extracts should be cached and reused. Extraction date and effective snapshot date describe different facts and should be recorded separately. PostGIS imports and analytical outputs should preserve source provenance and metric definitions.
