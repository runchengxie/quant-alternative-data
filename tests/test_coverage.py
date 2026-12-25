import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from src.quant_alternative_data.universe.coverage import month_ends, positive, rank
from src.quant_alternative_data.research.us_earnings.local_html import inspect


class CoverageTests(unittest.TestCase):
    def test_month_end_requires_following_session_and_every_month(self):
        days = [f"2020{m:02}28" for m in range(1, 13)] + ["20210104"]
        self.assertEqual(month_ends(days, 2020, 2020)[-1], ("20201228", "20210104"))
        for incomplete in (days[:-1], days[1:], days[:3] + days[4:], days + days):
            with self.assertRaises(ValueError):
                month_ends(incomplete, 2020, 2020)

    def test_rank_and_invalid_cap(self):
        self.assertEqual(rank({"Z": 3, "B": 1, "A": 1}, 2), ["Z", "A"])
        for x in [None, 0, -1, float("nan"), float("inf")]:
            self.assertFalse(positive(x))

    def test_only_a_single_matching_source_can_be_parsed(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            record = dict(url="https://example.org/sample.htm", id="example",
                          sha256=hashlib.sha256(b"test").hexdigest())
            p = folder / "sample.htm"
            parser = Mock()
            doc = parser.return_value.parse.return_value
            doc.text.return_value = "Inventories"
            doc.tables = [1]
            p.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                inspect(folder, [record], parser)
            parser.assert_not_called()
            p.write_bytes(b"test")
            self.assertTrue(inspect(folder, [record], parser)[0]["inventory_mentioned"])
            (folder / "other").mkdir()
            (folder / "other" / p.name).write_bytes(b"test")
            with self.assertRaises(ValueError):
                inspect(folder, [record], parser)
