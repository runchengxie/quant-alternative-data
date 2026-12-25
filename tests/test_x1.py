from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import unittest

from src.quant_alternative_data.research.cross_market.compare import assess, available, compare, moment, validate

FOLDER = Path(__file__).resolve().parents[1] / "artifacts/x1"
CAPEX = "2030-02-05T09:00:00+08:00"
ORDERS = "2030-03-05T09:00:00+08:00"
END = "2030-12-31T00:00:00+08:00"


def load(name):
    return json.loads((FOLDER / name).read_text(encoding="utf-8"))


def find(records, name):
    return next(r for r in records if r["id"] == name)


class PublicLinkTests(unittest.TestCase):
    def test_annual_screen_is_separate_and_unscored(self):
        from src.quant_alternative_data.research.cross_market.compare import visible, link_issues
        data = validate(load("annual-unreviewed.json"))
        self.assertFalse(data["synthetic"])
        self.assertEqual(len(data["links"]), 9)
        self.assertFalse(list(visible(data["links"], moment("2026-12-25T09:00:00+08:00"))))
        cutoff = moment("2026-12-25T17:30:00+08:00")
        self.assertEqual(len(list(visible(data["links"], cutoff))), 9)
        self.assertEqual(assess(data, cutoff), [])
        for row in data["links"]:
            self.assertIn("unreviewed", link_issues(row, cutoff, 730))
            self.assertRegex(row["source_version"], r"^sha256:[0-9a-f]{64}$")
        acm = find(data["links"], "acm-hynix-fy2024")
        self.assertNotIn("stale", link_issues(acm, cutoff, 730))

    def test_disclosed_buyer_cannot_receive_supplier_score(self):
        from src.quant_alternative_data.research.cross_market.compare import assess_link
        data = validate(load("annual-unreviewed.json"))
        buyer = find(data["links"], "smartsens-tsmc-fy2024")
        self.assertEqual((buyer["a_share"], buyer["overseas"], buyer["relation"]),
                         ("SSE:688213", "TWSE:2330", "customer"))
        event = {"kind": "capex", "change": "increase"}
        result = assess_link(event, buyer | {"reviewer": "synthetic"},
                             moment("2026-12-25T17:30:00+08:00"), 730)
        self.assertIn("unresolved_direction", result["issues"])
        self.assertEqual(result["contribution"], 0)

    def test_materials_disclosure_alone_does_not_create_a_signal(self):
        from src.quant_alternative_data.research.cross_market.compare import visible, link_issues
        data = validate(load("public.json"))
        self.assertFalse(data["synthetic"])
        link, = data["links"]
        self.assertEqual((link["a_share"], link["overseas"]), ("SZSE:300666", "TWSE:2330"))
        cutoff = moment(link["first_seen"])
        self.assertFalse(list(visible(data["links"], cutoff)))
        after = cutoff + timedelta(seconds=1)
        self.assertEqual(len(list(visible(data["links"], after))), 1)
        self.assertIn("unreviewed", link_issues(link, after, 730))
        self.assertEqual(assess(data, after), [])
        self.assertEqual(compare(data, after)["rows"], [])

    def test_hynix_late_observation_cannot_create_a_trade_or_control(self):
        data = validate(load("hynix-unreviewed.json"))
        self.assertFalse(data["synthetic"])
        event, = data["events"]
        self.assertEqual(assess(data, moment(event["first_seen"])), [])
        cutoff = moment("2026-12-25T09:00:00+08:00")
        results = assess(data, cutoff)
        self.assertEqual({r["a_share"]: r["state"] for r in results},
                         {"SSE:688082": "stale", "SSE:688120": "unknown"})
        for result in results:
            self.assertCountEqual(result["event_issues"], ["expired", "unreviewed"])
            self.assertTrue(all(link["contribution"] == 0 for link in result["links"]))
        self.assertEqual(data["panel"], [])
        self.assertEqual(compare(data, cutoff)["rows"], [])


class SyntheticTests(unittest.TestCase):
    def setUp(self):
        self.data = validate(load("synthetic.json"))

    def states(self, when, event, **options):
        validate(self.data)
        return {a["a_share"].removeprefix("SYN:"): a["state"]
                for a in assess(self.data, moment(when), **options) if a["event"] == event}

    def scored(self, as_of=END):
        validate(self.data)
        return {(r["decision"], r["a_share"].removeprefix("SYN:")): r
                for r in compare(self.data, moment(as_of))["rows"]}

    def test_states_keep_unknown_stale_and_control_apart(self):
        self.assertEqual(self.states(CAPEX, "fab-capex"), {
            "SUPPLIER": "linked", "RIVAL": "unlinked", "STALE": "stale",
            "UNKNOWN": "unknown", "CONTROL": "unlinked"})

    def test_missing_record_is_unknown(self):
        self.data["links"] = [r for r in self.data["links"] if r["id"] != "control-fab"]
        self.assertEqual(self.states(CAPEX, "fab-capex")["CONTROL"], "unknown")

    def test_unknown_or_stale_link_contaminates_control(self):
        for relation, evidence, state in (("unknown", "2029-12-31", "unknown"),
                                          ("supplier", "2026-12-31", "stale")):
            with self.subTest(state):
                self.data = load("synthetic.json")
                extra = dict(find(self.data["links"], "control-fab"), id="extra",
                             relation=relation, evidence_as_of=evidence)
                self.data["links"].append(extra)
                self.assertEqual(self.states(CAPEX, "fab-capex")["CONTROL"], state)

    def test_demand_and_competition_have_separate_signs(self):
        rows = self.scored()
        supplier, rival = rows[CAPEX, "SUPPLIER"], rows[ORDERS, "RIVAL"]
        self.assertEqual((supplier["demand"], supplier["competition"]), (1, 0))
        self.assertEqual((rival["demand"], rival["competition"]), (0, -1))
        find(self.data["events"], "fab-capex")["change"] = "decrease"
        self.assertEqual(self.scored()[CAPEX, "SUPPLIER"]["demand"], -1)

    def test_unsupported_direction_is_unknown(self):
        for relation in ("customer", "competitor"):
            with self.subTest(relation):
                find(self.data["links"], "supplier-fab")["relation"] = relation
                self.assertEqual(self.states(CAPEX, "fab-capex")["SUPPLIER"], "unknown")
                self.assertEqual(self.scored()[CAPEX, "SUPPLIER"]["demand"], 0)

    def test_three_models_on_the_same_rows(self):
        result = compare(self.data, moment(END))
        summary = result["matched_linked_and_unlinked"]
        self.assertEqual(summary["rows"], 6)
        for model, error in (("price", 0.004), ("event", 0.036 / 6), ("relationship", 0.024 / 6)):
            self.assertAlmostEqual(summary["mean_absolute_error"][model], error)
        pairs = summary["within_date_pairs"]
        self.assertEqual(pairs["price"], {"correct": 0, "wrong": 0, "tied": 6})
        self.assertEqual(pairs["event"], pairs["price"])
        # The fixture includes a rival that rises despite the hypothesised competitive pressure.
        self.assertEqual(pairs["relationship"], {"correct": 2, "wrong": 2, "tied": 2})
        self.assertEqual(result["excluded"], {"missing_outcome": 1})

    def test_stale_and_unknown_links_add_nothing(self):
        rows = self.scored()
        for firm in ("STALE", "UNKNOWN", "CONTROL"):
            predictions = rows[CAPEX, firm]["predictions"]
            self.assertEqual(predictions["relationship"], predictions["price"])
            self.assertGreater(predictions["event"], predictions["price"])

    def test_link_age_and_end_date_boundaries(self):
        link = find(self.data["links"], "supplier-fab")
        age = (moment(CAPEX).date() - moment("2029-12-31T00:00:00+08:00").date()).days
        self.assertEqual(self.states(CAPEX, "fab-capex", link_days=age)["SUPPLIER"], "linked")
        self.assertEqual(self.states(CAPEX, "fab-capex", link_days=age - 1)["SUPPLIER"], "stale")
        link["valid_to"] = "2030-02-05"
        self.assertEqual(self.states(CAPEX, "fab-capex")["SUPPLIER"], "linked")
        link["valid_to"] = "2030-02-04"
        self.assertEqual(self.states(CAPEX, "fab-capex")["SUPPLIER"], "stale")
        link.update(valid_from="2030-02-06", valid_to=None)
        self.assertEqual(self.states(CAPEX, "fab-capex")["SUPPLIER"], "unknown")

    def test_availability_must_precede_decision(self):
        event = find(self.data["events"], "fab-capex")
        event["first_seen"] = CAPEX
        self.assertEqual(self.states(CAPEX, "fab-capex"), {})
        self.assertEqual(self.scored()[CAPEX, "SUPPLIER"]["state"], "no_event")
        event["first_seen"] = None
        self.assertEqual(self.states(END, "fab-capex"), {})

    def test_date_only_publication_waits_for_day_end(self):
        event = find(self.data["events"], "fab-capex")
        event.update(published="2030-02-05+08:00", first_seen="2030-02-05T07:00:00+08:00")
        self.assertEqual(available(event), moment("2030-02-06T00:00:00+08:00"))
        self.assertEqual(self.states(CAPEX, "fab-capex"), {})

    def test_future_records_do_not_change_earlier_scores(self):
        cutoff = moment(CAPEX)
        before = self.scored("2030-02-06T00:00:00+08:00")
        for kind in ("events", "links"):
            self.data[kind] = [r for r in self.data[kind] if available(r) < cutoff]
        self.assertEqual(self.scored("2030-02-06T00:00:00+08:00"), before)
        self.assertTrue(all(key[0] == CAPEX for key in before))

    def test_correction_applies_only_once_visible(self):
        link = find(self.data["links"], "supplier-fab")
        self.data["links"].append(dict(link, revision=2, relation="none_found",
                                       published="2030-02-06+08:00",
                                       first_seen="2030-02-07T08:00:00+08:00"))
        self.assertEqual(self.states(CAPEX, "fab-capex")["SUPPLIER"], "linked")
        self.assertEqual(self.states("2030-02-07T08:00:00+08:00", "fab-capex")["SUPPLIER"],
                         "linked")
        self.assertEqual(self.states("2030-02-07T09:00:00+08:00", "fab-capex")["SUPPLIER"],
                         "unlinked")

    def test_correction_or_late_observation_does_not_refresh_old_event(self):
        event = find(self.data["events"], "fab-capex")
        late = moment(CAPEX) + timedelta(days=30)
        correction = dict(event, revision=2, published="2030-03-06T09:00:00+08:00",
                          first_seen="2030-03-06T09:00:00+08:00")
        self.data["events"].append(correction)
        validate(self.data)
        found = [a for a in assess(self.data, late) if a["event"] == "fab-capex"]
        self.assertEqual({a["event_revision"] for a in found}, {2})
        self.assertTrue(all("expired" in a["event_issues"] for a in found))
        self.data["events"].remove(correction)
        event["first_seen"] = (late - timedelta(hours=1)).isoformat()
        found = [a for a in assess(self.data, late) if a["event"] == "fab-capex"]
        self.assertTrue(found and all("expired" in a["event_issues"] for a in found))

    def test_dated_revision_cannot_follow_an_undated_original(self):
        event = find(self.data["events"], "fab-capex")
        self.data["events"].append(dict(event, revision=2))
        event["first_seen"] = None
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_validity_uses_the_china_date(self):
        find(self.data["links"], "supplier-fab")["valid_to"] = "2030-02-04"
        find(self.data["events"], "fab-capex")["first_seen"] = "2030-02-05T05:01:00+08:00"
        self.assertEqual(self.states("2030-02-04T22:00:00+00:00", "fab-capex")["SUPPLIER"],
                         "stale")

    def test_unreviewed_records_are_held(self):
        find(self.data["links"], "supplier-fab")["reviewer"] = None
        self.assertEqual(self.states(CAPEX, "fab-capex")["SUPPLIER"], "unknown")
        find(self.data["events"], "fab-capex")["reviewer"] = None
        self.assertEqual(self.scored()[CAPEX, "SUPPLIER"]["state"], "no_event")

    def test_pending_outcomes_are_not_scored(self):
        result = compare(self.data, moment(CAPEX))
        self.assertEqual(result["rows"], [])
        self.assertIsNone(result["matched_linked_and_unlinked"])
        self.assertEqual(result["excluded"], {"pending_outcome": 9, "missing_outcome": 1})

    def test_validator_rejects_bad_records(self):
        cases = {
            "naive time": ("events", "first_seen", "2030-02-05T07:00:00"),
            "date without zone": ("events", "published", "2030-02-04"),
            "seen before publication": ("events", "first_seen", "2030-02-01T00:00:00+08:00"),
            "blank source version": ("events", "source_version", " "),
            "unlabelled source": ("events", "source", "https://example.com"),
            "bad change": ("events", "change", "up"),
            "revision gap": ("events", "revision", 2),
            "swapped side": ("links", "a_share", "SYN:FAB"),
            "bad relation": ("links", "relation", "partner"),
            "evidence after publication": ("links", "evidence_as_of", "2030-01-03"),
            "unknown field": ("links", "comment", "x"),
            "theme lookahead": ("panel", "theme_available", CAPEX),
            "outcome before decision": ("panel", "outcome_available", CAPEX),
            "nonfinite": ("panel", "theme_return", float("nan")),
        }
        for name, (kind, field, value) in cases.items():
            with self.subTest(name):
                data = deepcopy(self.data)
                data[kind][0][field] = value
                with self.assertRaises(ValueError):
                    validate(data)
        for kind in ("entities", "events", "links", "panel"):
            with self.subTest(duplicate=kind), self.assertRaises(ValueError):
                data = deepcopy(self.data)
                data[kind].append(deepcopy(data[kind][0]))
                validate(data)


    def test_synthetic_inputs_cannot_be_relabelled_as_real(self):
        self.data["synthetic"] = False
        with self.assertRaises(ValueError):
            validate(self.data)


if __name__ == "__main__":
    unittest.main()
