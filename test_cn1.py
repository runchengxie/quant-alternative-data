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
        reordered = replace(late, projects=tuple(reversed(late.projects)))
        transitions = {}
        for pair in compare([early, reordered])["pairs"]:
            self.assertTrue(pair["matched"])
            left = early.projects[pair["before"]]
            right = reordered.projects[pair["after_candidates"][0]]
            self.assertEqual((pair["before_name"], pair["after_names"]),
                             (left.name, [right.name]))
            self.assertIn("项目", pair["normalization_reason"])
            transitions[left.reference, right.reference] = (left.rd_stage, right.rd_stage)
            for row in (left, right):
                self.assertEqual((row.order, row.shipment, row.customer_acceptance,
                                  row.recognized_revenue), ("unknown",) * 4)
        self.assertEqual(transitions, {
            ((34, 64, "直线执行器项目"), (35, 57, "直线执行器")): ("development", "validation"),
            ((34, 65, "高功率密度无框电机项目"), (35, 58, "高功率密度无框电机")):
                ("planning", "validation"),
            ((34, 66, "微型行星减速器项目"), (36, 59, "微型行星减速器")):
                ("development", "development"),
        })
        self.assertIsNone(compare([early, late], date.max))

    def test_aliases_cover_only_the_reviewed_pairs(self):
        early, late = inovance_reports()
        first, *rest = late.projects
        for changed, flags in [
            (replace(first, name="直线执行器II"), ["possible_rename"]),
            (replace(first, item=60), ["possible_rename"]),
            (replace(first, goal_key="other"), ["ambiguous"]),
            (replace(first, goal_key=None), ["ambiguous"]),
        ]:
            with self.subTest(changed=changed):
                pair = compare([early, replace(late, projects=(changed, *rest))])["pairs"][0]
                self.assertFalse(pair["matched"])
                self.assertEqual(pair["flags"], flags)
                self.assertIsNone(pair["normalization_reason"])
        duplicate = replace(late, projects=(*late.projects, replace(first, item=60)))
        pair = compare([early, duplicate])["pairs"][0]
        self.assertFalse(pair["matched"])
        self.assertEqual(pair["flags"], ["ambiguous"])
        for pair in compare([early, replace(late, sha256="corrected")])["pairs"]:
            self.assertEqual(pair["flags"], ["possible_rename"])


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

    def test_nonpositive_revisions_are_rejected(self):
        for revision in (0, -1):
            for changes in ({}, {"first_seen": None}, {"first_seen": date(2030, 1, 1)}):
                invalid = replace(self.late, revision=revision, **changes)
                for cutoff in (None, date(2022, 3, 6)):
                    with self.subTest(revision=revision, changes=changes, cutoff=cutoff):
                        with self.assertRaisesRegex(ValueError, "Invalid revision"):
                            compare([self.early, invalid], cutoff)

    def test_missing_dates_never_enter_replay(self):
        for field in ("first_seen", "public_date"):
            undated = replace(self.late, **{field: None})
            self.assertIsNone(compare([self.early, undated], date.max))
            result = compare([self.early, self.late, replace(undated, revision=2)], date.max)
            self.assertEqual(result["after"]["revision"], 1)
