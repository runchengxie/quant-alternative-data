import csv
import json
import unittest
from collections import Counter

from src.quant_alternative_data.research.us_earnings.announcements import audit, INDEX
from src.quant_alternative_data.paths import ARTIFACTS
from src.quant_alternative_data.research.cn_rd.expansion import plan, load_protocol, frozen_sample
from src.quant_alternative_data.research.cross_market.compare import assess, moment, validate


class ExpansionTests(unittest.TestCase):
    def test_new_issuers_exclude_development_and_holdout(self):
        p = load_protocol()
        prior = set(p["development_issuers"]) | set(p["exposed_issuers"]) | set(frozen_sample(p))
        saved = json.loads((ARTIFACTS / "studies/cn-expansion-v1.json").read_text())
        self.assertEqual(plan(), saved)
        self.assertEqual(saved["strata"][0]["excluded_prior"], 20)
        codes = {r["security_id"] for r in saved["selected"]}
        self.assertEqual(len(codes), 30)
        self.assertFalse(codes & prior)

    def test_cohort_separation(self):
        with (ARTIFACTS / "studies/filings.csv").open(encoding="utf8") as f:
            development = list(csv.DictReader(f))
        with (ARTIFACTS / "studies/cn-expansion-sources.csv").open(encoding="utf8") as f:
            exploration = list(csv.DictReader(f))
        self.assertEqual(len(development), 100)
        cohorts = [{r["code"] for r in rows} for rows in (development, exploration)]
        cohorts.append(set(frozen_sample(load_protocol())))
        self.assertEqual(list(map(len, cohorts)), [20, 30, 10])
        self.assertEqual(len(set.union(*cohorts)), 60)
        for field in ("url", "sha256"):
            self.assertEqual(len({r[field] for r in development + exploration}), 193)

    def test_source_versions_do_not_add_issuers(self):
        with (ARTIFACTS / "studies/cn-expansion-sources.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        sample = plan()
        expected = {(r["security_id"], str(y)) for r in sample["selected"]
                    for y in sample["fiscal_years"]}
        originals = [(r["code"], r["year"]) for r in rows if r["version"] == "original"]
        self.assertEqual(Counter(originals), Counter(expected))
        self.assertEqual({(r["code"], r["year"]) for r in rows}, expected)
        self.assertEqual(len(rows), 93)
        self.assertEqual(len({r["sha256"] for r in rows}), len(rows))

    def test_announcements_are_late_and_not_filings(self):
        with INDEX.open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        peers = json.loads((ARTIFACTS / "us1/pilot.json").read_text(encoding="utf8"))["peers"]
        self.assertEqual(Counter(r["ticker"] for r in rows), {p["ticker"]: 2 for p in peers})
        self.assertEqual(audit(rows, "2026-10-01T00:00:00Z"),
                         dict(announcements=20, timed=10, archived=10, visible=0))
        self.assertEqual(audit(rows, "2026-12-25T00:00:00Z")["visible"], 6)
        with self.assertRaises(ValueError):
            audit(rows + rows[:1], "2026-12-25T00:00:00Z")
        with self.assertRaises(ValueError):
            audit([dict(rows[0], first_seen_at="2025-01-01T00:00:00Z")], "2026-12-25T00:00:00Z")

    def test_untimed_release_still_has_a_date_bound(self):
        with INDEX.open(encoding="utf8") as f:
            row = next(r for r in csv.DictReader(f) if r["ticker"] == "NVDA")
        with self.assertRaises(ValueError):
            audit([dict(row, first_seen_at="2026-05-20T03:59:59Z")], "2026-12-25T00:00:00Z")
        result = audit([dict(row, first_seen_at="2026-05-20T04:00:00Z")], "2026-12-25T00:00:00Z")
        self.assertEqual(result["visible"], 0)

    def test_prior_a_share_blocks_h_share_alias(self):
        from src.quant_alternative_data.universe.sampling import draw_plan
        for cn, hk in [("002202", "02208"), ("688981", "00981")]:
            frame = [dict(market=m, security_id=s, issuer_id=m+":"+s, sector="S", role=r)
                     for m, s, r in [("CN", cn, "holdout"), ("HK", hk, "candidate")]]
            result = draw_plan(frame, {("HK", "S"): 1}, "test")
            self.assertEqual(result["selected"], [])
            self.assertEqual(result["strata"][0]["excluded_prior"], 1)
            with self.assertRaises(ValueError):
                draw_plan([dict(frame[1], issuer_id="OTHER")], {("HK", "S"): 1}, "test")

    def test_late_budget_has_no_usable_window(self):
        data = validate(json.loads((ARTIFACTS / "x1/public.json").read_text(encoding="utf8")))
        self.assertFalse(assess(data, moment("2026-01-16T12:00:00+08:00")))
        result, = assess(data, moment("2026-12-25T09:00:00+08:00"))
        self.assertIn("expired", result["event_issues"])
        self.assertFalse(result["event_usable"])
