import csv
import json
import unittest
from collections import Counter

from src.quant_alternative_data.announcements import audit, INDEX
from src.quant_alternative_data.expansion import ROOT, plan, load_protocol, frozen_sample
from x1.compare import assess, moment, validate


class ExpansionTests(unittest.TestCase):
    def test_new_issuers_exclude_development_and_holdout(self):
        p = load_protocol()
        prior = set(p["development_issuers"]) | set(p["exposed_issuers"]) | set(frozen_sample(p))
        saved = json.loads((ROOT / "studies/cn-expansion-v1.json").read_text())
        self.assertEqual(plan(), saved)
        codes = {r["security_id"] for r in saved["selected"]}
        self.assertEqual(len(codes), 30)
        self.assertFalse(codes & prior)

    def test_source_versions_do_not_add_issuers(self):
        with (ROOT / "studies/cn-expansion-sources.csv").open(encoding="utf8") as f:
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
        peers = json.loads((ROOT / "us1/pilot.json").read_text(encoding="utf8"))["peers"]
        self.assertEqual(Counter(r["ticker"] for r in rows), {p["ticker"]: 2 for p in peers})
        self.assertEqual(audit(rows, "2026-10-01T00:00:00Z"),
                         dict(announcements=20, timed=10, archived=10, visible=0))
        self.assertEqual(audit(rows, "2026-12-25T00:00:00Z")["visible"], 6)
        with self.assertRaises(ValueError):
            audit(rows + rows[:1], "2026-12-25T00:00:00Z")
        with self.assertRaises(ValueError):
            audit([dict(rows[0], first_seen_at="2025-01-01T00:00:00Z")], "2026-12-25T00:00:00Z")

    def test_late_budget_has_no_usable_window(self):
        data = validate(json.loads((ROOT / "x1/public.json").read_text(encoding="utf8")))
        self.assertFalse(assess(data, moment("2026-01-16T12:00:00+08:00")))
        result, = assess(data, moment("2026-12-25T09:00:00+08:00"))
        self.assertIn("expired", result["event_issues"])
        self.assertFalse(result["event_usable"])
