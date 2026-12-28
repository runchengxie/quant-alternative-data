"""Synthetic saved pages. No live requests or issuer data."""

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from src.quant_alternative_data.paths import ROOT
from src.quant_alternative_data.processing.desk_catalog import catalog
from src.quant_alternative_data.processing.filings import ingest
from tests.test_cninfo_index import page, record


SEEN = "2026-02-02T09:00:00+08:00"


def prepare(folder):
    index = folder / "index.sqlite"
    raw = folder / "page.json"
    item = record(secCode="000001,000002", announcementTitle="合成更正公告")
    raw.write_bytes(json.dumps(page(item, item, record("1002"))).encode())
    with closing(sqlite3.connect(index)) as db:
        ingest(db, [raw, raw])
    review = dict(
        schema="cninfo-review.v1",
        entities=[
            {"issuer": "SYN", "market": "SZSE", "code": code, "seen": SEEN,
             "from": "2025-01-01", "to": None, "parent": None, "aliases": ["Demo"]}
            for code in ("000001", "000002")
        ],
        filings=[dict(id="1001", issuer="SYN", market="SZSE", day="2026-02-01",
                      form="notice", seen=SEEN, published=None,
                      index_sha256=sha256(raw.read_bytes()).hexdigest())],
    )
    return index, review


def convert(index, review):
    selection = index.with_name("review.json")
    selection.write_text(json.dumps(review), encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-B", "-m", "src.quant_alternative_data",
         "cninfo-catalog", index, selection],
        cwd=ROOT, capture_output=True, text=True,
    )


class DeskCatalog(TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.index, self.review = prepare(self.folder)

    def test_only_selected_receipts_and_no_inferred_timestamps(self):
        before = self.index.read_bytes()
        result = convert(self.index, self.review)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.index.read_bytes(), before)
        catalog = json.loads(result.stdout)
        self.assertEqual(catalog["schema"], "disclosures.v1")
        self.assertEqual(catalog["entities"], self.review["entities"])
        self.assertEqual(catalog["filings"], [
            dict(self.review["filings"][0], code=code, title="合成更正公告",
                 url="https://static.cninfo.com.cn/finalpage/2000-01-01/1001.PDF",
                 body_sha256=None, amends=None, claims=[], attachments=[], subject=None)
            for code in ("000001", "000002")
        ])

    def test_bad_review_or_missing_receipt_emits_nothing(self):
        item = self.review["filings"][0]
        for change in ({"id": "9999"}, {"index_sha256": "a" * 64},
                       {"market": "SEC"}, {"code": "000001"}, {"body_sha256": "a" * 64},
                       {"seen": "2026-02-02"}, {"published": "2026-02-03T01:00:00Z"}):
            with self.subTest(change=change):
                result = convert(self.index, dict(self.review, filings=[dict(item, **change)]))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertNotIn(str(self.folder), result.stderr)
        missing = self.folder / "missing.sqlite"
        self.assertNotEqual(convert(missing, self.review).returncode, 0)
        self.assertFalse(missing.exists())
        self.assertNotEqual(convert(self.index, dict(self.review, filings=[item, item])).returncode, 0)

    def test_later_page_cannot_add_a_code_to_an_earlier_receipt(self):
        second = self.folder / "later.json"
        raw = page(record(secCode="000003", announcementTitle="合成更正公告"))
        second.write_bytes(json.dumps(raw).encode())
        with closing(sqlite3.connect(self.index)) as db:
            ingest(db, [second])
        earlier = json.loads(convert(self.index, self.review).stdout)
        self.assertEqual([f["code"] for f in earlier["filings"]], ["000001", "000002"])
        self.review["filings"][0]["index_sha256"] = sha256(second.read_bytes()).hexdigest()
        later = json.loads(convert(self.index, self.review).stdout)
        self.assertEqual([f["code"] for f in later["filings"]], ["000003"])

    def test_no_download_or_index_mutation_even_with_an_unresolved_identity(self):
        with (
            closing(sqlite3.connect(self.index.as_uri() + "?mode=ro", uri=True)) as db,
            patch("socket.socket.connect", side_effect=AssertionError("network request")),
            patch("src.quant_alternative_data.collection.cn_pdf.fetch",
                  side_effect=AssertionError("PDF access")),
        ):
            out = catalog(db, dict(self.review, entities=[]))
            self.assertEqual(out["entities"], [])
            self.assertEqual(len(out["filings"]), 2)
            self.assertEqual(db.total_changes, 0)

    def test_rejects_a_catalog_too_large_for_the_workbench(self):
        entity = self.review["entities"][0]
        review = dict(self.review, entities=[dict(entity, aliases=["A" * 230] * 9200)])
        result = convert(self.index, review)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_supplying_a_false_digest_or_extra_field_fails_the_whole_selection(self):
        valid = self.review["filings"][0]
        other = dict(valid, id="1002")
        for change in ({"index_sha256": "f" * 64}, {"unreviewed": "secret"}):
            review = dict(self.review, filings=[valid, dict(other, **change)])
            result = convert(self.index, review)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("secret", result.stderr)
