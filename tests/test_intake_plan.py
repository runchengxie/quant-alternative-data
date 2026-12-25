import unittest
from datetime import date

from src.quant_alternative_data.collection.intake_plan import plan, report_code


def gap(code, year="2024", status="not_queried"):
    return dict(code=code, year=year, status=status)


def stock(code, org, category="A股"):
    return dict(code=code, orgId=org, category=category)


class IntakeTests(unittest.TestCase):
    def test_merge_windows(self):
        result = plan([gap("000001"), gap("000001", "2025", "window_incomplete"),
                       gap("000002", "2024", "review_versions")],
                      [stock("000001","a"), stock("000002","b")], set())
        self.assertEqual([(j["code"],j["start"]) for j in result["jobs"]],
                         [("000001","2016-01-01"), ("000002","2026-01-01")])
        self.assertTrue(result["jobs"][0]["fy25"])

    def test_isolation(self):
        rows = [gap(f"{i:06}") for i in range(1,8)]
        stocks = [stock("000001","a"), stock("000002","a"), stock("000003","b","CDR"),
                  stock("000004","d"),stock("000004","e"),stock("000006","f"),stock("000007","f")]
        result = plan(rows, stocks, {"000001"})
        self.assertEqual(result["jobs"], [])
        self.assertEqual(list(result["blocked"].values()),
                         ["excluded", "excluded", "other_category", "ambiguous", "missing", "shared_org", "shared_org"])

    def test_bad_input(self):
        for rows in ([gap("1")], [gap("000001")]*2, [gap("000001", status="typo")]):
            with self.assertRaises(ValueError):
                plan(rows, [], set())

    def test_source_code_on_announcement_day(self):
        for old, code in [("835185","920185"),("835368","920368"),("832982","920982")]:
            self.assertEqual(report_code(code,date(2025,10,8)),old)
            self.assertEqual(report_code(code,date(2025,10,9)),code)
        self.assertEqual(report_code("920123",date(2025,1,1)),"920123")

    def test_review_register(self):
        import csv
        from collections import Counter
        from src.quant_alternative_data.paths import ARTIFACTS
        from src.quant_alternative_data.research.cn_rd.holdout import frozen_sample, load_protocol

        with (ARTIFACTS / "studies/cn-fy2024-review.csv").open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 38)
        self.assertEqual(len({r["code"] for r in rows}), 38)
        self.assertFalse({r["code"] for r in rows} & set(frozen_sample(load_protocol())))
        self.assertEqual(Counter(r["status"] for r in rows)["summary_pair"], 6)
        links = set()
        for row in rows:
            self.assertEqual(report_code(row["code"], date(2025, 4, 30)), row["source_code"])
            for key in ("report_url", "related_url", "revision_url"):
                url = row[key]
                if url:
                    self.assertRegex(url, r"^https://static\.cninfo\.com\.cn/finalpage/2025-\d\d-\d\d/\d+\.(PDF|pdf)$")
                    self.assertNotIn(url, links)
                    links.add(url)
            if row["status"] == "summary_pair":
                self.assertTrue(row["report_url"] and row["related_url"])
