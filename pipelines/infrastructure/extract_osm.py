#!/usr/bin/env python3
"""Extract a bounded current OSM cycling-infrastructure snapshot to GeoParquet."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import geopandas as gpd
import osmnx as ox
from shapely import make_valid
from shapely.geometry.base import BaseGeometry

OSM_ATTRIBUTION = "© OpenStreetMap contributors"
OSM_COPYRIGHT_URL = "https://www.openstreetmap.org/copyright"
LICENSE = "ODbL-1.0"
MAX_BOUNDARY_AREA_KM2 = 1000
TAGS: dict[str, object] = {
    "highway": [
        "cycleway",
        "path",
        "track",
        "residential",
        "living_street",
        "unclassified",
        "tertiary",
        "secondary",
        "primary",
    ],
    "cycleway": True,
    "cycleway:left": True,
    "cycleway:right": True,
    "cycleway:both": True,
    "cycleway:separation": True,
    "cycleway:left:separation": True,
    "cycleway:right:separation": True,
    "bicycle": ["yes", "designated", "permissive", "dismount"],
    "bicycle_road": True,
    "oneway:bicycle": True,
    "access": ["no", "private"],
    "surface": True,
    "smoothness": True,
    "maxspeed": True,
    "lit": True,
    "bridge": True,
    "tunnel": True,
    "segregated": True,
}


def _tag(value: object) -> str:
    if value is None:
        return ""
    try:
        if math.isnan(value):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value).strip().lower()


def classify_tags(tags: dict[str, object]) -> dict[str, object]:
    """Apply conservative, explainable OSM classification rules.

    A cycleway track is designated infrastructure but is not automatically
    called protected because the tag does not establish physical separation.
    """
    values = {key: _tag(value) for key, value in tags.items()}
    bicycle_allowed = values.get("bicycle") in {"yes", "designated", "permissive"}
    if values.get("bicycle") in {"no", "dismount"} or (values.get("access") in {"no", "private"} and not bicycle_allowed):
        return {"classification": "restricted", "classification_rule": "explicit_bicycle_or_access_restriction", "evidence_quality": "explicit_tag"}

    separation_values = [values.get(key, "") for key in (
        "cycleway:separation", "cycleway:left:separation", "cycleway:right:separation",
    )]
    if any(value in {"kerb", "bollard", "planter", "guard_rail", "jersey_barrier", "concrete_barrier"} for value in separation_values):
        return {"classification": "protected", "classification_rule": "explicit_physical_separation_tag", "evidence_quality": "explicit_tag"}

    cycleway_values = [values.get(key, "") for key in ("cycleway", "cycleway:left", "cycleway:right", "cycleway:both")]
    dedicated = {"lane", "track", "opposite_lane", "opposite_track"}
    if any(value in dedicated for value in cycleway_values):
        return {"classification": "dedicated", "classification_rule": "road_cycleway_designation", "evidence_quality": "tag_inferred_facility_type"}
    if "shared_lane" in cycleway_values:
        return {"classification": "shared_road", "classification_rule": "shared_lane_marking", "evidence_quality": "explicit_tag"}
    if values.get("highway") == "cycleway":
        return {"classification": "dedicated", "classification_rule": "highway_cycleway", "evidence_quality": "tag_inferred_facility_type"}
    if values.get("bicycle_road") in {"yes", "designated"}:
        return {"classification": "shared_road", "classification_rule": "bicycle_road_designation", "evidence_quality": "explicit_tag"}
    if values.get("highway") in {"path", "track"} and values.get("bicycle") in {"yes", "designated", "permissive"}:
        if values.get("foot") not in {"no", "private"}:
            return {"classification": "shared_use", "classification_rule": "bicycle_permitted_path_with_pedestrian_access", "evidence_quality": "tag_inferred_shared_use"}
        return {"classification": "dedicated", "classification_rule": "bicycle_only_path_or_track", "evidence_quality": "tag_inferred_facility_type"}
    if bicycle_allowed or values.get("highway") in {
        "residential", "living_street", "unclassified", "tertiary", "secondary", "primary"
    }:
        return {"classification": "bicycle_permitted", "classification_rule": "bicycle_permission_or_mapped_road_class", "evidence_quality": "incomplete_permission_evidence"}
    return {"classification": "unknown", "classification_rule": "insufficient_tags", "evidence_quality": "unknown"}


def _classify_feature(row: object) -> tuple[str, str, str, str]:
    tags = row.to_dict()
    overall = classify_tags(tags)
    directional = {}
    for side in ("left", "right", "both"):
        side_tags = dict(tags)
        for other in ("left", "right", "both"):
            side_tags.pop(f"cycleway:{other}", None)
            if other != "both":
                side_tags.pop(f"cycleway:{other}:separation", None)
        side_tags["cycleway"] = tags.get(f"cycleway:{side}")
        side_tags["cycleway:separation"] = tags.get(f"cycleway:{side}:separation", tags.get("cycleway:separation"))
        directional[side] = classify_tags(side_tags)
    return (
        str(overall["classification"]), str(overall["classification_rule"]),
        str(overall["evidence_quality"]), json.dumps(directional, sort_keys=True),
    )


class ExtractionError(Exception):
    """A local boundary or OSM extraction cannot be processed safely."""


def load_boundary(path: Path) -> tuple[BaseGeometry, str, float]:
    if not path.is_file():
        raise ExtractionError(f"boundary file not found: {path}")
    boundary = gpd.read_file(path)
    if boundary.empty or boundary.crs is None:
        raise ExtractionError("boundary file must contain features with a declared CRS")
    geographic = boundary.to_crs("EPSG:4326")
    geometry = make_valid(geographic.geometry.union_all())
    if geometry.is_empty or geometry.geom_type not in {"Polygon", "MultiPolygon"}:
        raise ExtractionError("boundary geometry must resolve to a non-empty polygon")
    metric_area_km2 = float(gpd.GeoSeries([geometry], crs="EPSG:4326").to_crs("EPSG:32188").area.sum() / 1_000_000)
    if metric_area_km2 > MAX_BOUNDARY_AREA_KM2:
        raise ExtractionError(f"boundary area exceeds the {MAX_BOUNDARY_AREA_KM2} km² extraction limit")
    boundary_hash = hashlib.sha256(geometry.wkb).hexdigest()
    return geometry, boundary_hash, metric_area_km2


def extract(boundary: BaseGeometry, cache_dir: Path) -> gpd.GeoDataFrame:
    cache_dir.mkdir(parents=True, exist_ok=True)
    ox.settings.use_cache = True
    ox.settings.cache_folder = str(cache_dir)
    ox.settings.overpass_rate_limit = True
    ox.settings.requests_timeout = 180
    features = ox.features_from_polygon(boundary, TAGS)
    if features.empty:
        return features
    if "geometry" not in features:
        raise ExtractionError("OSM response does not include feature geometry")
    features = features.reset_index()
    features["geometry"] = make_valid(features.geometry.array)
    features = features.set_crs("EPSG:4326", allow_override=True)
    classified = [_classify_feature(row) for _, row in features.drop(columns="geometry").iterrows()]
    features["classification"] = [item[0] for item in classified]
    features["classification_rule"] = [item[1] for item in classified]
    features["classification_evidence_quality"] = [item[2] for item in classified]
    features["directional_classifications"] = [item[3] for item in classified]
    return features


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boundary", type=Path, help="local polygon file defining the extraction area")
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw/osm"))
    parser.add_argument("--cache-dir", type=Path, default=Path("data/cache/osm"))
    parser.add_argument("--force", action="store_true", help="request a fresh snapshot when an identical extract exists")
    args = parser.parse_args(argv)
    if args.output_dir.resolve() == args.cache_dir.resolve():
        parser.error("--output-dir and --cache-dir must be different directories")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        polygon, boundary_hash, area_km2 = load_boundary(args.boundary)
        signature = hashlib.sha256(
            polygon.wkb + json.dumps(TAGS, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()[:16]
        output = args.output_dir / f"osm-cycling-{signature}.parquet"
        manifest_path = args.output_dir / f"osm-cycling-{signature}.manifest.json"
        if output.exists() and manifest_path.exists() and not args.force:
            print(f"OSM snapshot already recorded: {output}")
            return 0

        features = extract(polygon, args.cache_dir)
        if features.crs is None or features.crs.to_epsg() != 4326:
            raise ExtractionError("extracted features must use EPSG:4326")
        args.output_dir.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(output.name + ".tmp")
        features.to_parquet(temporary, index=False)
        os.replace(temporary, output)
        extracted_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        manifest = {
            "dataset_name": "openstreetmap_cycling_infrastructure",
            "source_url": "https://www.openstreetmap.org/",
            "license": LICENSE,
            "attribution": OSM_ATTRIBUTION,
            "attribution_url": OSM_COPYRIGHT_URL,
            "extracted_at": extracted_at,
            "effective_date": extracted_at,
            "coverage_start": None,
            "coverage_end": None,
            "boundary_sha256": boundary_hash,
            "boundary_area_km2": area_km2,
            "query_tags": TAGS,
            "file": output.name,
            "file_size": output.stat().st_size,
            "checksum_sha256": sha256_file(output),
            "schema_version": "source-tags-and-conservative-classification-v1",
            "pipeline_version": "osm-extractor-0.1",
            "processing_status": "extracted_classified",
            "record_count": len(features),
            "rejected_record_count": 0,
            "warnings": [
                "This is a current OSM extract; it does not represent historical infrastructure.",
                "Original OSM tags are preserved alongside conservative classification, rules, evidence quality, and directional side classifications.",
                "The `dedicated` class does not imply physical protection; no feature is labeled protected from the presence of highway=cycleway or cycleway=track alone.",
                "The query uses cached OSMnx requests and public Overpass services; reuse the cache and avoid repeated identical extracts.",
            ],
        }
        manifest_tmp = manifest_path.with_name(manifest_path.name + ".tmp")
        manifest_tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(manifest_tmp, manifest_path)
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
    except (ExtractionError, OSError, ValueError) as exc:
        print(f"OSM extraction failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
