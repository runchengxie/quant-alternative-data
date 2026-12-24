import unittest
from dataclasses import replace
from datetime import date

from cn1 import Project, Report, compare, inovance_reports, pair_projects


class PilotTests(unittest.TestCase):
    def test_manual_matches_with_reordered_rows(self):
        early, late = inovance_reports()
        result = compare([late, early])
        self.assertEqual(result["before"]["pages"], "34")
        self.assertEqual(result["after"]["pages"], "35-36")
        self.assertTrue(result["before"]["url"].endswith("/1223371383.PDF"))
        self.assertTrue(result["after"]["url"].endswith("/1225208488.PDF"))
        reordered = tuple(reversed(late.projects))
        transitions = {}
        for pair in pair_projects(early.projects, reordered):
            self.assertTrue(pair["matched"])
            left = early.projects[pair["before"]]
            right = reordered[pair["after_candidates"][0]]
            self.assertEqual(left.name, right.name)
            transitions[left.name] = (left.rd_stage, right.rd_stage)
            for row in (left, right):
                self.assertEqual((row.order, row.shipment, row.customer_acceptance,
                                  row.recognized_revenue), ("unknown",) * 4)
        self.assertEqual(transitions, {
            "直线执行器": ("development", "validation"),
            "高功率密度无框电机": ("planning", "validation"),
            "微型行星减速器": ("development", "development"),
        })
        self.assertIsNone(compare([early, late], date.max))


class SyntheticTests(unittest.TestCase):
    """All projects, references, dates and revisions below are fictional."""

    def setUp(self):
        self.row = Project("Demo", "goal", "planning")
        self.early = Report("DEMO", 2020, "example-A", "hash-A", "1", "2",
                            date(2021, 3, 1), date(2021, 3, 1), (self.row,))
        self.late = Report("DEMO", 2021, "example-B", "hash-B", "3", "4",
                           date(2022, 3, 1), date(2022, 3, 5),
                           (replace(self.row, rd_stage="validation"),))

    def test_review_flags(self):
        renamed = replace(self.row, name="Demo II")
        other = replace(renamed, goal_key="other")
        for after, flags in [
            ([renamed], ["possible_rename"]),
            ([self.row, self.row], ["ambiguous"]),
            ([self.row, renamed], ["ambiguous", "possible_split"]),
            ([replace(self.row, goal_key="other")], ["ambiguous"]),
            ([replace(self.row, goal_key=None)], ["ambiguous"]),
            ([], ["missing_after"]),
        ]:
            with self.subTest(after=after):
                pair, = pair_projects([self.row], after)
                self.assertFalse(pair["matched"])
                self.assertEqual(pair["flags"], flags)
                self.assertEqual(pair["after_candidates"], list(range(len(after))))
        missing = list(pair_projects([self.row], [other]))
        self.assertEqual([p["flags"] for p in missing], [["missing_after"], ["missing_before"]])
        for pair in pair_projects([self.row, renamed], [self.row]):
            self.assertEqual(pair["flags"], ["ambiguous"])
            self.assertFalse(pair["matched"])

    def test_delayed_observation_and_correction(self):
        correction = replace(self.late, revision=2, url="example-C", sha256="hash-C",
                             public_date=date(2022, 3, 8), first_seen=date(2022, 3, 10),
                             projects=(replace(self.row, goal_key="changed"),))
        reports = [correction, self.late, self.early]
        self.assertIsNone(compare(reports, date(2022, 3, 5)))
        for day in (6, 8, 10):
            old = compare(reports, date(2022, 3, day))
            self.assertEqual(old["after"]["url"], "example-B")
            self.assertTrue(old["pairs"][0]["matched"])
        new = compare(reports, date(2022, 3, 11))
        self.assertEqual(new["after"]["url"], "example-C")
        self.assertEqual(new["pairs"][0]["flags"], ["ambiguous"])

    def test_missing_dates_never_enter_replay(self):
        for field in ("first_seen", "public_date"):
            undated = replace(self.late, **{field: None})
            self.assertIsNone(compare([self.early, undated], date.max))
            result = compare([self.early, self.late, replace(undated, revision=2)], date.max)
            self.assertEqual(result["after"]["revision"], 1)
