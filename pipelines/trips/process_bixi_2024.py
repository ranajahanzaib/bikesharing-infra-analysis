#!/usr/bin/env python3
"""Normalize the inspected BIXI 2024 CSV archive into partitioned Parquet.

This adapter is intentionally specific to the inspected 2024 schema. It keeps
station source names and coordinates, but does not invent canonical station IDs.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

UTC = timezone.utc
TORONTO = ZoneInfo("America/Toronto")
SCHEMA = [
    "STARTSTATIONNAME", "STARTSTATIONARRONDISSEMENT", "STARTSTATIONLATITUDE",
    "STARTSTATIONLONGITUDE", "ENDSTATIONNAME", "ENDSTATIONARRONDISSEMENT",
    "ENDSTATIONLATITUDE", "ENDSTATIONLONGITUDE", "STARTTIMEMS", "ENDTIMEMS",
]
OUTPUT_SCHEMA = pa.schema([
    ("source_record_number", pa.int64()),
    ("start_station_source_name", pa.string()), ("start_station_arrondissement", pa.string()),
    ("start_station_latitude", pa.float64()), ("start_station_longitude", pa.float64()),
    ("end_station_source_name", pa.string()), ("end_station_arrondissement", pa.string()),
    ("end_station_latitude", pa.float64()), ("end_station_longitude", pa.float64()),
    ("start_time_utc", pa.timestamp("us", tz="UTC")), ("end_time_utc", pa.timestamp("us", tz="UTC")),
    ("start_time_local", pa.timestamp("us", tz="America/Toronto")),
    ("end_time_local", pa.timestamp("us", tz="America/Toronto")),
    ("trip_duration_seconds", pa.int64()), ("start_hour_local", pa.int8()),
    ("end_hour_local", pa.int8()), ("day_of_week_local", pa.int8()),
    ("is_weekend_local", pa.bool_()), ("month_local", pa.int8()),
    ("season_local", pa.string()), ("year_local", pa.int16()),
    ("straight_line_distance_m", pa.float64()),
    ("station_identity_status", pa.string()),
])


class ProcessingError(Exception):
    """The archive is not compatible with this inspected adapter."""


def parse_timestamp(value: str) -> datetime:
    # The inspected source uses Unix milliseconds. Keep conversion explicit.
    return datetime.fromtimestamp(int(value) / 1000, tz=UTC)


def valid_coordinate(lat: float, lon: float) -> bool:
    return math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6_371_008.8
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(min(1.0, a)))


def season(month: int) -> str:
    return {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring",
            6: "summer", 7: "summer", 8: "summer", 9: "autumn", 10: "autumn", 11: "autumn"}[month]


def normalize(row: dict[str, str], record_number: int) -> dict[str, object]:
    try:
        slat, slon = float(row["STARTSTATIONLATITUDE"]), float(row["STARTSTATIONLONGITUDE"])
        elat, elon = float(row["ENDSTATIONLATITUDE"]), float(row["ENDSTATIONLONGITUDE"])
        start_utc = parse_timestamp(row["STARTTIMEMS"])
        end_utc = parse_timestamp(row["ENDTIMEMS"])
    except (KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
        raise ProcessingError(f"invalid required field: {exc}") from exc
    if not valid_coordinate(slat, slon) or not valid_coordinate(elat, elon):
        raise ProcessingError("station coordinates are outside valid longitude/latitude bounds")
    duration = int((end_utc - start_utc).total_seconds())
    if duration <= 0 or duration > 24 * 60 * 60:
        raise ProcessingError("trip duration must be positive and no greater than 24 hours")
    start_local, end_local = start_utc.astimezone(TORONTO), end_utc.astimezone(TORONTO)
    return {
        "source_record_number": record_number,
        "start_station_source_name": row["STARTSTATIONNAME"].strip(),
        "start_station_arrondissement": row["STARTSTATIONARRONDISSEMENT"].strip(),
        "start_station_latitude": slat, "start_station_longitude": slon,
        "end_station_source_name": row["ENDSTATIONNAME"].strip(),
        "end_station_arrondissement": row["ENDSTATIONARRONDISSEMENT"].strip(),
        "end_station_latitude": elat, "end_station_longitude": elon,
        "start_time_utc": start_utc, "end_time_utc": end_utc,
        "start_time_local": start_local, "end_time_local": end_local,
        "trip_duration_seconds": duration,
        "start_hour_local": start_local.hour, "end_hour_local": end_local.hour,
        "day_of_week_local": start_local.weekday(), "is_weekend_local": start_local.weekday() >= 5,
        "month_local": start_local.month, "season_local": season(start_local.month),
        "year_local": start_local.year,
        "straight_line_distance_m": haversine_m(slat, slon, elat, elon),
        "station_identity_status": "source_name_and_coordinate_only_no_stable_source_id",
    }


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def process(archive_path: Path, output_dir: Path, chunk_size: int = 50_000) -> dict[str, object]:
    if not archive_path.is_file() or not zipfile.is_zipfile(archive_path):
        raise ProcessingError("input must be an existing ZIP archive")
    if chunk_size < 1:
        raise ProcessingError("chunk size must be positive")
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.iterdir()):
        raise ProcessingError(f"output directory is not empty: {output_dir}; choose a new directory")

    valid = rejected = record_number = 0
    reasons: Counter[str] = Counter()
    min_start: datetime | None = None
    max_end: datetime | None = None
    quarantine_path = output_dir / "rejected-records.csv"
    activity: Counter[tuple[str, str, float, float, int, int, str]] = Counter()
    batch_number = 0
    csv_members: list[zipfile.ZipInfo]
    with zipfile.ZipFile(archive_path) as archive:
        entries = archive.infolist()
        csv_members = [entry for entry in entries if entry.filename.lower().endswith(".csv")]
        unexpected = [entry.filename for entry in entries if not entry.is_dir() and not entry.filename.lower().endswith(".csv")]
        if unexpected:
            raise ProcessingError(f"unexpected non-CSV ZIP members: {unexpected[:5]}")
        if len(csv_members) != 1:
            raise ProcessingError(f"expected exactly one CSV member; found {len(csv_members)}")
        member = csv_members[0]
        if member.file_size > 10 * 1024**3:
            raise ProcessingError("expanded CSV exceeds the 10 GiB safety limit")
        if member.file_size / max(1, member.compress_size) > 200:
            raise ProcessingError("CSV compression ratio exceeds the 200:1 safety limit")
        # Reading the member to EOF below verifies its ZIP CRC; testzip() here
        # would decompress the entire multi-gigabyte member a second time.
        with archive.open(member, "r") as raw:
            import io
            text = io.TextIOWrapper(raw, encoding="utf-8-sig", newline="")
            reader = csv.DictReader(text)
            headers = reader.fieldnames or []
            if headers != SCHEMA:
                raise ProcessingError(f"schema mismatch; expected exact inspected 2024 headers, got {headers}")
            batch: list[dict[str, object]] = []
            with quarantine_path.open("w", encoding="utf-8", newline="") as rejected_file:
                quarantine = csv.DictWriter(rejected_file, fieldnames=["source_record_number", "rejection_reason", *SCHEMA])
                quarantine.writeheader()
                for row in reader:
                    record_number += 1
                    if None in row or any(row.get(field) is None for field in SCHEMA):
                        rejected += 1
                        reasons["CSV row field count does not match the inspected schema"] += 1
                        safe_row = {field: row.get(field, "") for field in SCHEMA}
                        quarantine.writerow({
                            "source_record_number": record_number,
                            "rejection_reason": "CSV row field count does not match the inspected schema",
                            **safe_row,
                        })
                        continue
                    try:
                        normalized = normalize(row, record_number)
                    except ProcessingError as exc:
                        rejected += 1
                        reasons[str(exc)] += 1
                        quarantine.writerow({
                            "source_record_number": record_number,
                            "rejection_reason": str(exc),
                            **{field: row.get(field, "") for field in SCHEMA},
                        })
                        continue
                    batch.append(normalized)
                    start, end = normalized["start_time_utc"], normalized["end_time_utc"]
                    year, month = normalized["year_local"], normalized["month_local"]
                    start_key = (
                        normalized["start_station_source_name"], normalized["start_station_arrondissement"],
                        normalized["start_station_latitude"], normalized["start_station_longitude"], year, month, "starts",
                    )
                    end_key = (
                        normalized["end_station_source_name"], normalized["end_station_arrondissement"],
                        normalized["end_station_latitude"], normalized["end_station_longitude"], year, month, "ends",
                    )
                    activity[start_key] += 1
                    activity[end_key] += 1
                    min_start = start if min_start is None or start < min_start else min_start
                    max_end = end if max_end is None or end > max_end else max_end
                    if len(batch) >= chunk_size:
                        _write_batch(batch, output_dir, batch_number)
                        batch_number += 1
                        valid += len(batch)
                        batch.clear()
                if batch:
                    _write_batch(batch, output_dir, batch_number)
                    valid += len(batch)

    _compact_month_partitions(output_dir / "trips")

    activity_rows: dict[tuple[str, str, float, float, int, int], dict[str, object]] = {}
    for (name, arrondissement, lat, lon, year, month, event), count in activity.items():
        key = (name, arrondissement, lat, lon, year, month)
        row = activity_rows.setdefault(key, {
            "source_station_name": name, "source_arrondissement": arrondissement,
            "latitude": lat, "longitude": lon, "year_local": year, "month_local": month,
            "departures": 0, "arrivals": 0,
        })
        row["departures" if event == "starts" else "arrivals"] = count
    activity_schema = pa.schema([
        ("source_station_name", pa.string()), ("source_arrondissement", pa.string()),
        ("latitude", pa.float64()), ("longitude", pa.float64()),
        ("year_local", pa.int16()), ("month_local", pa.int8()),
        ("departures", pa.int64()), ("arrivals", pa.int64()),
    ])
    activity_path = output_dir / "station-location-monthly-activity.parquet"
    pq.write_table(pa.Table.from_pylist(list(activity_rows.values()), schema=activity_schema), activity_path, compression="zstd")

    source_manifest_path = archive_path.with_suffix(".manifest.json")
    source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8")) if source_manifest_path.is_file() else {}
    parquet_file_count = len(list((output_dir / "trips").rglob("*.parquet")))
    manifest = {
        "dataset_name": "bixi_trips_2024_normalized",
        "source_url": source_manifest.get("source_url", "https://bixi.com/en/open-data"),
        "license": source_manifest.get("license", "CC-BY-4.0; attribution to BIXI Montréal is required"),
        "attribution": "Source: BIXI Montréal open data",
        "downloaded_at": source_manifest.get("downloaded_at"),
        "effective_date": None,
        "coverage_start": min_start.isoformat() if min_start else None,
        "coverage_end": max_end.isoformat() if max_end else None,
        "source_archive": str(archive_path), "source_checksum_sha256": sha256_file(archive_path),
        "schema_version": "bixi-2024-inspected-v1",
        "pipeline_version": "bixi-2024-normalizer-0.1",
        "processing_status": "processed_with_rejections" if rejected else "processed",
        "record_count": valid + rejected, "processed_record_count": valid,
        "rejected_record_count": rejected, "rejection_reasons": dict(reasons),
        "output_format": "Parquet, Hive partitioned by local year and month",
        "parquet_file_count": parquet_file_count,
        "output_schema": OUTPUT_SCHEMA.names,
        "quarantine_file": quarantine_path.name,
        "station_activity_file": activity_path.name,
        "station_activity_identity_basis": "exact source name, arrondissement, and coordinates within local calendar month; not a canonical or longitudinal station identity",
        "warnings": [
            "BIXI 2024 rows have no stable station identifiers; names and coordinates are retained as source fields and no canonical IDs are inferred.",
            "straight_line_distance_m is geodesic endpoint distance, not traveled distance.",
            "The archive's source-record order is preserved; repeated trips are not deduplicated because no documented unique trip key exists.",
            "Effective infrastructure dates are not represented by this trip dataset.",
        ],
    }
    manifest_path = output_dir / "manifest.json"
    temporary = manifest_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, manifest_path)
    return manifest


def _write_batch(rows: list[dict[str, object]], output_dir: Path, batch_number: int) -> None:
    table = pa.Table.from_pylist(rows, schema=OUTPUT_SCHEMA)
    ds.write_dataset(
        table, base_dir=str(output_dir / "trips"), format="parquet",
        partitioning=ds.partitioning(pa.schema([("year_local", pa.int16()), ("month_local", pa.int8())]), flavor="hive"),
        basename_template=f"part-{batch_number:06d}-{{i}}.parquet",
        existing_data_behavior="overwrite_or_ignore",
    )


def _compact_month_partitions(dataset_dir: Path) -> None:
    """Compact per-batch fragments into one deterministic file per month."""
    for month_dir in sorted(dataset_dir.glob("year_local=*/month_local=*")):
        fragments = sorted(month_dir.glob("part-*.parquet"))
        if len(fragments) < 2:
            continue
        table = ds.dataset(str(month_dir), format="parquet").to_table()
        target = month_dir / "part-000000.parquet"
        temporary = month_dir / ".part-000000.compacting.parquet"
        pq.write_table(table, temporary, compression="zstd", row_group_size=250_000)
        os.replace(temporary, target)
        for fragment in fragments:
            if fragment != target:
                fragment.unlink()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="inspected BIXI 2024 ZIP archive")
    parser.add_argument("--output-dir", type=Path, default=Path("data/processed/bixi-2024"))
    parser.add_argument("--chunk-size", type=int, default=50_000)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        print(json.dumps(process(args.archive, args.output_dir, args.chunk_size), ensure_ascii=False, indent=2))
    except (ProcessingError, OSError, zipfile.BadZipFile, pa.ArrowException) as exc:
        print(f"BIXI processing failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
