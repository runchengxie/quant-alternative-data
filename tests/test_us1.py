from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.research.us_earnings.pilot import (TOPICS, compare, join, load, next_quarter, relative_return,
                       revenue_growth, validate, verify)

Q1, Q2, Q3 = (2026, 1), (2026, 2), (2026, 3)


class PilotTests(unittest.TestCase):
    """Recorded facts from Intel's public filings."""

    def setUp(self):
        self.data = load()

    def test_ten_peers_and_two_collected(self):
        self.assertEqual([p["ticker"] for p in self.data["peers"] if p["status"] == "collected"],
                         ["INTC", "AMD"])
        self.assertEqual({s["ticker"] for s in self.data["sources"]}, {"INTC", "AMD"})

    def test_amd_midpoint_and_inventory(self):
        base = compare(self.data, "AMD", Q1, Q2)["disclosure_only"]
        self.assertEqual(base["inventory"]["changes"][0]["midpoint_change"], 423)
        self.assertEqual(base["guidance"]["changes"][0]["midpoint_change"], 1.8)
        self.assertEqual(revenue_growth(self.data, "AMD", Q2)["value"], round(11536 / 7685 - 1, 6))
        self.assertIsNone(revenue_growth(self.data, "AMD", Q3)["value"])
        self.assertEqual(join(self.data, "AMD", Q1, Q2, [], {}, datetime.now(timezone.utc))["status"],
                         "undated_release")

    def test_disclosure_only_baseline(self):
        result = compare(self.data, "INTC", Q1, Q2)
        self.assertEqual((result["qa_status"], result["management_call"],
                          result["analyst_questions"]), ("unavailable", None, None))
        base = result["disclosure_only"]
        self.assertEqual({t: base[t]["status"] for t in TOPICS},
                         {"orders": "not_found", "prices": "compared",
                          "inventory": "compared", "guidance": "compared"})
        self.assertEqual(base["guidance"]["changes"][0]["midpoint_change"], 2)
        self.assertEqual(base["inventory"]["changes"][0]["midpoint_change"], 66)

    def test_growth_in_hindsight(self):
        self.assertEqual(revenue_growth(self.data, "INTC", Q2)["value"], 0.254219)
        self.assertEqual(revenue_growth(self.data, "INTC", Q3)["value"], 0.209478)

    def test_recorded_numbers_appear_in_their_quotes(self):
        for item in self.data["statements"]:
            for value in (item["low"], item["high"]):
                self.assertIn(str(value), item["quote"].replace(",", ""))

    def test_unknown_publication_time_blocks_replay(self):
        self.assertTrue(all(s["published_at"] is None for s in self.data["sources"]))
        late = datetime(2100, 1, 1, tzinfo=timezone.utc)
        self.assertEqual(compare(self.data, "INTC", Q1, Q2, late)["disclosure_only"]["guidance"]
                         ["status"], "missing_source")
        result = join(self.data, "INTC", Q1, Q2, [], {}, late)
        self.assertEqual((result["status"], result["signal"], result["returns"]),
                         ("undated_release", None, None))


class SyntheticTests(unittest.TestCase):
    """SYNTHETIC: every issuer, time, price, figure, quote and call below is fictional."""

    def setUp(self):
        self.peers = [f"DEMO{i}" for i in range(10)]
        self.sessions = [datetime(2026, 8, 3, 20, tzinfo=timezone.utc) + timedelta(days=i)
                         for i in range(25)]
        self.closes = {name: {day: 100.0 for day in self.sessions} for name in self.peers}
        self.as_of = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.data = {"peers": [{"ticker": name, "status": "synthetic"} for name in self.peers],
                     "sources": [], "statements": []}
        for quarter, published, guidance, revenue in (
                (1, "2026-05-01T20:05:00+00:00", 10, 100),
                (2, "2026-08-03T20:05:00+00:00", 12, 110),
                (3, "2026-11-02T21:05:00+00:00", 13, 120)):
            self.source(f"Q{quarter}", quarter, published)
            self.fact(f"Q{quarter}", "guidance", "next_quarter_revenue", guidance)
            self.fact(f"Q{quarter}", "revenue", "revenue", revenue)
            self.fact(f"Q{quarter}", "revenue", "revenue_prior_year", 100)

    def source(self, name, quarter, published, **changes):
        self.data["sources"].append({
            "id": name, "ticker": "DEMO0", "year": 2026, "quarter": quarter,
            "event": "earnings_release", "revision": 1, "kind": "filing", "license": None,
            "published_at": published, "first_seen_at": published} | changes)

    def fact(self, source, topic, metric, value, role="management", section="filing"):
        self.data["statements"].append({
            "source": source, "topic": topic, "metric": metric, "unit": "demo", "low": value,
            "high": value, "role": role, "section": section, "quote": "fictional"})

    def find(self, name):
        return next(s for s in self.data["sources"] if s["id"] == name)

    def joined(self, **changes):
        return join(**({"data": self.data, "ticker": "DEMO0", "before": Q1, "after": Q2,
                        "sessions": self.sessions, "closes": self.closes, "as_of": self.as_of}
                       | changes))

    def guidance_change(self, result):
        return result["signal"]["disclosure_only"]["guidance"]["changes"][0]["midpoint_change"]

    def add_calls(self):
        for quarter in (1, 2):
            name = f"C{quarter}"
            self.source(name, quarter, self.find(f"Q{quarter}")["published_at"],
                        kind="transcript", event="call", license="synthetic fixture")
            self.fact(name, "prices", "price_change", quarter, section="answer")
            self.fact(name, "orders", "asked", None, "analyst", "question")

    def test_join_enters_after_release_and_excludes_subject_from_industry(self):
        self.closes["DEMO0"][self.sessions[6]] = 110
        self.closes["DEMO0"][self.sessions[21]] = 120
        for name in self.peers[1:]:
            self.closes[name][self.sessions[6]] = 102
        result = self.joined()
        self.assertEqual((result["status"], result["entry"]), ("joined", self.sessions[1]))
        self.assertEqual([r["horizon"] for r in result["returns"]], [5, 20])
        self.assertAlmostEqual(result["returns"][0]["value"], 0.08)
        self.assertAlmostEqual(result["returns"][1]["value"], 0.20)
        self.assertEqual(self.guidance_change(result), 2)
        self.assertEqual(result["next_revenue_growth"]["value"], 0.2)

    def test_release_exactly_at_close_waits_for_next_session(self):
        for key in ("published_at", "first_seen_at"):
            self.find("Q2")[key] = self.sessions[0].isoformat()
        self.assertEqual(self.joined()["entry"], self.sessions[1])

    def test_late_observation_delays_entry(self):
        self.find("Q2")["first_seen_at"] = "2026-08-05T12:00:00+00:00"
        self.assertEqual(self.joined()["entry"], self.sessions[2])

    def test_unknown_times_are_held(self):
        for key in ("published_at", "first_seen_at"):
            data = deepcopy(self.data)
            next(s for s in data["sources"] if s["id"] == "Q2")[key] = None
            self.assertEqual(self.joined(data=data)["status"], "undated_release")

    def test_later_disclosures_and_revisions_do_not_change_the_signal(self):
        original = self.joined()["signal"]
        self.source("Q2r", 2, "2026-08-20T12:00:00+00:00", revision=2)
        self.fact("Q2r", "guidance", "next_quarter_revenue", 99)
        self.source("Q2q", 2, "2026-08-20T12:00:00+00:00", event="quarterly_report")
        self.fact("Q2q", "prices", "price_change", 50)
        self.assertEqual(self.joined()["signal"], original)
        later = compare(self.data, "DEMO0", Q1, Q2, self.as_of)["disclosure_only"]
        self.assertEqual(later["guidance"]["changes"][0]["midpoint_change"], 89)
        self.assertEqual(later["prices"]["status"], "one_period_only")

    def test_outcomes_never_enter_the_signal(self):
        original = self.joined()
        for item in self.data["statements"]:
            if item["source"] == "Q3":
                item["low"] = item["high"] = item["high"] * 2
        self.closes["DEMO0"][self.sessions[6]] = 500
        changed = self.joined()
        self.assertEqual(changed["signal"], original["signal"])
        self.assertNotEqual(changed["returns"], original["returns"])

    def test_immature_outcomes_are_missing(self):
        result = self.joined(as_of=self.sessions[6])
        self.assertEqual([r["status"] for r in result["returns"]], ["not_yet_observed"] * 2)
        self.assertEqual(result["next_revenue_growth"], {"status": "missing", "value": None})
        self.assertEqual([r["status"] for r in self.joined(as_of=self.sessions[7])["returns"]],
                         ["observed", "not_yet_observed"])
        self.assertEqual(self.joined(as_of=self.sessions[1])["status"], "not_yet_observed")
        self.assertEqual(self.joined(sessions=self.sessions[:10])["returns"][1]["status"],
                         "calendar_too_short")

    def test_outcome_known_at_entry_is_rejected(self):
        for key in ("published_at", "first_seen_at"):
            self.find("Q3")[key] = "2026-08-03T21:00:00+00:00"
        self.source("Q3r", 3, "2026-11-20T12:00:00+00:00", revision=2)
        self.fact("Q3r", "revenue", "revenue", 130)
        self.fact("Q3r", "revenue", "revenue_prior_year", 100)
        self.assertEqual(self.joined()["next_revenue_growth"]["status"], "known_at_entry")

    def test_missing_prices_are_named_and_never_dropped(self):
        for name in ("DEMO0", "DEMO7"):
            closes = deepcopy(self.closes)
            del closes[name][self.sessions[6]]
            short, long = self.joined(closes=closes)["returns"]
            self.assertEqual((short["status"], short["value"], short["missing"]),
                             ("price_missing", None, [name]))
            self.assertEqual(long["status"], "observed")
        for price in (0, float("nan")):
            self.closes["DEMO3"][self.sessions[6]] = price
            with self.assertRaises(ValueError):
                relative_return(self.peers, "DEMO0", self.sessions, self.closes, 1, 5, self.as_of)

    def test_qa_stays_separate_from_the_baseline(self):
        baseline = compare(self.data, "DEMO0", Q1, Q2)["disclosure_only"]
        self.add_calls()
        validate(self.data)
        result = compare(self.data, "DEMO0", Q1, Q2)
        self.assertEqual((result["disclosure_only"], result["qa_status"]), (baseline, "available"))
        self.assertEqual(result["management_call"]["prices"]["changes"][0]["midpoint_change"], 1)
        self.assertEqual(result["management_call"]["orders"]["status"], "not_found")
        self.assertEqual([q["orders"] for q in result["analyst_questions"]], [1, 1])
        self.data["sources"].remove(self.find("C1"))
        result = compare(self.data, "DEMO0", Q1, Q2)
        self.assertEqual((result["disclosure_only"], result["qa_status"]),
                         (baseline, "unavailable"))

    def test_invalid_records_are_rejected(self):
        self.add_calls()
        answer = next(i for i, s in enumerate(self.data["statements"]) if s["section"] == "answer")
        call = self.data["sources"].index(self.find("C1"))
        for group, index, changes in [
            ("statements", answer, {"role": "analyst"}),
            ("statements", answer + 1, {"role": "management"}),
            ("statements", answer + 1, {"low": 5, "high": 5}),
            ("statements", 0, {"role": "analyst", "section": "question"}),
            ("statements", 0, {"low": 20}),
            ("statements", 0, {"quote": " "}),
            ("sources", call, {"license": None}),
            ("sources", 0, {"published_at": "2026-05-01T20:05:00"}),
        ]:
            with self.subTest(changes=changes):
                data = deepcopy(self.data)
                data[group][index].update(changes)
                with self.assertRaises(ValueError):
                    validate(data)

    def test_quarters_and_calendar_must_be_ordered(self):
        self.assertEqual(next_quarter((2026, 4)), (2027, 1))
        with self.assertRaises(ValueError):
            self.joined(after=Q3)
        with self.assertRaises(ValueError):
            self.joined(sessions=self.sessions[::-1])

    def test_verify_checks_hash_and_quote(self):
        raw = b"<p>Net <b>revenue</b></p><td>$ 5</td>"
        source = {"id": "X", "url": "https://example.invalid/x.htm",
                  "sha256": hashlib.sha256(raw).hexdigest()}
        data = {"sources": [source], "statements": [{"source": "X", "quote": "Net revenue $ 5"}]}
        with TemporaryDirectory() as folder:
            Path(folder, "x.htm").write_bytes(raw)
            self.assertEqual(verify(data, Path(folder)), {"sources": 1, "statements": 1})
            data["statements"][0]["quote"] = "Net revenue $ 6"
            with self.assertRaises(ValueError):
                verify(data, Path(folder))
            Path(folder, "x.htm").write_bytes(raw + b" ")
            with self.assertRaises(ValueError):
                verify(data, Path(folder))


if __name__ == "__main__":
    unittest.main()
