import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from src.quant_alternative_data.collection import sec_bulk as bulk


class Bulk(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(bulk, "git_marker", return_value=False))
        self.out = self.root / "scan"
        self.cik = "0000000111"
        self.name = f"CIK{self.cik}.json"
        self.acc = "0000000111-23-000003"
        self.key = (self.acc, "2022-12-31", "2023-03-03")
        self.fact = dict(form="10-K", accn=self.acc, end=self.key[1], filed=self.key[2], val=105)

    def archive(self, prefix, label, entries):
        path = self.root / (label + ".zip")
        with ZipFile(path, "w") as target:
            for name, record in entries.items():
                target.writestr(name, json.dumps(record))
        meta = dict(url=bulk.BASE + prefix + "/" + path.name, bytes=path.stat().st_size,
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(), received_at="2026-12-28T03:00:00Z")
        path.with_suffix(".meta").write_text(json.dumps(meta))

    def pair(self, identity=True):
        older = "CIK0000000111-submissions-001.json"
        page = dict(accessionNumber=[self.acc], reportDate=[self.key[1]], filingDate=[self.key[2]], form=["10-K"])
        recent = {k: [] for k in page}
        issuer = dict(cik=self.cik, filings=dict(recent=recent, files=[dict(name=older, filingTo="2023-03-03")]))
        self.archive("bulkdata", "submissions", {self.name: issuer, older: page})
        row = {"facts": {"us-gaap": {"Assets": {"units": {"USD": [self.fact]}}}}}
        if identity:
            row["cik"] = 111
        self.archive("xbrl", "companyfacts", {self.name: row})

    def test_pin_the_receipt_to_the_archive_in_the_study(self):
        self.pair()
        with self.assertRaises(ValueError):
            bulk.checked(self.root, "bulkdata", "submissions", expected_digest="0"*64)
        path = self.root/"submissions.zip"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.assertEqual(path, bulk.checked(self.root, "bulkdata", "submissions", expected_digest=digest))

    def test_history_and_distinct_receipts(self):
        self.pair()
        result = bulk.run(self.root, self.out)
        self.assertEqual((result["issuers"], result["accessions"], result["years"]), (1, 1, {1: 1}))
        with self.assertRaises(FileExistsError):
            bulk.run(self.root, self.out)

    def test_missing_internal_id_is_not_inferred_from_filename(self):
        self.pair(False)
        result = bulk.run(self.root, self.out)
        self.assertEqual(result["issuers"], 0)
        with (self.out / "coverage.csv").open() as source:
            self.assertEqual(next(csv.DictReader(source))["state"], "identity_review")

    def test_no_replacement_by_a_later_fact(self):
        for change in [dict(form="10-K/A"), dict(accn="other"), dict(filed="2023-03-04"),
                       dict(end="2021-12-31"), dict(start="2022-01-01")]:
            self.assertEqual(list(bulk.join([self.key], [self.fact | change]))[0][-1], "missing")
        self.assertEqual(list(bulk.join([self.key], [self.fact, self.fact | dict(val=1)]))[0][-1], "conflict")
        keys = [self.key, ("other", *self.key[1:])]
        self.assertEqual([r[-1] for r in bulk.join(keys, [self.fact])], ["multiple", "multiple"])

    def test_corrupt_archive_stops_before_writing(self):
        self.pair()
        with (self.root / "companyfacts.zip").open("ab") as f:
            f.write(b"x")
        with self.assertRaises(ValueError):
            bulk.run(self.root, self.out)
        self.assertFalse(self.out.exists())
