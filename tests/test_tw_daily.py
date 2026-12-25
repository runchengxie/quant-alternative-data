import json
from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest

from src.quant_alternative_data.collection.tw_daily import normalize, store


def page(clock="5500", title="sample", issued="1151225"):
    data = {"出表日期": issued, "發言日期": "1151224", "發言時間": clock,
            "公司代號": "0001", "主旨 ": title}
    return json.dumps([data, data]).encode()


class DailyTests(unittest.TestCase):
    def test_time_and_idempotence(self):
        day, records = normalize(page())
        self.assertEqual(day.isoformat(), "2026-12-25")
        self.assertEqual(list(records.values()), [("0001", "2026-12-24T00:55:00+08:00", "sample")])
        receipt = datetime(2026, 12, 26, tzinfo=timezone.utc)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(store(root, page(), receipt)["added"], 1)
            self.assertEqual(store(root, page("005500", issued="1151226"), receipt)["added"], 0)
            self.assertEqual(store(root, page(title="new"), receipt)["added"], 1)
            (root / ".git").mkdir()
            with self.assertRaises(ValueError):
                store(root, page(), receipt)

    def test_reject_invalid(self):
        for raw in (page("246000"), page("abc"), page(title=" "), page(issued="1151222"), b"[]"):
            with self.assertRaises(ValueError):
                normalize(raw)
