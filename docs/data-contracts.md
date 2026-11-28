# Processing contracts

## Rust trip file inspector

`cargo run --locked --manifest-path engines/trip-processor/Cargo.toml -- path/to/file.csv` reads a CSV with a header and reports its row count and header names as JSON. It does not infer BIXI fields, normalize trips, or calculate analytical metrics. The inspected BIXI 2024 header contains the ten columns documented in [the data pipeline](data-pipeline.md). `STARTTIMEMS` and `ENDTIMEMS` are consistent with Unix milliseconds in the sampled record. The source contains station names and coordinates but no stable station IDs; name-based identities would therefore be provisional and are not emitted as canonical IDs. Schema-aware normalization and analytical outputs remain future work.

## Rust network component analyzer

The network CLI accepts a UTF-8 JSON object with versioned provenance and canonical node IDs:

```json
{
  "source_snapshot": "source-snapshot-identifier",
  "analysis_version": "classification-and-build-version",
  "nodes": ["node-a", "node-b", "node-isolated"],
  "edges": [["node-a", "node-b"]]
}
```

Run it with `cargo run --locked --manifest-path engines/network-analyzer/Cargo.toml -- path/to/network.json`. It rejects duplicate node IDs and edges that reference unknown nodes, and returns deterministically ordered connected components. It treats supplied edges as undirected for component membership; it does not classify cycling infrastructure, account for directional access, estimate route convenience, or measure safety. Component labels are local to one output and must not be compared across snapshots.

The network input currently uses JSON. The OSM acquisition step writes GeoParquet, but a shared Parquet/GeoParquet contract between extraction, analysis, storage, and the API is not implemented yet.
