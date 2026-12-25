from datetime import datetime
import unittest

from src.quant_alternative_data.universe.match_cn import CHINA, match


def event(month, day, title="2023年年度报告"):
    stamp = datetime(2024, month, day, tzinfo=CHINA)
    return "000001", dict(title=title, announcement_id="1", revision_hint="",
                          announcement_time_ms=int(stamp.timestamp()*1000))


class TestMatching(unittest.TestCase):
    members = [dict(as_of="20240430", security="000001.SZ"),
               dict(as_of="20240531", security="000002.SZ")]

    def test_boundary_and_summary(self):
        rows = list(match(self.members, [event(3, 30), event(4, 29), event(4, 30),
                                       event(5, 31), event(4, 1, "2023年年度报告摘要")], 1))
        self.assertEqual([r["status"] for r in rows], ["outside", "selected", "absent", "outside"])
        self.assertEqual(rows[2]["month_end"], "2024-05-31")

    def test_incomplete_calendar(self):
        with self.assertRaises(ValueError):
            list(match(self.members, [], 2))
        with self.assertRaises(ValueError):
            list(match(self.members * 2, [], 2))
        with self.assertRaises(ValueError):
            list(match([self.members[0], dict(as_of="20240628", security="000001.SZ")], [], 1))
