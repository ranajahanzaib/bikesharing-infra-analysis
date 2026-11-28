import json
import contextlib
import io
import tempfile
import unittest
import zipfile
from pathlib import Path

from inspect_sources import InspectionError, build_manifest, inspect_input, main, parse_args


class InspectSourcesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_csv_schema_checksum_and_record_count_are_reported_without_mapping(self):
        csv_path = self.root / "year.csv"
        csv_path.write_text("station,trip count\nA,12\nB,19\n", encoding="utf-8")
        [result] = inspect_input(csv_path, 1024)
        self.assertEqual(result["columns"], ["station", "trip count"])
        self.assertEqual(result["record_count"], 2)
        self.assertEqual(result["rows_with_column_count_mismatch"], 0)
        self.assertEqual(len(result["checksum_sha256"]), 64)
        args = parse_args([str(csv_path)])
        manifest = build_manifest(args)
        self.assertEqual(manifest["datasets"][0]["processing_status"], "inspected_schema_only")

    def test_header_names_are_not_normalized_or_guessed(self):
        csv_path = self.root / "odd.csv"
        csv_path.write_text("Start station,started_at,not-a-duration\nx,y,z\n", encoding="utf-8")
        [result] = inspect_input(csv_path, 1024)
        self.assertEqual(result["columns"], ["Start station", "started_at", "not-a-duration"])

    def test_mismatched_row_width_is_counted_not_dropped(self):
        csv_path = self.root / "ragged.csv"
        csv_path.write_text("a,b\n1,2\n3\n", encoding="utf-8")
        [result] = inspect_input(csv_path, 1024)
        self.assertEqual(result["record_count"], 2)
        self.assertEqual(result["rows_with_column_count_mismatch"], 1)

    def test_zip_is_inspected_without_extracting(self):
        archive_path = self.root / "monthly.zip"
        with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("records.csv", "x;y\n1;2\n")
            archive.writestr("readme.txt", "not a trip table")
        [result] = inspect_input(archive_path, 1024)
        self.assertEqual(result["member_name"], "records.csv")
        self.assertEqual(result["columns"], ["x", "y"])
        self.assertFalse((self.root / "records.csv").exists())

    def test_zip_path_traversal_is_rejected(self):
        archive_path = self.root / "unsafe.zip"
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr("../../escape.csv", "a\n1\n")
        with self.assertRaisesRegex(InspectionError, "unsafe archive member path"):
            inspect_input(archive_path, 1024)

    def test_limits_and_unsupported_files_are_rejected(self):
        path = self.root / "large.csv"
        path.write_text("a\n12345\n", encoding="utf-8")
        with self.assertRaisesRegex(InspectionError, "byte limit"):
            inspect_input(path, 3)
        txt = self.root / "source.txt"
        txt.write_text("a,b", encoding="utf-8")
        with self.assertRaisesRegex(InspectionError, "unsupported file type"):
            inspect_input(txt, 1024)

    def test_manifest_marks_scope_and_preserves_source_metadata(self):
        path = self.root / "input.tsv"
        path.write_text("field\nvalue\n", encoding="utf-8")
        args = parse_args([str(path), "--source-url", "https://example.test/data", "--license", "CC-BY-4.0", "--effective-date", "2024-01-01"])
        manifest = build_manifest(args)
        self.assertIn("no normalization", manifest["inspection_scope"])
        self.assertEqual(manifest["datasets"][0]["source_url"], "https://example.test/data")
        self.assertEqual(manifest["datasets"][0]["license"], "CC-BY-4.0")
        self.assertIsNone(manifest["datasets"][0]["downloaded_at"])
        self.assertTrue(manifest["datasets"][0]["inspected_at"].endswith("Z"))
        self.assertEqual(json.loads(json.dumps(manifest))["datasets"][0]["record_count"], 1)

    def test_source_urls_with_credentials_or_secret_parameters_are_rejected(self):
        for url in [
            "https://user:password@example.test/data",
            "https://example.test/data?api_key=x",
            "https://example.test/data#access-token",
        ]:
            with self.subTest(url=url), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                parse_args(["input.csv", "--source-url", url])

    def test_manifest_cannot_overwrite_the_inspected_input(self):
        path = self.root / "source.csv"
        path.write_text("a\n1\n", encoding="utf-8")
        with contextlib.redirect_stderr(io.StringIO()):
            result = main([str(path), "--output", str(path)])
        self.assertEqual(result, 2)
        self.assertEqual(path.read_text(encoding="utf-8"), "a\n1\n")


if __name__ == "__main__":
    unittest.main()
