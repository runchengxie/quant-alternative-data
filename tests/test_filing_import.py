import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from src.quant_alternative_data.processing.filings import ingest
from tests import test_cninfo_index as cn, test_sec_index as sec


class ImportTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def save(self, name, data):
        path = self.root / name
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_restart_after_cross_page_conflict(self):
        first = self.save("first", dict(query={}, items=[cn.record("1002")]))
        second = self.save("second", cn.page(
            cn.record("1001"), cn.record("1002", secCode="000002", announcementTitle="Conflict")))
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            ingest(self.db, [first, second])
        for table in ("pages", "filings", "receipts"):
            self.assertEqual(self.db.execute(f"SELECT count(*) FROM {table}").fetchone(), (1,))
        self.save("second", cn.page(cn.record("1001"), cn.record("1002", secCode="000002")))
        self.assertEqual(ingest(self.db, [first, second]), dict(imported=1, skipped=1, inserted=1))
        self.assertEqual(self.db.execute("SELECT count(*) FROM receipts").fetchone(), (3,))

    def test_sec_revisions(self):
        first = self.save("recent", sec.main(sec.row(1)))
        second = self.save("history", sec.page(sec.row(1), sec.row(2, "10-K/A")))
        self.assertEqual(ingest(self.db, [first, second], cik=42)["inserted"], 2)
        self.assertEqual(ingest(self.db, [first, second], cik=sec.CIK)["skipped"], 2)
        with self.assertRaises(ValueError):
            ingest(self.db, [first], cik=43)
