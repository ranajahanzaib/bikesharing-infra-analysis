import io
import tempfile
import unittest
import zipfile
from email.message import Message
from pathlib import Path
from unittest.mock import patch

from download_bixi import (
    AcquisitionError,
    _AnnualArchiveParser,
    _validate_source_url,
    download_archive,
)


class FakeResponse(io.BytesIO):
    def __init__(self, body, status=200, headers=None, url="https://cdn.bixi.com/data.zip"):
        super().__init__(body)
        self.status = status
        self.headers = Message()
        self.headers["Content-Type"] = "application/zip"
        self.headers["Content-Length"] = str(len(body))
        for key, value in (headers or {}).items():
            self.headers[key] = value
        self._url = url

    def geturl(self):
        return self._url

    def getcode(self):
        return self.status


class DownloadBixiTests(unittest.TestCase):
    def test_discovers_annual_zip_links_by_heading_year(self):
        parser = _AnnualArchiveParser()
        parser.feed(
            "<h2>Trip History</h2><h3>2024</h3>"
            '<a href="https://cdn.bixi.com/2024.zip">Download (ZIP)</a>'
            "<h3>2025</h3><a href='/2025.zip'>Download (ZIP)</a>"
        )
        self.assertEqual(parser.links[2024], "https://cdn.bixi.com/2024.zip")
        self.assertEqual(parser.links[2025], "/2025.zip")

    def test_source_urls_require_https_and_bixi_host(self):
        self.assertEqual(_validate_source_url("https://cdn.bixi.com/a.zip"), "https://cdn.bixi.com/a.zip")
        for url in ["http://cdn.bixi.com/a.zip", "https://example.com/a.zip", "https://user:pass@bixi.com/a.zip"]:
            with self.subTest(url=url), self.assertRaises(AcquisitionError):
                _validate_source_url(url)

    def test_download_validates_zip_and_publishes_atomically(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            archive.writestr("trips.csv", "a,b\n1,2\n")
        body = buffer.getvalue()
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "trips.zip"
            response = FakeResponse(body)
            with patch("urllib.request.urlopen", return_value=response):
                size, checksum = download_archive("https://cdn.bixi.com/data.zip", target, 1024)
            self.assertEqual(size, len(body))
            self.assertEqual(len(checksum), 64)
            self.assertTrue(zipfile.is_zipfile(target))
            self.assertFalse(target.with_name("trips.zip.part").exists())

    def test_download_rejects_content_exceeding_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "trips.zip"
            response = FakeResponse(b"x" * 10)
            with patch("urllib.request.urlopen", return_value=response), self.assertRaisesRegex(AcquisitionError, "byte limit"):
                download_archive("https://cdn.bixi.com/data.zip", target, 5)


if __name__ == "__main__":
    unittest.main()
