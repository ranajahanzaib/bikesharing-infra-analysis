#!/usr/bin/env python3
"""Discover and optionally download a BIXI annual trip archive with provenance."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

OPEN_DATA_PAGE = "https://bixi.com/en/open-data"
ALLOWED_HOSTS = {"bixi.com", "www.bixi.com", "cdn.bixi.com"}
USER_AGENT = "VeloAtlas/0.1"
CHUNK_SIZE = 1024 * 1024
DEFAULT_MAX_BYTES = 8 * 1024**3


class AcquisitionError(Exception):
    """A source could not be discovered or downloaded safely."""


class _AnnualArchiveParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._heading = False
        self._heading_text = ""
        self._anchor_href: str | None = None
        self._anchor_text = ""
        self.year: int | None = None
        self.links: dict[int, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"h1", "h2", "h3", "h4"}:
            self._heading = True
            self._heading_text = ""
        elif tag == "a":
            self._anchor_href = dict(attrs).get("href")
            self._anchor_text = ""

    def handle_data(self, data: str) -> None:
        if self._heading:
            self._heading_text += data
        if self._anchor_href is not None:
            self._anchor_text += data

    def handle_endtag(self, tag: str) -> None:
        if tag in {"h1", "h2", "h3", "h4"} and self._heading:
            match = re.search(r"\b(20\d{2})\b", self._heading_text)
            if match:
                self.year = int(match.group(1))
            self._heading = False
        elif tag == "a" and self._anchor_href is not None:
            if self.year is not None and "download" in self._anchor_text.lower() and "zip" in self._anchor_text.lower():
                self.links[self.year] = self._anchor_href
            self._anchor_href = None
            self._anchor_text = ""


def _validate_source_url(url: str) -> str:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS or parts.username or parts.password:
        raise AcquisitionError("source URL must use HTTPS and a BIXI-owned host")
    return url


def discover_archive_url(year: int, timeout: float = 20) -> str:
    request = urllib.request.Request(OPEN_DATA_PAGE, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            final_url = _validate_source_url(response.geturl())
            page = response.read(8 * 1024 * 1024 + 1)
    except (OSError, urllib.error.URLError) as exc:
        raise AcquisitionError(f"could not read the BIXI open-data page: {exc}") from exc
    if len(page) > 8 * 1024 * 1024:
        raise AcquisitionError("BIXI open-data page exceeded the 8 MiB limit")
    if urlsplit(final_url).hostname not in ALLOWED_HOSTS:
        raise AcquisitionError("BIXI open-data page redirected outside an allowed host")

    parser = _AnnualArchiveParser()
    parser.feed(page.decode("utf-8", errors="replace"))
    href = parser.links.get(year)
    if not href:
        available = ", ".join(map(str, sorted(parser.links))) or "none detected"
        raise AcquisitionError(f"no annual archive for {year}; available years: {available}")
    return _validate_source_url(urljoin(final_url, href))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_archive(url: str, target: Path, max_bytes: int, retries: int = 3) -> tuple[int, str]:
    """Download to a resumable part file, then atomically publish a valid ZIP."""
    url = _validate_source_url(url)
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_symlink():
        raise AcquisitionError("refusing to replace a symlink destination")
    partial = target.with_name(target.name + ".part")

    for attempt in range(retries):
        offset = partial.stat().st_size if partial.exists() else 0
        if offset > max_bytes:
            raise AcquisitionError(f"partial archive exceeds configured byte limit ({max_bytes})")
        headers = {"User-Agent": USER_AGENT, "Accept": "application/zip,application/octet-stream"}
        if offset:
            headers["Range"] = f"bytes={offset}-"
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                _validate_source_url(response.geturl())
                status = getattr(response, "status", response.getcode())
                content_type = response.headers.get_content_type().lower()
                if content_type not in {"application/zip", "application/octet-stream", "application/x-zip-compressed"}:
                    raise AcquisitionError(f"unexpected archive content type: {content_type}")
                append = offset > 0 and status == 206
                if append:
                    content_range = response.headers.get("Content-Range", "")
                    if not content_range.startswith(f"bytes {offset}-"):
                        raise AcquisitionError("server returned an invalid range response")
                else:
                    offset = 0

                declared = response.headers.get("Content-Length")
                if declared and offset + int(declared) > max_bytes:
                    raise AcquisitionError(f"archive exceeds configured byte limit ({max_bytes})")

                written = offset
                mode = "ab" if append else "wb"
                with partial.open(mode) as destination:
                    while chunk := response.read(CHUNK_SIZE):
                        written += len(chunk)
                        if written > max_bytes:
                            raise AcquisitionError(f"archive exceeds configured byte limit ({max_bytes})")
                        destination.write(chunk)
                if declared and written != offset + int(declared):
                    raise OSError("download ended before the declared content length")
                if not zipfile.is_zipfile(partial):
                    raise AcquisitionError("downloaded file is not a valid ZIP archive")
                checksum = _sha256(partial)
                os.replace(partial, target)
                return target.stat().st_size, checksum
        except AcquisitionError:
            raise
        except (OSError, urllib.error.URLError, ValueError) as exc:
            if attempt + 1 >= retries:
                raise AcquisitionError(f"download failed after {retries} attempts: {exc}") from exc
            time.sleep(2**attempt)
    raise AcquisitionError("download failed")


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", type=int, help="year shown on the official BIXI open-data page")
    parser.add_argument("--output-dir", type=Path, default=Path("data/raw/bixi"))
    parser.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    parser.add_argument("--dry-run", action="store_true", help="discover and print the archive URL without downloading")
    parser.add_argument("--force", action="store_true", help="replace an existing local archive")
    args = parser.parse_args(argv)
    if not 2000 <= args.year <= 2100:
        parser.error("year must be between 2000 and 2100")
    if args.max_bytes < 1:
        parser.error("--max-bytes must be positive")
    return args


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        url = discover_archive_url(args.year)
        if args.dry_run:
            print(json.dumps({"year": args.year, "source_url": url, "downloaded": False}, indent=2))
            return 0

        archive = args.output_dir / f"bixi_trips_{args.year}.zip"
        manifest_path = args.output_dir / f"bixi_trips_{args.year}.manifest.json"
        if archive.exists() and manifest_path.exists() and not args.force:
            print(f"BIXI archive already recorded: {archive}")
            return 0
        if archive.exists() and not args.force:
            raise AcquisitionError(f"archive exists without its manifest: {archive}; inspect it or pass --force to replace it")
        size, checksum = download_archive(url, archive, args.max_bytes)
        manifest = {
            "dataset_name": f"bixi_trips_{args.year}",
            "source_url": url,
            "license": "CC-BY-4.0; attribution to BIXI Montréal is required",
            "downloaded_at": _timestamp(),
            "effective_date": None,
            "coverage_start": None,
            "coverage_end": None,
            "checksum_sha256": checksum,
            "file_size": size,
            "schema_version": None,
            "pipeline_version": "bixi-downloader-0.1",
            "processing_status": "downloaded_not_inspected",
            "record_count": None,
            "rejected_record_count": None,
            "archive": archive.name,
            "warnings": ["Archive schema and coverage dates are not inferred; inspect the downloaded files before processing."],
        }
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = manifest_path.with_name(manifest_path.name + ".tmp")
        temporary.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, manifest_path)
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
    except (AcquisitionError, OSError) as exc:
        print(f"BIXI acquisition failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
