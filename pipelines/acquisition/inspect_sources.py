#!/usr/bin/env python3
"""Inspect local CSV/ZIP inputs and write provenance manifests without extraction."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import posixpath
import stat
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import BinaryIO, TextIO
from urllib.parse import parse_qsl, urlsplit

DEFAULT_MAX_BYTES = 8 * 1024**3
CHUNK_SIZE = 1024 * 1024


class InspectionError(Exception):
    """An input cannot be safely inspected as a supported CSV source."""


def digest_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_csv(source: BinaryIO, name: str, max_bytes: int) -> dict[str, object]:
    """Count CSV records and report the exact header without normalizing fields."""
    sample = source.read(min(65536, max_bytes + 1))
    if len(sample) > max_bytes:
        raise InspectionError(f"{name}: sample exceeds configured byte limit")
    try:
        sample_text = sample.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise InspectionError(f"{name}: CSV is not UTF-8/UTF-8-BOM encoded") from exc
    try:
        dialect = csv.Sniffer().sniff(sample_text[:8192], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    text = _Utf8Text(source, sample)
    try:
        reader = csv.reader(text, dialect=dialect, strict=True)
        try:
            header = next(reader, None)
        except (csv.Error, UnicodeDecodeError) as exc:
            raise InspectionError(f"{name}: could not read CSV header: {exc}") from exc
        if header is None or not header:
            raise InspectionError(f"{name}: CSV is empty or has no header")
        width = len(header)
        records = 0
        mismatched = 0
        try:
            for row in reader:
                records += 1
                if len(row) != width:
                    mismatched += 1
        except (csv.Error, UnicodeDecodeError) as exc:
            raise InspectionError(f"{name}: malformed CSV near physical line {reader.line_num}: {exc}") from exc
        schema = json.dumps(header, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return {
            "member_name": name,
            "columns": header,
            "column_count": width,
            "schema_version": hashlib.sha256(schema).hexdigest(),
            "record_count": records,
            "rows_with_column_count_mismatch": mismatched,
            "delimiter": dialect.delimiter,
            "encoding": "utf-8-sig",
        }
    finally:
        text.close()


class _Utf8Text:
    """Incremental UTF-8 decoder that replays the sniffed prefix without seeking."""

    def __init__(self, source: BinaryIO, prefix: bytes) -> None:
        self._stream: TextIO = io.TextIOWrapper(
            io.BufferedReader(_PrefixReader(source, prefix)), encoding="utf-8-sig", newline=""
        )

    def __iter__(self):
        return iter(self._stream)

    def close(self) -> None:
        self._stream.close()


class _PrefixReader(io.RawIOBase):
    """Replays bytes already consumed for dialect detection, then streams source."""

    def __init__(self, source: BinaryIO, prefix: bytes) -> None:
        self._source = source
        self._prefix = memoryview(prefix)
        self._offset = 0

    def readable(self) -> bool:
        return True

    def readinto(self, buffer: bytearray) -> int:
        count = min(len(buffer), len(self._prefix) - self._offset)
        if count:
            buffer[:count] = self._prefix[self._offset : self._offset + count]
            self._offset += count
        if count == len(buffer):
            return count
        chunk = self._source.read(len(buffer) - count)
        buffer[count : count + len(chunk)] = chunk
        return count + len(chunk)


def safe_zip_members(archive: zipfile.ZipFile, max_bytes: int) -> list[zipfile.ZipInfo]:
    members: list[zipfile.ZipInfo] = []
    total = 0
    for info in archive.infolist():
        name = info.filename.replace("\\", "/")
        normalized = posixpath.normpath(name)
        mode = info.external_attr >> 16
        if name.startswith("/") or normalized == ".." or normalized.startswith("../") or ":" in name.split("/")[0]:
            raise InspectionError(f"unsafe archive member path: {info.filename}")
        if stat.S_ISLNK(mode):
            raise InspectionError(f"archive symlink is not allowed: {info.filename}")
        if info.is_dir():
            continue
        total += info.file_size
        if total > max_bytes:
            raise InspectionError(f"archive expands beyond configured byte limit ({max_bytes})")
        if info.file_size and info.compress_size == 0:
            raise InspectionError(f"invalid zero-sized compressed member: {info.filename}")
        if info.compress_size and info.file_size / info.compress_size > 1000:
            raise InspectionError(f"suspicious compression ratio in {info.filename}")
        if name.lower().endswith(".zip"):
            raise InspectionError(f"nested archives are not supported: {info.filename}")
        if name.lower().endswith(".csv"):
            members.append(info)
    if not members:
        raise InspectionError("archive contains no CSV members")
    return members


def inspect_input(path: Path, max_bytes: int) -> list[dict[str, object]]:
    if not path.is_file():
        raise InspectionError(f"input does not exist or is not a regular file: {path}")
    if path.stat().st_size > max_bytes:
        raise InspectionError(f"input exceeds configured byte limit: {path}")
    checksum = digest_file(path)
    common: dict[str, object] = {
        "source_file": path.name,
        "file_size": path.stat().st_size,
        "checksum_sha256": checksum,
    }
    if zipfile.is_zipfile(path):
        results = []
        try:
            with zipfile.ZipFile(path) as archive:
                for info in safe_zip_members(archive, max_bytes):
                    try:
                        with archive.open(info) as member:
                            schema = read_csv(member, info.filename, max_bytes)
                    except (zipfile.BadZipFile, RuntimeError) as exc:
                        raise InspectionError(f"could not read archive member {info.filename}: {exc}") from exc
                    results.append({**common, **schema})
        except zipfile.BadZipFile as exc:
            raise InspectionError(f"invalid ZIP archive: {path}") from exc
        return results
    if path.suffix.lower() not in {".csv", ".tsv"}:
        raise InspectionError(f"unsupported file type (expected CSV, TSV, or ZIP): {path}")
    with path.open("rb") as source:
        return [{**common, **read_csv(source, path.name, max_bytes)}]


def build_manifest(args: argparse.Namespace) -> dict[str, object]:
    entries = []
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    for raw_path in args.inputs:
        for item in inspect_input(Path(raw_path), args.max_bytes):
            entries.append({
                "dataset_name": args.dataset_name or Path(raw_path).stem,
                "source_url": args.source_url,
                "license": args.license,
                "downloaded_at": None,
                "inspected_at": timestamp,
                "effective_date": args.effective_date,
                "coverage_start": args.coverage_start,
                "coverage_end": args.coverage_end,
                "pipeline_version": "source-inspector-0.1",
                "processing_status": "inspected_schema_only",
                "rejected_record_count": None,
                **item,
            })
    return {"manifest_version": 1, "generated_at": timestamp, "inspection_scope": "local source schema and file integrity only; no normalization or research analysis", "datasets": entries}


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", help="Local CSV, TSV, or ZIP files to inspect")
    parser.add_argument("--output", default="-", help="Manifest JSON path (default: stdout)")
    parser.add_argument("--dataset-name", help="Source dataset name")
    parser.add_argument("--source-url", help="Original source URL; recorded verbatim")
    parser.add_argument("--license", help="Source license identifier or URL")
    parser.add_argument("--effective-date", help="Source effective/snapshot date (YYYY-MM-DD)")
    parser.add_argument("--coverage-start", help="Coverage start date (YYYY-MM-DD)")
    parser.add_argument("--coverage-end", help="Coverage end date (YYYY-MM-DD)")
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES, help=f"Maximum input or total expanded archive bytes (default: {DEFAULT_MAX_BYTES})")
    args = parser.parse_args(argv)
    if args.max_bytes < 1:
        parser.error("--max-bytes must be positive")
    if args.source_url:
        try:
            parts = urlsplit(args.source_url)
            query_names = {name.lower().replace("-", "_") for name, _ in parse_qsl(parts.query)}
        except ValueError:
            parser.error("--source-url must be a valid URL")
        sensitive_names = {"key", "api_key", "apikey", "access_token", "auth", "authorization", "client_secret", "credential", "password", "secret", "signature", "sig", "token"}
        if parts.username or parts.password or parts.fragment or query_names & sensitive_names:
            parser.error("--source-url must not contain credentials, secret query parameters, or a fragment")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        manifest = build_manifest(args)
        rendered = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
        if args.output == "-":
            sys.stdout.write(rendered)
        else:
            output = Path(args.output)
            if any(output.resolve() == Path(item).resolve() for item in args.inputs):
                raise InspectionError("manifest output path must not overwrite an input file")
            output.parent.mkdir(parents=True, exist_ok=True)
            temporary = output.with_name(output.name + ".tmp")
            temporary.write_text(rendered, encoding="utf-8")
            os.replace(temporary, output)
    except (InspectionError, OSError, zipfile.BadZipFile) as exc:
        print(f"source inspection failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
