from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from tests.test_cn_collect import body, record, FORM, URL
from src.quant_alternative_data.evaluation.windows import swap, candidate, receipt, windows, completed
from src.quant_alternative_data.research.us_earnings.announcements import delays


class WindowTests(unittest.TestCase):
    def test_receipt_and_tamper(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "000001"
            folder.mkdir()
            (folder / "request.json").write_text(json.dumps(dict(form=FORM, url=URL)))
            raw = body(1, announcements=[record(1, announcementTitle="2019年年度报告")])
            page = folder / "page-0001.json"
            page.write_bytes(raw)
            done = folder / "complete.json"
            done.write_text(json.dumps(dict(total=1, pages={page.name:sha256(raw).hexdigest()},
                                            security_codes=["000001"], completed_at="2020-12-01")))
            self.assertEqual(candidate(*receipt(folder, set()), 2019), ("single", "1"))
            self.assertEqual(candidate(*receipt(folder, set()), 2018), ("no_match", None))
            with self.assertRaises(ValueError):
                completed(done)
            with self.assertRaises(ValueError):
                receipt(folder, {"000001"})
            page.write_bytes(raw + b" ")
            with self.assertRaises(ValueError):
                receipt(folder, set())

    def test_years_must_be_contiguous(self):
        keys = {("a", y) for y in range(2020, 2025)}
        self.assertEqual(windows(keys), {2024:1, 2025:0})
        self.assertEqual(windows(keys | {("b", 2025)}), windows(keys))

    def test_receipt_boundary(self):
        row = dict(ticker="A", fiscal_label="Q1", url="https://example.org/a", sha256="1"*64,
                   release_date="2025-05-01", published_at="2025-05-01T12:00:00-04:00",
                   first_seen_at="2025-05-01T17:00:00Z")
        self.assertIsNone(delays([row], row["first_seen_at"])["receipt_hours"])
        self.assertEqual(delays([row], "2025-05-01T18:00:00Z")["receipt_hours"]["median"], 1)

    def test_budget_and_breadth(self):
        have = {("a", y) for y in range(2020, 2025)}
        queue = [dict(code="b", year=y) for y in (2020, 2021)]
        extra = {("a", 2025): "1"}
        result = swap(have, queue, extra, 1)
        self.assertEqual(result["coverage"], {2024:1, 2025:1})
        self.assertEqual(result["codes_before"], result["codes_after"])
        self.assertEqual(swap(have, queue, extra, 2)["replacements"], 0)
        self.assertEqual(swap(have, queue[:1], extra, 0)["replacements"], 0)
