"""Every announcement, PDF body and response used here is SYNTHETIC. Nothing is requested."""
from datetime import datetime, timezone
from email.message import Message
from hashlib import sha256
from http.client import IncompleteRead
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError
import urllib.request
from urllib.response import addinfourl

from src.quant_alternative_data.collection import cn_pdf
from src.quant_alternative_data.processing.cninfo_index import parse
from tests.test_cninfo_index import page, record

PDF = b"%PDF-1.4\nSYNTHETIC\n%%EOF\r\n"
PATH = "finalpage/2000-01-01/1001.PDF"
URL = "https://static.cninfo.com.cn/" + PATH


class FetchTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.root = self.base / "archive"
        self.folder = self.root / "finalpage/2000-01-01/1001"
        self.record = parse(page(record()))[0]
        self.requests = []
        self.reply()
        test = self

        def https_open(handler, request):
            test.requests.append((request.get_method(), request.full_url, request.timeout))
            if isinstance(test.body, Exception):
                raise test.body
            headers = Message()
            for name, value in test.headers.items():
                headers[name] = value
            response = addinfourl(io.BytesIO(test.body), headers, request.full_url, test.status)
            response.msg = "synthetic"
            return response

        self.enterContext(patch.object(urllib.request.HTTPSHandler, "https_open", https_open))

    def reply(self, body=PDF, status=200, **headers):
        self.body, self.status = body, status
        self.headers = {name.replace("_", "-"): value for name, value in headers.items()}

    def fetch(self, root=None, **changes):
        return cn_pdf.fetch(self.record | changes, root or self.root)

    def assertStops(self, message, requests=1, **options):
        self.requests.clear()
        with self.assertRaisesRegex(ValueError, message):
            self.fetch(**options)
        self.assertEqual(len(self.requests), requests)

    def files(self):
        return sorted(p.name for p in self.base.rglob("*") if p.is_file())

    def test_saves_exact_bytes_and_receipt_then_resumes_offline(self):
        self.reply(Content_Length=str(len(PDF)))
        before = datetime.now(timezone.utc).replace(microsecond=0)
        result = self.fetch()
        self.assertEqual(self.requests, [("GET", URL, cn_pdf.TIMEOUT)])
        self.assertEqual((self.folder / "1001.PDF").read_bytes(), PDF)
        receipt = json.loads((self.folder / "receipt.json").read_bytes())
        moment = datetime.fromisoformat(receipt["retrieved_at"])
        self.assertTrue(before <= moment <= datetime.now(timezone.utc))
        self.assertEqual(receipt, dict(
            announcement_id="1001", url=URL, bytes=len(PDF), sha256=sha256(PDF).hexdigest(),
            retrieved_at=receipt["retrieved_at"]))
        self.assertEqual(result, receipt | {
            "path": str(self.folder / "1001.PDF"), "downloaded": True})
        # The index lists one announcement once per security; the document is the same.
        self.assertEqual(self.fetch(security_code="200001"), result | {"downloaded": False})
        self.assertEqual(len(self.requests), 1)
        self.assertEqual(self.files(), ["1001.PDF", "receipt.json"])

    def test_lowercase_extension_preserves_source_url(self):
        self.reply()
        record = self.fetch(adjunct_path=PATH.lower())
        self.assertEqual(self.requests, [("GET", URL.lower(), cn_pdf.TIMEOUT)])
        self.assertEqual(record["url"], URL.lower())
        self.assertEqual((self.folder/"1001.PDF").read_bytes(), PDF)
        self.assertStops("receipt", 0)

    def test_rejects_other_paths_without_a_request(self):
        for path in ("finalpage/2000-01-01/1001.Pdf", "finalpage/2000-02-30/1001.PDF",
                     "finalpage/2000-1-1/1001.PDF", "finalpage/2000-01-01/1002.PDF",
                     "/" + PATH, "x/" + PATH, PATH + "\n", PATH + "?a=1", URL, None,
                     "finalpage/2000-01-01/../1001.PDF", "finalpage/２000-01-01/1001.PDF"):
            with self.subTest(path=path):
                self.assertStops("", 0, adjunct_path=path)
        self.assertStops("adjunct_path", 0, announcement_id=1001)
        with self.assertRaises(ValueError):
            cn_pdf.fetch(None, self.root)
        self.assertFalse(self.root.exists())

    def test_root_must_be_absolute_outside_git_and_without_inner_symlinks(self):
        (self.base / "checkout/.git").mkdir(parents=True)
        self.root.mkdir()
        (self.root / "finalpage").symlink_to(self.base)
        for root, message in ((Path("relative"), "absolute"), (str(self.root), "absolute"),
                              (self.base / "checkout/new", "outside any Git"),
                              (cn_pdf.REPO / "new", "outside any Git"), (self.root, "Symlink")):
            with self.subTest(root=root):
                self.assertStops(message, 0, root=root)

    def test_refusals_and_connection_errors_stop_after_one_request(self):
        for status in (204, 206, 304, 403, 404, 429, 500, 503):
            with self.subTest(status=status):
                self.reply(status=status)
                self.assertStops(f"HTTP {status}")
        for error in (URLError("synthetic"), TimeoutError(), IncompleteRead(b"")):
            with self.subTest(error=error):
                self.reply(error)
                self.assertStops("connection failed")
        self.assertFalse(self.root.exists())

    def test_redirects_are_not_followed(self):
        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status):
                self.reply(status=status, Location=URL)
                self.assertStops("redirect")
        self.assertFalse(self.root.exists())

    def test_size_and_time_are_bounded(self):
        with patch.object(cn_pdf, "MAX_BYTES", len(PDF)):
            self.fetch()
        self.folder.rename(self.base / "kept")
        with patch.object(cn_pdf, "MAX_BYTES", len(PDF) - 1):
            for headers in ({}, {"Content_Length": str(len(PDF))}):
                self.reply(**headers)
                self.assertStops("too large")
        self.reply()
        with patch.object(cn_pdf, "DEADLINE", -1):
            self.assertStops("too long")
        self.assertFalse(self.folder.exists())

    def test_rejects_truncated_or_non_pdf_bodies(self):
        for body, message in ((b"", "signature"), (b"<html>%PDF-1.4 %%EOF", "signature"),
                              (PDF[:-4], "end marker"), (PDF + b"more", "end marker")):
            with self.subTest(body=body):
                self.reply(body)
                self.assertStops(message)
        for length, message in ((str(len(PDF) + 1), "truncated"), ("-1", "Content-Length")):
            self.reply(Content_Length=length)
            self.assertStops(message)
        self.assertFalse(self.root.exists())

    def test_changed_archive_is_refused_and_left_alone(self):
        self.fetch()
        pdf, receipt = self.folder / "1001.PDF", self.folder / "receipt.json"
        saved = receipt.read_bytes()
        fields = json.loads(saved)
        other = PDF.replace(b"SYNTHETIC", b"synthetic")
        cases = [(pdf, other), (pdf, None), (receipt, None), (receipt, b"{"), (receipt, b"[]"),
                 (self.folder / "extra", b"")]
        cases += [(receipt, json.dumps(fields | change).encode()) for change in (
            {"url": URL + "x"}, {"announcement_id": "1002"}, {"bytes": 1}, {"sha256": "0" * 64},
            {"retrieved_at": None}, {"retrieved_at": "2000-01-01T00:00:00"},
            {"retrieved_at": "2000-01-01T00:00:00+08:00"}, {"extra": 1})]
        for path, content in cases:
            with self.subTest(path=path.name, content=content):
                path.unlink(missing_ok=True)
                if content is not None:
                    path.write_bytes(content)
                self.assertStops("", 0)
                self.assertEqual(path.read_bytes() if path.exists() else None, content)
                path.unlink(missing_ok=True)
                pdf.write_bytes(PDF)
                receipt.write_bytes(saved)
        self.assertFalse(self.fetch()["downloaded"])
        pdf.rename(self.base / "moved")
        pdf.symlink_to(self.base / "moved")
        self.assertStops("Not a regular file", 0)

    def test_interrupted_write_leaves_nothing_and_can_resume(self):
        real = cn_pdf.save

        def crash(path, raw):
            if path.name == "receipt.json":
                raise KeyboardInterrupt
            real(path, raw)

        with patch.object(cn_pdf, "save", crash), self.assertRaises(KeyboardInterrupt):
            self.fetch()
        self.assertEqual(self.files(), [])
        self.assertEqual(list(self.folder.parent.iterdir()), [])
        self.assertTrue(self.fetch()["downloaded"])


if __name__ == "__main__":
    unittest.main()
