from collections import Counter
import csv
from datetime import date, datetime
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit

from src.quant_alternative_data.collection import cn_collect as ci
from src.quant_alternative_data.evaluation import filing_review as review
from src.quant_alternative_data.paths import LATE_INDEX


class LateFilingTest(TestCase):
    def test_public_evidence_matches_the_late_index_summary(self):
        with LATE_INDEX.open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(Counter(r["year"] for r in rows), {"2018": 1, "2019": 13})
        self.assertEqual(len({(r["code"], r["year"]) for r in rows}), len(rows))
        self.assertEqual(len({r["announcement_id"] for r in rows}), len(rows))
        for r in rows:
            with self.subTest(code=r["code"]):
                self.assertRegex(r["code"], r"^[0-9]{6}$")
                self.assertRegex(r["announcement_id"], r"^[0-9]{10}$")
                self.assertRegex(r["first_index_day"], r"^[0-9]{8}$")
                day = datetime.strptime(r["first_index_day"], "%Y%m%d").date()
                self.assertEqual(day.year, int(r["year"]) + 1)
                self.assertGreater(day, date(day.year, 4, 30))
                link = urlsplit(r["evidence_url"])
                self.assertEqual(link.scheme, "https")
                self.assertTrue(link.hostname and link.path)
                if r["year"] == "2018":
                    self.assertEqual(r["basis"], "missing_deadline")
                else:
                    self.assertIn(r["basis"], {"audit", "register", "notice"})


def item(i, title, day=12, **fields):
    time = datetime(2021, 4, day, tzinfo=ci.CHINA)
    row = dict(announcementId=str(i), secCode="000123", orgId="g123", secName="甲公司",
               announcementTime=int(time.timestamp() * 1000), announcementTitle=title,
               adjunctUrl=f"finalpage/2021-04-{day:02}/{i}.PDF")
    return row | fields


class ReviewTest(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.scope = self.home / "keys.csv"
        self.scope.write_text("code,year\n000123,2020\n000123,2019\n")
        self.sha = sha256(self.scope.read_bytes()).hexdigest()
        self.dates = self.home / "dates.csv"
        self.dates.write_text("code,year,actual\n000123,2020,20210412\n000123,2020,20210413\n")
        self.index = self.home / "index"
        self.index.mkdir()

    def record(self, *rows, parent=None, start="2020-01-01"):
        form = ci.build_form("000123", "g123", datetime.fromisoformat(start).date(),
                             datetime.fromisoformat("2021-12-31").date())
        data = dict(announcements=list(rows), totalAnnouncement=len(rows), hasMore=False)
        folder = (parent or self.index) / "000123"
        with patch.object(ci, "fetch", return_value=json.dumps(data).encode()):
            ci.collect(form, folder)
        return folder

    def run_check(self, *idx):
        return {r["year"]: r for r in review.check(
            self.scope, self.sha, idx or [self.index], self.dates)}

    def test_exclusions_precede_opening_saved_pages(self):
        self.record(item(1, "2020年年度报告", secCode="000456"))
        for code in ("000123", "000456"):
            with self.subTest(code=code), patch.object(review, "frozen_sample", return_value=[code]), \
                    patch.object(review, "pages_for", side_effect=AssertionError("excluded")):
                with self.assertRaisesRegex(ValueError, "Excluded"):
                    self.run_check()

    def test_one_row_per_key_and_missing_index(self):
        self.assertEqual(self.run_check()[2020]["state"], "no_index")
        self.record(item(1, "甲公司2020年年度报告"), item(2, "2020年度报告摘要"))
        result = self.run_check()
        self.assertEqual(result[2020]["state"], "one_title")
        self.assertEqual(result[2020]["date_check"], "overlap")
        self.assertEqual(result[2020]["titles"][0]["id"], "1")
        self.assertEqual(result[2019]["state"], "other_year")
        self.assertEqual(result[2019]["date_check"], "no_dates")
        self.assertNotIn("original_candidate", result[2020])

    def test_undated_summary_special_and_nonnumeric_year(self):
        self.record(item(1, "公司_2020年_年度报告终稿"), item(2, "2020年半年度报告"),
                    item(3, "2019年年度报告摘要"), item(4, "关于2020年年报的公告"))
        result = self.run_check()
        self.assertEqual(result[2019]["state"], "summary_only")
        self.assertEqual(result[2020]["state"], "nonstandard")
        self.assertEqual(len(result[2020]["titles"]), 1)
        self.assertEqual(review.title_role("二〇二〇年年度报告", 2020), "year")
        self.assertEqual(review.title_role("甲公司年报全文", 2020), "undated")
        self.assertEqual(review.title_role("2020年度报告（英文版）", 2020), "other")
        self.assertEqual(review.title_role("报告2019年年度报告_20200408", 2020), "other")
        self.assertEqual(review.title_role("2019年年度报告", 2020), "other")

    def test_multiversion_and_evidence_conflicts(self):
        self.record(item(1, "2020年年度报告"), item(2, "2020年年度报告（修订版）", 13))
        r = self.run_check()[2020]
        self.assertEqual((r["state"], r["date_check"]), ("marked_sequence", "same_dates"))
        self.assertEqual([t["marked"] for t in r["titles"]], [False, True])
        self.assertEqual(r["receipts"][0]["total"], 2)
        self.assertIn("hash", r["receipts"][0])
        self.assertEqual(r["dates"], ["20210412", "20210413"])
        other = self.home / "other"
        other.mkdir()
        self.record(item(1, "2020年年度报告（修订版）"), parent=other)
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.run_check(self.index, other)

    def test_short_name_ends_like_a_market_label(self):
        self.record(item(1, "空港股份2020年年度报告", secName="空港股份"),
                    item(2, "空港股份2020年年度报告（港股）", secName="空港股份"),
                    item(3, "空港股份2020年年度报告", secName="乙公司"))
        result = self.run_check()[2020]
        self.assertEqual(result["state"], "nonstandard")
        self.assertEqual([r["id"] for r in result["titles"]], ["1"])

    def test_revision_year_is_not_the_reporting_year(self):
        self.record(item(1, "2019年年度报告（2020年5月修订）"), item(2, "２０２０年年度报告"))
        rows = self.run_check()
        self.assertEqual([t["id"] for t in rows[2020]["titles"]], ["2"])
        self.assertEqual([t["id"] for t in rows[2019]["titles"]], ["1"])
        self.assertEqual(review.title_role("12020年年度报告", 2020), "other")
        self.assertEqual(review.title_role("2020年年度报告（2021年修订版）", 2021), "other")

    def test_issuer_and_attachment_both_checked(self):
        self.record(item(1, "2020年年度报告", orgId=None),
                    item(2, "2020年年度报告", adjunctUrl="finalpage/2021-04-12/3.PDF"))
        row = self.run_check()[2020]
        self.assertEqual(row["state"], "issuer_check")
        self.assertEqual(row["flags"], ["issuer_check", "attachment_check"])

    def test_multiple_unmarked_same_day_or_cancelled_remain_unresolved(self):
        for n, second, expected in [(1, "", "multiple"), (2, "（更正）", "multiple"),
                                     (3, "（已取消）", "cancelled")]:
            p = self.home / str(n)
            p.mkdir()
            self.record(item(1, "2020年年度报告"), item(2, "2020年年度报告"+second), parent=p)
            self.assertEqual(self.run_check(p)[2020]["state"], expected)

    def test_duplicate_snapshot_does_not_count_twice(self):
        other = self.home / "other"
        other.mkdir()
        for directory in (self.index, other):
            self.record(item(1, "2020年年度报告", 15), parent=directory)
        r = self.run_check(self.index, other)[2020]
        self.assertEqual(len(r["titles"]), 1)
        self.assertEqual(len(r["receipts"]), 2)
        self.assertEqual(r["date_check"], "different_dates")

    def test_two_date_fields_never_substitute_for_each_other(self):
        self.record(item(1, "2020年年度报告"))
        self.dates.write_text("code,year,ann,actual\n000123,2020,20210412,20230420\n"
                              "000123,2019,20200305,\n")
        rows = self.run_check()
        self.assertEqual(rows[2020]["date_check"], "different_dates")
        self.assertEqual(rows[2020]["ann_check"], "same_dates")
        self.assertEqual(rows[2020]["dates"], ["20230420"])
        self.assertEqual(rows[2020]["ann_dates"], ["20210412"])
        self.assertEqual(rows[2019]["date_check"], "no_dates")
        self.assertEqual(rows[2019]["ann_check"], "no_dated_title")
        self.dates.write_text("code,year,ann,actual\n000123,2019,,\n")
        with self.assertRaisesRegex(ValueError, "date"):
            self.run_check()

    def test_same_calendar_day_does_not_resolve_competing_reports(self):
        self.record(item(1, "甲企业股份有限公司2020年年度报告"),
                    item(2, "乙企业股份有限公司2020年年度报告"))
        self.dates.write_text("code,year,ann,actual\n000123,2020,20210412,20210412\n")
        row = self.run_check()[2020]
        self.assertEqual((row["date_check"], row["ann_check"]), ("same_dates", "same_dates"))
        self.assertEqual(row["state"], "multiple")
        self.assertEqual(len(row["titles"]), 2)

    def test_empty_out_of_window_and_other_code(self):
        self.record()
        self.assertEqual(self.run_check()[2020]["state"], "empty")
        other = self.home / "other"
        other.mkdir()
        self.record(item(2, "2020年年度报告", secCode="000456"), parent=other, start="2021-01-01")
        with patch.object(review, "pages_for", side_effect=AssertionError("outside scope")):
            rs = self.run_check(other)
        self.assertEqual(rs[2019]["state"], "outside_window")
        self.assertEqual(rs[2020]["state"], "other_code")
        self.assertFalse(rs[2020]["receipts"][0]["pages_verified"])
        self.assertEqual(rs[2020]["titles"], [])

    def test_no_guessing_from_issuer_or_id(self):
        self.record(item(1, "2020年年度报告", orgId=None))
        self.assertEqual(self.run_check()[2020]["state"], "issuer_check")
        other = self.home / "other"
        other.mkdir()
        self.record(item(1, "2020年年度报告", adjunctUrl="finalpage/2021-04-12/02.PDF"), parent=other)
        self.assertEqual(self.run_check(other)[2020]["state"], "attachment_check")

    def test_rejects_changed_input_or_dates_outside_scope(self):
        folder = self.record(item(1, "2020年年度报告"))
        page = folder / "page-0001.json"
        page.write_bytes(page.read_bytes()+b" ")
        with self.assertRaisesRegex(ValueError, "Receipt mismatch"):
            self.run_check()
        self.dates.write_text("code,year,actual\n000456,2020,20210412\n")
        with self.assertRaisesRegex(ValueError, "date"):
            self.run_check()
        self.scope.write_text("code,year\n000456,2020\n")
        with self.assertRaisesRegex(ValueError, "scope"):
            self.run_check()
