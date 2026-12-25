"""Every company, announcement and timestamp used here is SYNTHETIC."""
from datetime import datetime
import json
import unittest

from src.quant_alternative_data.processing.cn_versions import CHINA, classify, read_title
from src.quant_alternative_data.processing.cninfo_index import parse

NAME = "2023年年度报告"


def rows(*items, code="000001"):
    """Parse (ID, title, April 2024 day) items through the real index adapter."""
    return parse(dict(announcements=[dict(
        announcementId=str(number), secCode=code, announcementTitle=title,
        announcementTime=int(datetime(2024, 4, day, tzinfo=CHINA).timestamp() * 1000),
        adjunctUrl=f"finalpage/{number}.PDF") for number, title, day in items]))


def only(*items):
    group, = classify(rows(*items))
    return group


class VersionTests(unittest.TestCase):
    def assertCandidate(self, expected, *items):
        group = only(*items)
        self.assertEqual((group["original_candidate"], group["candidate_reason"]), expected)
        self.assertEqual(len(group["versions"]), len(items))

    def test_output_contract(self):
        groups = classify(rows((10, NAME + "（修订版）", 9), (9, "<em>2023年</em>年度报告", 1)))
        stamps = [row["announcement_time_ms"] for row in rows((9, NAME, 1), (10, NAME, 9))]
        self.assertEqual(groups, [dict(
            security_code="000001", fiscal_year=2023, original_candidate="9", candidate_reason="",
            versions=[
                dict(announcement_id="9", title=NAME, announcement_time_ms=stamps[0],
                     adjunct_path="finalpage/9.PDF", revision_hint="", kind="clean",
                     cancelled=False),
                dict(announcement_id="10", title=NAME + "（修订版）", adjunct_path="finalpage/10.PDF",
                     announcement_time_ms=stamps[1], revision_hint="修订", kind="marked",
                     cancelled=False)])])
        self.assertEqual(json.loads(json.dumps(groups)), groups)

    def test_clean_titles(self):
        for title in (NAME, "2023年度报告", "2023年报", "２０２３年年度报告", "2023 年 年度报告全文",
                      "2023年年度报告（全文）",
                      "二〇二三年年度报告", "二○二三年度报告", "《2023年年度报告》",
                      "合成科技股份有限公司2023年年度报告", "合成（中国）股份有限公司2023年年度报告",
                      "*ST合成：2023年年度报告", "三六零有限公司2023年年度报告"):
            with self.subTest(title=title):
                self.assertEqual(read_title(title), (2023, "clean"))

    def test_marked_titles(self):
        for mark in ("（已取消）", "(取消)", "【已取消】", "（更新后）", "（更新前）", "（更正后）", "（修订稿）",
                     "（修订版）（已取消）", "修订版", "全文（更新后）", "（修订）全文", "修订版全文"):
            with self.subTest(mark=mark):
                self.assertEqual(read_title(NAME + mark), (2023, "marked"))

    def test_unclear_titles(self):
        for title in (NAME + "（印刷版）", NAME + "正文", NAME + "（更新（二））", "合成科技" + NAME,
                      "合成子公司" + NAME, "2022年度、" + NAME, "（更新后）" + NAME, "修订版：" + NAME):
            with self.subTest(title=title):
                self.assertEqual(read_title(title), (2023, "unclear"))

    def test_other_documents_are_left_out(self):
        titles = (NAME + "摘要", NAME + "（摘要）", NAME + "摘要（更新后）", "2023年半年度报告",
                  "2023年第一季度报告", NAME + "（英文版）", NAME + "(English)", "H股公告-2023年度报告",
                  "关于2023年年度报告的更正公告", "关于取消" + NAME, NAME + "更正公告",
                  NAME + "补充说明", "2023年年度审计报告", "年度报告", "12023年年度报告",
                  "1023年年度报告", "2023年度报告工作制度")
        for title in titles:
            with self.subTest(title=title):
                self.assertIsNone(read_title(title))
        self.assertEqual(classify(rows(*((n, t, 1) for n, t in enumerate(titles, 1)))), [])

    def test_summary_does_not_affect_the_candidate(self):
        group = only((1, NAME + "摘要", 1), (2, NAME, 1))
        self.assertEqual((group["original_candidate"], len(group["versions"])), ("2", 1))

    def test_candidate_needs_one_clean_title(self):
        self.assertCandidate(("1", ""), (1, NAME, 1))
        self.assertCandidate((None, "several_clean_titles"), (1, NAME, 1), (2, NAME, 9))
        self.assertCandidate((None, "no_clean_title"),
                             (1, NAME + "（更新前）", 1), (2, NAME + "（更新后）", 9))
        self.assertCandidate((None, "unclear_title"), (1, NAME, 1), (2, NAME + "（印刷版）", 9))

    def test_clean_title_after_or_beside_a_marked_one_is_not_chosen(self):
        for day in (1, 2):
            self.assertCandidate((None, "not_first"), (1, NAME + "（已取消）", 1), (2, NAME, day))
            self.assertCandidate((None, "not_first"), (1, NAME, day), (2, NAME + "（更新后）", 1))

    def test_cancellation_and_hints_are_kept(self):
        versions = only((3, NAME + "（取消）", 1), (2, NAME + "（更新后）（已取消）", 1))["versions"]
        self.assertEqual([(v["announcement_id"], v["cancelled"], v["revision_hint"])
                          for v in versions], [("2", True, "更新,已取消"), ("3", True, "")])

    def test_supplied_hint_prevents_a_clean_title(self):
        row, = rows((1, NAME, 1))
        group, = classify([row | {"revision_hint": "更正"}])
        self.assertEqual(group["candidate_reason"], "no_clean_title")

    def test_report_announced_before_year_end_is_unclear(self):
        self.assertCandidate((None, "unclear_title"), (1, "2024年年度报告", 1))
        row, = rows((1, NAME, 1))
        for stamp, reason in ((1_704_038_399_999, "unclear_title"), (1_704_038_400_000, "")):
            group, = classify([row | {"announcement_time_ms": stamp}])
            self.assertEqual(group["candidate_reason"], reason)

    def test_groups_split_by_security_and_year_in_any_input_order(self):
        data = rows((1, NAME, 2), (2, "2022年年度报告", 1), code="200001,000001")
        groups = classify(data)
        self.assertEqual([(g["security_code"], g["fiscal_year"], g["original_candidate"])
                          for g in groups], [("000001", 2022, "2"), ("000001", 2023, "1"),
                                             ("200001", 2022, "2"), ("200001", 2023, "1")])
        self.assertEqual(classify(reversed(data)), groups)
        self.assertEqual(classify([]), [])

    def test_identical_repeats_merge_and_conflicts_are_rejected(self):
        row, = rows((1, NAME, 1))
        summary, = rows((2, NAME + "摘要", 1))
        self.assertEqual(classify(iter([row, dict(row)])), classify([row]))
        for first, changes in ((row, dict(title=NAME + "（已取消）")), (row, dict(revision_hint="x")),
                               (row, dict(announcement_time_ms=row["announcement_time_ms"] + 1)),
                               (row, dict(security_code="000002", adjunct_path="b.pdf")),
                               (row, dict(title=NAME + "摘要")), (summary, dict(title=NAME))):
            with self.subTest(changes=changes), self.assertRaisesRegex(ValueError, "Conflicting"):
                classify([first, first | changes])

    def test_malformed_rows_are_rejected(self):
        row, = rows((1, NAME, 1))
        short = {key: value for key, value in row.items() if key != "revision_hint"}
        for bad in (None, [], short, row | {"extra": 1}, row | {"title": None},
                    row | {"announcement_time_ms": "1"}, row | {"announcement_time_ms": True},
                    row | {"announcement_id": "01"}, row | {"security_code": ""}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                classify([bad])


if __name__ == "__main__":
    unittest.main()
