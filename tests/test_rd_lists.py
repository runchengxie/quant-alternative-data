"""Synthetic document gates, independent of the observed filing cases."""

import math
import unittest
from fractions import Fraction as F

from src.quant_alternative_data.evaluation import rd_lists as model
from src.quant_alternative_data.evaluation import rd_selection as study


def doc(code="600011", day="2024-05-31", **values):
    return {
        "code": code,
        "year": 2023,
        "exchange": study.rd_inventory.exchange(code),
        "url": f"https://static.cninfo.com.cn/finalpage/{day}/12123456.PDF",
        "group": "expansion",
        "status": "ok",
        "heading_page": 12,
        "nearby_page": 0,
        "outlook_page": 0,
        **values,
    }


class Scope(unittest.TestCase):
    def test_module_is_identical_after_reading_sorted_private_json(self):
        first = [{"screen_sh": 1.0, "matched_sh": 1.0}, {"a": 0.123456789123, "b": 1}]
        sorted_fields = [dict(sorted(row.items())) for row in first]
        self.assertEqual(study.render(first), study.render(sorted_fields))
        with self.assertRaises(ValueError):
            study.render([{"pool": "private"}])

    def test_deadline_failure_and_supplement_are_distinct(self):
        for row, kind in [
            (doc(), "original"),
            (doc(day="2024-06-01"), "late"),
            (doc(status="blank"), "unreadable"),
            (doc(group="other_pilot_year"), "pilot"),
            (doc(heading_page=0), "miss"),
            (doc(heading_page=0, outlook_page=1), "added"),
            (doc(heading_page=0, nearby_page=1), "original"),
        ]:
            lookup, pilot = study.report_map([row], set())
            self.assertEqual(study.classify("600011.SH", 2023, lookup, pilot), kind)
            self.assertEqual(
                study.classify("600011.SH", 2022, lookup, pilot), "pilot" if kind == "pilot" else "unmatched"
            )

    def test_excludes_invalid_inputs_before_ranking(self):
        for rows in (
            [doc(), doc()],
            [doc(exchange="SZ")],
            [doc(day="2023-05-31")],
            [doc(group="versions")],
            [doc(code="000122")],
            [doc(url="https://example.org/test")],
        ):
            with self.assertRaises(ValueError):
                study.report_map(rows, {"000122"})
        for symbol in ("600012.SZ", "000112", "A.SZ", "830001.SH", "300001.SH "):
            with self.assertRaises(ValueError):
                study.exchange(symbol)

    def test_gaps_and_wrong_audit_fields_fail(self):
        for v in (
            {"a": [1]},
            {"a": [1.0, 0.4], "more": 1},
            {"a": [True, 0.4]},
            {"a": [1, 0.41]},
            {"a": [1, float("nan")]},
        ):
            with self.assertRaises(ValueError):
                study.verify({"a": [1, 0.4]}, v)
        study.verify({"a": [1, 0.4]}, {"a": [1, 0.4 + 1e-12]})


class SameSlots(unittest.TestCase):
    def test_tied_scores_and_half_a_slot(self):
        grades = {"a": 8, "b": 7, "c": 7, "d": 2}
        self.assertEqual(model.allocate(list(grades), grades, F(3, 2)), {"a": 1, "b": F(1, 4), "c": F(1, 4)})
        self.assertEqual(model.allocate([], {}, 0), {})
        for k, n in (([], 1), (["a", "a"], 2), (["a"], -1)):
            with self.assertRaises(ValueError):
                model.allocate(k, grades, n)

    def test_each_venue_quota_is_local_and_the_common_sectors_are_frozen(self):
        members = list("abcdefghij")
        groups = {"one": members, "two": ["j1", "j2", "j3", "j4", "j5"], "three": ["j6"]}
        categories = {k: "miss" for g in groups.values() for k in g}
        categories.update(c="original", d="original", e="original", a="added", j1="added")
        active, lost = model.support(categories, groups)
        self.assertEqual(active, [(members, 2)])
        self.assertEqual((lost["small_firms"], lost["short_slots"], lost["used_slots"]), (1, 1, 2))
        venues = {k: ("SH" if k in "abcdf" else "SZ") for k in categories}
        scores = {k: float(12 - i) for i, k in enumerate(categories)}
        scores["e"] = scores["d"] + 1e-12
        scores["f"] = scores["d"]
        p = model.lists(scores, categories, venues, active, "original")
        self.assertEqual(p["screen"]["e"], F(1, 2))
        self.assertEqual(p["matched"]["e"], F(1, 2))
        self.assertEqual(p["matched"]["b"], F(1, 2))
        self.assertEqual(p["free"]["b"], 1)
        self.assertEqual(p["screen"]["c"], 1)
        self.assertTrue(all(weights["j1"] == 0 for weights in p.values()))
        both = model.lists(scores, categories, venues, active, "both")
        self.assertEqual(both["screen"]["a"], 1)
        self.assertEqual(both["free"], p["free"])
        self.assertEqual(both["screen"]["j1"], 0)
        y = {k: i / len(categories) for i, k in enumerate(categories, 1)}
        r = model.check_lists(p, venues, y)
        self.assertEqual(r["matched_sh"], r["screen_sh"])
        for key in ("pick_low", "rerank_high", "rerank_low"):
            self.assertAlmostEqual(r["screen_free"][key], r["screen_matched"][key] + r["matched_free"][key])

    def test_an_unheld_missing_name_still_changes_rank_bounds(self):
        picks = {
            "free": {"a": 1, "b": 0, "u": 0},
            "screen": {"a": 0, "b": 1, "u": 0},
            "matched": {"a": 0, "b": 1, "u": 0},
        }
        data = model.check_lists(picks, {"a": "SH", "b": "SZ", "u": "SZ"}, {"a": 0.5, "b": 1.0})
        direct = data["screen_free"]
        self.assertEqual(direct["pick_low"], 50.0)
        self.assertAlmostEqual(direct["rerank_low"], 100 / 3)
        self.assertAlmostEqual(direct["rerank_high"], 200 / 3)
        self.assertEqual(direct["changed"], 100)
        self.assertEqual(data["screen_matched"]["changed"], 0)

    def test_ranking_does_not_require_current_outcomes_or_intervening_year(self):
        rows = [
            {"symbol": str(i) + ".SZ", "industry": "s", "intensity": i / 100, "history": 1 / (i + 1)}
            for i in range(31)
        ]
        cohort = [({"history": 1 / (i + 1), "intensity": i / 100}, 0.2 * (i % 2)) for i in range(31)]
        history = {2020: cohort}
        base = model.fit(2022, history, rows)
        history.update({2021: [], 2022: [None]})
        for row in rows:
            row["sales_next"] = math.inf
        self.assertEqual(model.fit(2022, history, rows), base)
        with self.assertRaises(ValueError):
            model.fit(2023, history, rows)
        with self.assertRaises(ValueError):
            model.fit(2025, history, rows)

    def test_missing_accuracy_bounds_keep_both_list_scores(self):
        old = {i: 0.4 for i in range(31)}
        new = {i: 0.3 for i in range(31)}
        labels = {i: 0.1 for i in range(30)}
        r = model.accuracy(list(old), old, new, labels)
        self.assertEqual((r["formed"], r["observed"]), (31, 30))
        self.assertAlmostEqual(r["gain"], 10)
        self.assertAlmostEqual(r["error_low"], 290 / 31)
        self.assertAlmostEqual(r["error_high"], 10)
        self.assertEqual(model.accuracy([], old, new, labels), {"formed": 0, "observed": 0})
