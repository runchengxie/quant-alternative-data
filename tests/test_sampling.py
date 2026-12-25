"""Every issuer, code and sector used here is SYNTHETIC."""
from itertools import combinations
import json
import random
import unittest

from src.quant_alternative_data.universe.sampling import FIELDS, MARKETS, draw_plan

CODES = {"CN": "{:06d}", "HK": "{:05d}", "JP": "{:04d}", "KR": "{:06d}", "TW": "{:04d}"}


def code(market, n):
    return "SYN" + chr(65 + n // 26) + chr(65 + n % 26) if market == "US" else (
        CODES[market].format(n))


def row(market, n, issuer, sector="S1", role="candidate"):
    return dict(zip(FIELDS, (market, code(market, n), issuer, sector, role)))


def issuers(plan):
    return [item["issuer_id"] for item in plan["selected"]]


class SamplingTests(unittest.TestCase):
    def frame(self):
        return [row(m, n, f"SYN-{m}-{n}", f"S{n % 2}") for m in MARKETS for n in range(20)]

    def test_six_markets_seed_and_input_order(self):
        frame, targets = self.frame(), {(m, s): 3 for m in MARKETS for s in ("S0", "S1")}
        plan = draw_plan(iter(frame), targets, "a")
        self.assertEqual(len(set(issuers(plan))), 36)
        self.assertFalse(any(s["shortfall"] for s in plan["strata"]))
        self.assertEqual(json.loads(json.dumps(plan)), plan)
        for n in range(5):
            random.Random(n).shuffle(frame)
            again = draw_plan(frame, dict(reversed(targets.items())), "a")
            self.assertEqual(again, plan)
        self.assertNotEqual(issuers(draw_plan(frame, targets, "b")), issuers(plan))

    def test_prior_issuers_are_excluded_in_every_market(self):
        for role in ("development", "holdout"):
            frame = [row("CN", 1, "SYN-X", role=role), row("CN", 1, "SYN-X"),
                     row("HK", 1, "SYN-X", "S2"), row("HK", 2, "SYN-Y", "S2")]
            plan = draw_plan(frame, {("CN", "S1"): 1, ("HK", "S2"): 2}, "a")
            self.assertEqual(issuers(plan), ["SYN-Y"])
            self.assertEqual([(s["eligible"], s["excluded_prior"], s["shortfall"])
                              for s in plan["strata"]], [(0, 1, 1), (1, 1, 1)])

    def test_cross_listing_and_share_classes_select_an_issuer_once(self):
        frame = [row("CN", 1, "SYN-X"), row("CN", 2, "SYN-X"), row("HK", 1, "SYN-X")]
        plan = draw_plan(frame, {("CN", "S1"): 1, ("HK", "S1"): 1}, "a")
        self.assertEqual(issuers(plan), ["SYN-X"])
        self.assertEqual(sum(s["shortfall"] for s in plan["strata"]), 1)

    def test_placement_matches_exhaustive_search(self):
        keys = [("CN", "S1"), ("HK", "S1"), ("US", "S1")]
        for case in range(150):
            rng = random.Random(case)
            targets = {key: rng.randint(1, 2) for key in keys}
            listed = {f"SYN-{n}": [k for k in keys if rng.random() < .5] for n in range(6)}
            frame = [row(k[0], int(i[4:]), i) for i, ks in listed.items() for k in ks]
            plan = draw_plan(frame, targets, "a")
            chosen = issuers(plan)
            self.assertEqual(len(chosen), len(set(chosen)))
            for item in plan["selected"]:
                self.assertIn((item["market"], item["sector"]), listed[item["issuer_id"]])
            # Hall's theorem: total shortfall = max over stratum subsets of need - supply.
            best = max(sum(targets[k] for k in subset)
                       - sum(bool(set(ks) & set(subset)) for ks in listed.values())
                       for size in range(4) for subset in combinations(keys, size))
            self.assertEqual(sum(s["shortfall"] for s in plan["strata"]), best)

    def test_shortfall_is_reported_and_not_filled_elsewhere(self):
        frame = [row("JP", 1, "SYN-A"), row("JP", 2, "SYN-B", "S2"), row("KR", 1, "SYN-C")]
        plan = draw_plan(frame, {("JP", "S1"): 3, ("TW", "S1"): 1}, "a")
        self.assertEqual(issuers(plan), ["SYN-A"])
        self.assertEqual([s["shortfall"] for s in plan["strata"]], [2, 1])
        self.assertEqual(plan["untargeted_strata"], [["JP", "S2"], ["KR", "S1"]])
        self.assertEqual(plan["untargeted_markets"], ["CN", "HK", "US", "KR"])

    def test_frame_hash_changes_when_an_issuer_is_removed(self):
        frame, targets = self.frame(), {("CN", "S1"): 2}
        plan = draw_plan(frame, targets, "a")
        gone = issuers(plan)[0]
        redraw = draw_plan([r for r in frame if r["issuer_id"] != gone], targets, "a")
        self.assertNotEqual(redraw["frame_sha256"], plan["frame_sha256"])

    def test_invalid_rows_are_all_reported(self):
        bad = [("market", "SG"), ("role", "test"), ("sector", " S1"), ("sector", "n/a")]
        bad += [("issuer_id", v) for v in ("", None, "syn-x", "SYN-X ", "UNKNOWN", "SYN-Ｘ")]
        bad += [("security_id", v) for v in ("1", "000001.SZ", "００００１", "000001\n", 1)]
        for field, value in bad:
            with self.subTest(field=field, value=value), self.assertRaisesRegex(
                    ValueError, "row 1: .*; row 2: "):
                broken = row("CN", 1, "SYN-X") | {field: value}
                draw_plan([broken, {}], {("CN", "S1"): 1}, "a")

    def test_security_formats(self):
        good = {"CN": ["000001"], "HK": ["00001"], "US": ["A", "SYN.B"],
                "JP": ["0001", "000A"], "KR": ["000001", "00000K"], "TW": ["0001", "0001A"]}
        wrong = {"CN": "00001", "HK": "0001", "US": "syn", "JP": "00001", "KR": "00001",
                 "TW": "00001"}
        for market in MARKETS:
            for value in good[market]:
                item = row(market, 1, "SYN-X") | {"security_id": value}
                self.assertEqual(len(draw_plan([item], {(market, "S1"): 1}, "a")["selected"]), 1)
            with self.subTest(market=market), self.assertRaisesRegex(ValueError, "security_id"):
                draw_plan([item | {"security_id": wrong[market]}], {(market, "S1"): 1}, "a")

    def test_conflicting_rows_are_rejected(self):
        first = row("CN", 1, "SYN-X")
        for second, message in ((first, "duplicate"), (row("CN", 1, "SYN-Y", role="holdout"),
                                "two issuers"), (row("CN", 2, "SYN-X", "S2"), "two sectors")):
            with self.subTest(message), self.assertRaisesRegex(ValueError, message):
                draw_plan([first, second], {("CN", "S1"): 1}, "a")

    def test_invalid_targets_and_seed(self):
        for targets in ({}, {("SG", "S1"): 1}, {("CN", ""): 1}, {"CN": 1}, {("CN", "S1"): 0},
                        {("CN", "S1"): True}, {("CN", "S1"): 1.0}):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                draw_plan([], targets, "a")
        for seed in ("", " ", None, 1):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                draw_plan([], {("CN", "S1"): 1}, seed)


if __name__ == "__main__":
    unittest.main()
