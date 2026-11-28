# Database schema

The local Compose service provisions PostgreSQL 18 with PostGIS 3.7 using the multi-architecture `kartoza/postgis:18-3.7` image pinned to its resolved manifest digest. Run `make db-migrate-up` to apply the versioned Goose migration for provenance, ingestion, temporal station, source-specific infrastructure, daily activity, and station infrastructure metric tables. Geographic data use EPSG:4326; the metric point and line columns use EPSG:32188 (NAD83 / MTM zone 8). GiST indexes support spatial queries, while B-tree indexes support station validity and classification lookups.

OSM and municipal features belong to distinct snapshots and retain their source feature identifiers and tags. Dataset and ingestion records keep source licensing, source dates, checksums, schema versions, processing status, and rejected-record counts. Metric rows include the network snapshot, analysis version, radius, units, and warnings.

The API can connect to this database through `DATABASE_URL`; `/api/v1/ready` checks the configured connection. Atlas and analytical endpoints still serve the in-memory synthetic fixture; they do not yet read from or write to these tables. The schema is an initialized storage foundation, not evidence that observed datasets or analysis results are available. The daily activity table is range-partitioned; ingestion must create date partitions before inserting rows.

Copy `.env.example` to `.env`, set the same local password in `POSTGRES_PASSWORD` and `DATABASE_URL`, then run `make db-up` and `make db-migrate-up`. `make db-down` stops the service but retains its volume; `docker compose down -v` removes local database contents.
