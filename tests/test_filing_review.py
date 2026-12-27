"""Synthetic saved pages, independent of the live archive."""
import unittest

from src.quant_alternative_data.processing import cn_versions as cv


def page(title="合成科技2023年年度报告", **overrides):
    return {"announcements": [dict(announcementId="1", secCode="600001",
        secName="合成科技", orgId="org1", announcementTitle=title,
        announcementTime=1713000000000, adjunctUrl="a.pdf") | overrides]}


class FilingReviewTests(unittest.TestCase):
    def test_verify_prefix_on_same_record_only(self):
        for title in ("合成科技2023年年度报告", "600001_合成科技_2023年_年度报告",
                      "合成科技_2023年_年度报告", "600001_2023年_年度报告",
                      "合成科技 2023 年年度报告", "合成科技-2023年度报告", "合成科技2023年年报"):
            group, = cv.classify_pages([page(title)])
            self.assertEqual(group["original_candidate"], "1")
            self.assertEqual(group["versions"][0]["title"], title)
        self.assertEqual(cv.read_title("合成科技2023年年度报告"), (2023, "unclear"))

    def test_no_guess_for_ambiguous_metadata(self):
        for record in (page(secName="别名"), page(secName=None), page(secCode="600001,600002"),
                       page("合成科技2023年年度报告（印刷版）"), page("合成科技2023年年度报告（修订版）"),
                       page("600099_2023年_年度报告"), page("更正合成科技2023年年度报告",secName="更正合成科技")):
            self.assertFalse(any(g["original_candidate"] for g in cv.classify_pages([record])))
        for pages in ([page(), page(secName="别名")], [page(secName="别名"), page()]):
            self.assertIsNone(cv.classify_pages(pages)[0]["original_candidate"])

    def test_unrelated_prefixes_do_not_supply_an_original(self):
        for title in ("审议结果：2023年年度报告", "子公司：2023年年度报告",
                      "合成科技2023年年度报告（英文版）"):
            self.assertFalse(any(g["original_candidate"] for g in cv.classify_pages([page(title)])))
        self.assertEqual(cv.classify_pages([page("合成科技：2023年年度报告")])[0]["original_candidate"], "1")

    def test_port_company_not_h_share_edition(self):
        self.assertEqual(cv.read_title("合成港股份有限公司2023年年度报告"), (2023, "clean"))
        self.assertIsNone(cv.read_title("港股2023年年度报告"))
        self.assertIsNone(cv.read_title("合成科技2023年年度报告（港股版）"))

    def test_other_versions_still_block_selection(self):
        for suffix in ("", "（已取消）", "（更正后）", "（印刷版）"):
            group, = cv.classify_pages([page(), page("合成科技2023年年度报告"+suffix, announcementId="2")])
            self.assertIsNone(group["original_candidate"])
            self.assertEqual(len(group["versions"]), 2)

    def test_dated_filename_never_breaks_a_tie(self):
        original = page("2023年年度报告")
        for variant in ("合成科技股份有限公司2023年年度报告_20240428_195531",
                        "2023年年度报告_合并报告", "合成科技2023年年度报告终稿"):
            extra = page(variant, announcementId="2")
            group, = cv.classify_pages([original, extra])
            self.assertIsNone(group["original_candidate"])
            self.assertEqual(group["candidate_reason"], "unclear_title")
            self.assertEqual(group["versions"][1]["title"], variant)
            lone, = cv.classify_pages([extra])
            self.assertIsNone(lone["original_candidate"])

    def test_suffix_on_summary_or_other_year_does_not_create_a_competitor(self):
        for variant in ("2023年年度报告摘要_20240428_195531",
                        "2023年年度报告（英文版）_20240428_195531", "2023年半年度报告",
                        "2022年年度报告（2023年5月修订）"):
            groups = cv.classify_pages([page("2023年年度报告"), page(variant, announcementId="2")])
            found, = [g for g in groups if g["fiscal_year"] == 2023]
            self.assertEqual(found["original_candidate"], "1")

    def test_later_correction_preserves_both_source_versions(self):
        second = page("合成科技2023年年度报告（修订版）", announcementId="2",
                      announcementTime=1714000000000)
        group, = cv.classify_pages([second, page()])
        self.assertEqual(group["original_candidate"], "1")
        self.assertEqual([v["kind"] for v in group["versions"]], ["clean", "marked"])

    def test_unrecognized_separator_in_later_correction_blocks_automatic_choice(self):
        second = page("2023年年度报告_（更正后）", announcementId="2",
                      announcementTime=1714000000000)
        group, = cv.classify_pages([second, page()])
        self.assertIsNone(group["original_candidate"])
        self.assertEqual(group["candidate_reason"], "unclear_title")
        self.assertEqual([v["kind"] for v in group["versions"]], ["clean", "unclear"])
        self.assertTrue(group["versions"][1]["revision_hint"])

    def test_match_fiscal_year_without_merging_codes(self):
        old = page("合成科技2022年年度报告", secCode="600002", announcementId="2")
        self.assertEqual(cv.review_codes([old, page()], "600001", "org1", 2023), ("exact", ["600001"]))
        self.assertEqual(cv.review_codes([old, page()], "600001", "org1", 2022), ("other_code", ["600002"]))
        self.assertEqual(cv.review_codes([page()], "600001", "org2", 2023)[0], "check_org")
        self.assertEqual(cv.review_codes([page()], "600001", "", 2023)[0], "check_org")
        self.assertEqual(cv.review_codes([page()], "600001", "org1", 2021)[0], "no_match")
        extra = page(secCode="600002", announcementId="2")
        self.assertEqual(cv.review_codes([extra,page()], "600001", "org1", 2023)[0], "multiple_codes")
