"""Fictitious March filings only."""

import json
import unittest
from dataclasses import replace
from datetime import date, time
from fractions import Fraction
from hashlib import sha256
from math import comb
from pathlib import Path

from src.quant_alternative_data.evaluation import jp_reviews as study


def report(key, year, day, changed=None, month=6, **other):
    return {
        "issuer": key,
        "doc": f"{key}-{year}",
        "standard": True,
        "end": date(year, 3, 31),
        "filed": date(year, month, day),
        "changed": changed,
    } | other


class ReviewTests(unittest.TestCase):
    def test_march_windows_and_clock(self):
        rows = [
            report("A", 2020, 17, date(2021, 6, 30)),
            report("A", 2021, 24, date(2022, 6, 30)),
            report("B", 2020, 18, date(2021, 7, 1)),
            report("B", 2021, 24, date(2022, 7, 1)),
            report("C", 2020, 30),
            report("C", 2021, 30, date(2021, 6, 30)),
            report("D", 2020, 1, month=7),
            report("D", 2021, 8),
            report("E", 2021, 1, month=7),
            report("F", 2021, 15, standard=False),
            report("G", 2021, 14, end=date(2021, 3, 30)),
            report("H", 2020, 10),
            report("H", 2021, 17, date(2021, 7, 1)),
        ]
        attrition, members = study.cohorts(rows)
        self.assertEqual(attrition[2021], {"march": 6, "late": 1, "no_prior": 1, "already": 1, "eligible": 3})
        self.assertEqual(members[2021], {"A": (1, 1, 1, 1), "B": (0, 0, 1, 0), "H": (0, 1, 0, 1)})
        self.assertEqual(members[2020], {})
        with self.assertRaises(ValueError):
            study.cohorts(rows + [rows[0]])

    def test_fractional_boundary_and_fallback_to_pool(self):
        training = [(0, 0, 0, 0), (0, 1, 0, 1), (0, 1, 1, 1), (0, 1, 0, 0)]
        test = {str(i): (0, int(i < 4), 0, int(i == 1)) for i in range(30)}
        test["29"] = (1, 1, 0, 1)
        probs, weights = study.allocate(training, test, "both", 3)
        self.assertEqual(probs["29"], Fraction(1, 2))
        self.assertEqual(probs["0"], Fraction(3, 5))
        self.assertEqual(weights["29"], 0)
        self.assertEqual(weights["3"], Fraction(3, 4))
        self.assertEqual(sum(weights.values()), 3)
        flat = study.allocate(training, test, "constant", 3)[1]
        self.assertEqual(set(flat.values()), {Fraction(1, 10)})
        with self.assertRaises(ValueError):
            study.allocate([], test, "both", 3)
        with self.assertRaises(ValueError):
            study.allocate(training, test, "both", 31)

    def test_equal_probabilities_merge_across_cells_before_splitting(self):
        training = [(0, 0, 0, 0), (0, 0, 0, 1)] + [(1, 1, 1, 0), (1, 1, 1, 1)] * 2
        test = {str(i): (int(i < 5), int(i < 5), 0, int(i < 10)) for i in range(51)}
        probs, w = study.allocate(training, test, "both", 5)
        self.assertEqual(set(probs.values()), {Fraction(1, 2)})
        self.assertEqual(set(w.values()), {Fraction(5, 51)})
        metrics = study.measure(test, probs, w, w)
        self.assertAlmostEqual(metrics["precision"], 1000 / 51)
        self.assertAlmostEqual(metrics["recall"], 500 / 51)
        self.assertEqual(metrics["loss"], 0.25)
        self.assertEqual(metrics["replaced"], 0)

    def test_cutoff_does_not_use_future_outcomes(self):
        members = {
            year: {str(i): (i % 2, int(i > 6), int(i > 2), int(i < year - 2016)) for i in range(20)}
            for year in range(2018, 2026)
        }
        initial = study.forecast(members, 2022, 0)
        lagged = study.forecast(members, 2022, 1)
        self.assertEqual(initial["trained"], 80)
        self.assertEqual(lagged["trained"], 60)
        for y in (2022, 2023, 2024, 2025):
            members[y] = {k: (a, b, c, 0) for k, (a, b, c, d) in members[y].items()}
        new = study.forecast(members, 2022, 0)
        self.assertEqual(new["signatures"], initial["signatures"])
        self.assertIsNone(new["models"]["both"]["recall"])
        self.assertEqual(new["models"]["both"]["precision"], 0)
        members[2021] = {k: (a, b, c, 1) for k, (a, b, c, d) in members[2021].items()}
        self.assertEqual(study.forecast(members, 2022, 1)["signatures"], lagged["signatures"])
        self.assertNotEqual(study.forecast(members, 2022, 0)["signatures"], initial["signatures"])
        with self.assertRaises(ValueError):
            study.forecast(members, 2020, 0)

    def test_conflicting_original_dates_are_never_used_as_a_correction(self):
        ledger = study.jp_ledger
        original = ledger.Event(
            "S0000001",
            "E00001",
            None,
            date(2021, 6, 28),
            date(2020, 4, 1),
            date(2021, 3, 31),
            None,
            time(10, 0),
        )
        ledger_book = ledger.Ledger({})
        ledger_book.originals[original.doc] = [original, replace(original, start=date(2020, 4, 2))]
        amendment = replace(original, doc="S0000002", parent=original.doc, filed=date(2021, 10, 18))
        ledger_book.amendments[amendment.doc] = [amendment]
        cause = study.cause(ledger_book)
        self.assertEqual(cause["links"], 1)
        self.assertEqual(cause["distinct_dates"], 1)
        self.assertEqual(cause["other"], 0)
        self.assertEqual(cause["null_start"], 0)
        study.check_ambiguity(ledger_book, cause)
        ledger_book.selected[original.doc] = original
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            study.check_ambiguity(ledger_book, study.cause(ledger_book))
        self.assertEqual(ledger.match(ledger_book.originals, ledger_book.amendments)[1], {})

    def test_anonymous_study_matches_original_counts_and_exact_hypergeometric_totals(self):
        root = Path(__file__).resolve().parents[1]
        wire = (root / "docs/jp-reviews-data.mjs").read_bytes()
        proof = json.loads((root / "artifacts/studies/japan-reviews.json").read_bytes())
        self.assertEqual(sha256(wire).hexdigest(), proof["chart"])
        data = json.loads(wire.decode().strip().removeprefix("export const reviews = ").removesuffix(";"))
        self.assertEqual(study.render(data).encode(), wire)
        self.assertEqual([r["year"] for r in data], list(study.TRAIN))
        for r in data:
            self.assertNotIn("members", r)
            self.assertEqual(r["march"], sum(r[k] for k in ("late", "no_prior", "already", "eligible")))
            for gap, entry in enumerate(r["forecasts"]):
                self.assertNotIn("signatures", entry)
                slots = r["eligible"] // 10
                past = [h for h in data if h["year"] < r["year"] - gap]
                self.assertEqual(sum(h["eligible"] for h in past), entry["trained"])
                hits = sum(h["counts"]["history"][1] for h in past)
                marked = sum(h["counts"]["history"][0] for h in past)
                other = sum(h["events"] for h in past) - hits
                self.assertGreater(
                    Fraction(hits + 1, marked + 2), Fraction(other + 1, entry["trained"] - marked + 2)
                )
                n, k = r["counts"]["history"]
                take, base = slots, 0
                if slots > n:
                    take, base = slots - n, k
                    n, k = r["eligible"] - n, r["events"] - k
                weights = {
                    i + base: comb(k, i) * comb(n - k, take - i)
                    for i in range(max(0, take - (n - k)), min(k, take) + 1)
                }
                self.assertEqual(sum(weights.values()), comb(n, take))
                mean = Fraction(sum(i * w for i, w in weights.items()), sum(weights.values()))
                self.assertAlmostEqual(
                    float(100 * mean / slots), entry["models"]["history"]["precision"], places=8
                )
                if r["year"] == 2023:
                    self.assertEqual((min(weights), max(weights)), (0, 38))

    def test_verify_rejects_changed_membership_and_nonfinite_values(self):
        for changed in (True, 2, 1.01, "1", float("nan")):
            with self.assertRaises(ValueError):
                study.verify({"a": [1.0]}, {"a": [changed]})
        with self.assertRaises(ValueError):
            study.verify({"selection": "abc"}, {"selection": "abd"})
        with self.assertRaises(ValueError):
            study.verify({"counts": 2}, {"extra": 2})
        with self.assertRaises(ValueError):
            study.verify({"counts": 2}, {"counts": 2.0})
