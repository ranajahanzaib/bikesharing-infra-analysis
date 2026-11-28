-- +goose Up
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE datasets (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset_key text NOT NULL UNIQUE,
    source_name text NOT NULL,
    source_url text,
    license text,
    schema_version text NOT NULL,
    observed boolean NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ingestion_runs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset_id bigint NOT NULL REFERENCES datasets(id),
    downloaded_at timestamptz,
    effective_date date,
    coverage_start timestamptz,
    coverage_end timestamptz,
    checksum_sha256 text,
    file_size_bytes bigint CHECK (file_size_bytes IS NULL OR file_size_bytes >= 0),
    pipeline_version text NOT NULL,
    processing_status text NOT NULL CHECK (processing_status IN ('discovered', 'downloaded', 'validated', 'processed', 'failed')),
    record_count bigint CHECK (record_count IS NULL OR record_count >= 0),
    rejected_record_count bigint CHECK (rejected_record_count IS NULL OR rejected_record_count >= 0),
    details jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE stations (
    station_key text PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE station_versions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    station_key text NOT NULL REFERENCES stations(station_key),
    dataset_id bigint NOT NULL REFERENCES datasets(id),
    source_station_id text NOT NULL,
    name text,
    capacity integer CHECK (capacity IS NULL OR capacity >= 0),
    location geometry(Point, 4326),
    metric_location geometry(Point, 32188),
    valid_from date,
    valid_to date,
    CHECK (valid_to IS NULL OR valid_from IS NULL OR valid_to >= valid_from),
    UNIQUE (dataset_id, source_station_id, valid_from)
);
CREATE INDEX station_versions_location_gix ON station_versions USING gist (location);
CREATE INDEX station_versions_metric_location_gix ON station_versions USING gist (metric_location);
CREATE INDEX station_versions_validity_idx ON station_versions (station_key, valid_from, valid_to);

CREATE TABLE infrastructure_snapshots (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    dataset_id bigint NOT NULL REFERENCES datasets(id),
    extraction_date timestamptz NOT NULL,
    effective_date date,
    source_representation text NOT NULL,
    attribution text NOT NULL,
    UNIQUE (dataset_id, extraction_date, source_representation)
);

CREATE TABLE infrastructure_segments (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    snapshot_id bigint NOT NULL REFERENCES infrastructure_snapshots(id),
    source_feature_id text NOT NULL,
    geometry geometry(MultiLineString, 4326) NOT NULL,
    metric_geometry geometry(MultiLineString, 32188),
    classification text NOT NULL CHECK (classification IN ('protected', 'dedicated', 'shared_use', 'shared_road', 'bicycle_permitted', 'restricted', 'unknown')),
    source_tags jsonb NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (snapshot_id, source_feature_id)
);
CREATE INDEX infrastructure_segments_geom_gix ON infrastructure_segments USING gist (geometry);
CREATE INDEX infrastructure_segments_metric_geom_gix ON infrastructure_segments USING gist (metric_geometry);
CREATE INDEX infrastructure_segments_class_idx ON infrastructure_segments (classification);

CREATE TABLE station_daily_activity (
    station_key text NOT NULL REFERENCES stations(station_key),
    dataset_id bigint NOT NULL REFERENCES datasets(id),
    activity_date date NOT NULL,
    starts bigint NOT NULL CHECK (starts >= 0),
    ends bigint NOT NULL CHECK (ends >= 0),
    PRIMARY KEY (station_key, dataset_id, activity_date)
) PARTITION BY RANGE (activity_date);
CREATE TABLE station_daily_activity_default PARTITION OF station_daily_activity DEFAULT;

CREATE TABLE station_infrastructure_metrics (
    station_key text NOT NULL REFERENCES stations(station_key),
    snapshot_id bigint NOT NULL REFERENCES infrastructure_snapshots(id),
    analysis_version text NOT NULL,
    radius_m integer NOT NULL CHECK (radius_m > 0),
    protected_length_m double precision CHECK (protected_length_m IS NULL OR protected_length_m >= 0),
    dedicated_length_m double precision CHECK (dedicated_length_m IS NULL OR dedicated_length_m >= 0),
    shared_use_length_m double precision CHECK (shared_use_length_m IS NULL OR shared_use_length_m >= 0),
    connected_component_id text,
    warnings jsonb NOT NULL DEFAULT '[]'::jsonb,
    PRIMARY KEY (station_key, snapshot_id, analysis_version, radius_m)
);

-- +goose Down
DROP TABLE IF EXISTS station_infrastructure_metrics;
DROP TABLE IF EXISTS station_daily_activity;
DROP TABLE IF EXISTS infrastructure_segments;
DROP TABLE IF EXISTS infrastructure_snapshots;
DROP TABLE IF EXISTS station_versions;
DROP TABLE IF EXISTS stations;
DROP TABLE IF EXISTS ingestion_runs;
DROP TABLE IF EXISTS datasets;
