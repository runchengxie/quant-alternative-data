import unittest
from dataclasses import replace
from datetime import date

from src.quant_alternative_data.research.cn_rd.cn1 import Project, Report, inovance_reports
from src.quant_alternative_data.research.cn_rd.commercial import CLAIMS, Evidence, ProjectRow, commercial_snapshot, inovance_evidence


def statuses(result, index=0):
    return {c: v["status"] for c, v in result["projects"][index]["claims"].items()}


class PilotTests(unittest.TestCase):
    def test_validation_and_product_line_wording_leave_claims_unknown(self):
        result = commercial_snapshot(inovance_reports(), inovance_evidence())
        self.assertEqual(len(result["projects"]), 3)
        for index in range(3):
            self.assertEqual(statuses(result, index), dict.fromkeys(CLAIMS, "unknown"))
        held, = result["held"]
        self.assertEqual(held["reason"], "not_project_specific")
        self.assertEqual(held["evidence"]["location"], "page 27")
        self.assertIsNone(held["evidence"]["reviewer"])

    def test_no_documented_observation_means_no_replay(self):
        result = commercial_snapshot(inovance_reports(), inovance_evidence(), date.max)
        self.assertEqual((result["projects"], result["held"]), ([], []))


class SyntheticTests(unittest.TestCase):
    """All projects, references, reviewers, dates and revisions below are fictional."""

    def setUp(self):
        self.early = Report("DEMO", 2020, "example-A", "hash-A", "1", "2",
                            date(2021, 3, 1), date(2021, 3, 1),
                            (Project("Demo", "goal", "development", page=1, item=2),))
        self.late = Report("DEMO", 2021, "example-B", "hash-B", "3", "4",
                           date(2022, 3, 1), date(2022, 3, 5),
                           (Project("Demo", "goal", "validation", page=3, item=4),))
        self.reports = [self.early, self.late]
        self.order = Evidence(
            "DEMO", "E1", 1, "order", "supports", "project", "Demo",
            ProjectRow("hash-A", 1, 2, "Demo"), "example-C", "hash-C", "page 5",
            date(2021, 6, 1), date(2021, 6, 4), reviewer="Reviewer X")

    def order_status(self, evidence, cutoff=None, reports=None):
        return statuses(commercial_snapshot(reports or self.reports, evidence, cutoff))["order"]

    def test_each_claim_stands_alone(self):
        for claim in CLAIMS:
            result = commercial_snapshot(self.reports, [replace(self.order, claim=claim)])
            expected = dict.fromkeys(CLAIMS, "unknown") | {claim: "supported"}
            self.assertEqual(statuses(result), expected)
            kept, = result["projects"][0]["claims"][claim]["evidence"]
            self.assertEqual((kept["source"], kept["source_version"], kept["location"],
                              kept["public_date"], kept["first_seen"], kept["reviewer"]),
                             ("example-C", "hash-C", "page 5", date(2021, 6, 1),
                              date(2021, 6, 4), "Reviewer X"))

    def test_indirect_or_unreviewed_evidence_is_held(self):
        for changes, reason in [
            ({"scope": "segment", "claim": "recognized_revenue"}, "not_project_specific"),
            ({"scope": "company"}, "not_project_specific"),
            ({"scope": "product_line"}, "not_project_specific"),
            ({"project": None}, "not_project_specific"),
            ({"reviewer": None}, "unreviewed"),
            ({"reviewer": " "}, "unreviewed"),
            ({"issuer": "OTHER"}, "no_visible_project_row"),
            ({"project": ProjectRow("hash-A", 1, 9, "Demo")}, "no_visible_project_row"),
        ]:
            with self.subTest(changes=changes):
                result = commercial_snapshot(self.reports, [replace(self.order, **changes)])
                self.assertEqual(statuses(result), dict.fromkeys(CLAIMS, "unknown"))
                self.assertEqual([h["reason"] for h in result["held"]], [reason])

    def test_counterevidence_and_conflicts(self):
        refuting = replace(self.order, event="E2", finding="refutes")
        for evidence, expected in [
            ([replace(self.order, counterevidence="example-D page 1")], "disputed"),
            ([self.order, refuting], "disputed"),
            ([refuting], "refuted"),
            ([replace(self.order, finding="unclear")], "unknown"),
            ([], "unknown"),
        ]:
            with self.subTest(expected=expected):
                self.assertEqual(self.order_status(evidence), expected)

    def test_strict_cutoff_and_correction(self):
        correction = replace(self.order, revision=2, finding="refutes", source="example-D",
                             source_version="hash-D", public_date=date(2021, 7, 1),
                             first_seen=date(2021, 7, 5))
        evidence = [correction, self.order]
        for day, expected in [
            (date(2021, 6, 1), "unknown"), (date(2021, 6, 4), "unknown"),
            (date(2021, 6, 5), "supported"), (date(2021, 7, 5), "supported"),
            (date(2021, 7, 6), "refuted"),
        ]:
            with self.subTest(day=day):
                self.assertEqual(self.order_status(evidence, day), expected)
        with self.assertRaisesRegex(ValueError, "original"):
            commercial_snapshot(self.reports, [correction], date.max)

    def test_unavailable_records_are_not_disclosed_in_replay(self):
        for changes in ({"first_seen": None}, {"public_date": None}):
            undated = replace(self.order, **changes)
            result = commercial_snapshot(self.reports, [undated], date.max)
            self.assertEqual((statuses(result)["order"], result["held"]), ("unknown", []))
            self.assertEqual(self.order_status([undated]), "supported")
            later = replace(undated, revision=2, finding="refutes")
            self.assertEqual(self.order_status([self.order, later], date.max), "supported")
        future = replace(self.order, scope="segment", first_seen=date(2021, 8, 1))
        self.assertEqual(commercial_snapshot(self.reports, [future], date(2021, 8, 1))["held"], [])

    def test_evidence_crosses_years_only_for_accepted_pairs(self):
        single = commercial_snapshot(self.reports, [self.order], date(2022, 3, 5))
        self.assertEqual([len(p["rows"]) for p in single["projects"]], [1])
        paired = commercial_snapshot(self.reports, [self.order], date(2022, 3, 6))
        self.assertEqual([len(p["rows"]) for p in paired["projects"]], [2])
        self.assertEqual(statuses(paired)["order"], "supported")

        row = self.late.projects[0]
        for projects in ((replace(row, goal_key="other"),),
                         (row, replace(row, name="Demo II", item=5)),
                         (replace(row, name="Demo II"),)):
            with self.subTest(projects=projects):
                reports = [self.early, replace(self.late, projects=projects)]
                result = commercial_snapshot(reports, [self.order])
                self.assertEqual(statuses(result, 0)["order"], "supported")
                self.assertEqual(len(result["projects"]), 1 + len(projects))
                for index in range(1, len(result["projects"])):
                    self.assertEqual(statuses(result, index)["order"], "unknown")
                    self.assertTrue(result["projects"][index]["pairing_flags"])

    def test_corrected_report_needs_a_new_link(self):
        corrected = replace(self.early, revision=2, sha256="hash-A2",
                            public_date=date(2021, 9, 1), first_seen=date(2021, 9, 1))
        reports = [self.early, corrected]
        self.assertEqual(self.order_status([self.order], date(2021, 9, 1), reports), "supported")
        result = commercial_snapshot(reports, [self.order], date(2021, 9, 2))
        self.assertEqual(statuses(result)["order"], "unknown")
        self.assertEqual(result["held"][0]["reason"], "no_visible_project_row")

    def test_duplicate_rows_are_ambiguous(self):
        report = replace(self.early, projects=self.early.projects * 2)
        result = commercial_snapshot([report], [self.order])
        self.assertEqual(result["held"][0]["reason"], "ambiguous_project_row")

    def test_malformed_records_are_rejected(self):
        for changes in ({"claim": "sales"}, {"finding": "maybe"}, {"scope": "group"},
                        {"location": ""}, {"source_version": " "}, {"revision": 0}):
            for cutoff in (None, date(2021, 1, 1)):
                with self.subTest(changes=changes, cutoff=cutoff):
                    with self.assertRaises(ValueError):
                        commercial_snapshot(self.reports, [replace(self.order, **changes)], cutoff)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            commercial_snapshot(self.reports, [self.order, self.order])


if __name__ == "__main__":
    unittest.main()
