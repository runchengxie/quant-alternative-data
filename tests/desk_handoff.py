"""Opt-in offline tests of both checkouts. Run with -m unittest tests.desk_handoff."""

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from src.quant_alternative_data.paths import ROOT
from tests.test_desk_catalog import convert, prepare, SEEN


OPEN = "2026-02-02T09:30:00+08:00"
NEXT = "2026-02-03T09:30:00+08:00"
END = "2026-02-03T09:30:00.001+08:00"


def claim(key, observed, precision="timestamp"):
    text = "送样，交付待核实。"
    proof = dict(
        fields=["issuer", "product", "kind", "assertion"], medium="original",
        source="synthetic", location="p.1", stance="support", excerpt=text, quote="送样",
        published="2026-02-01T23:59:59.999+08:00", publication_precision=precision,
        first_seen=observed, source_sha256="e" * 64,
    )
    return dict(id=key, version=1, issuer="SYN", product="demo", unit=None, event=None,
                kind="sample_shipping", note="firstpass", assertion=text,
                effective=observed or SEEN, evidence=[proof])


class Handoff(TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))
        self.desk = Path(os.environ["RESEARCH_DESK_CHECKOUT"]).resolve(strict=True)

    def write(self, name, data):
        path = self.folder / name
        path.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True), encoding="utf-8")
        return path

    def desk_cli(self, script, *args):
        path = self.desk / "packages/editorial-workbench/scripts" / (script + ".ts")
        return json.loads(subprocess.check_output(["node", path, *args], cwd=self.desk))

    def test_annual_summaries_can_be_reviewed_but_never_fill_an_unobserved_session(self):
        def command(*args):
            return json.loads(subprocess.check_output(
                [sys.executable, "-B", "-m", "src.quant_alternative_data", *args], cwd=ROOT))

        def desk(*args):
            return self.desk_cli("company-events", "--store", self.folder / "annual.sqlite", *args)

        packet = self.write("batch.json", command("annual-evidence"))
        self.assertEqual(desk("--import", packet), dict(inserted=48, duplicates=0))
        self.assertEqual(desk("--import", packet), dict(inserted=0, duplicates=48))
        self.assertEqual(len(desk("--issuer", "HK.00992")["results"]), 8)
        self.assertEqual(len(desk("--kind", "orders_omitted")["results"]), 3)
        self.assertEqual(desk("--as-of", "2030-01-01T00:00:00Z")["results"], [])
        private = desk("--export-review")
        self.assertEqual(private["schema"], "company-events.review.v1")
        history = desk("--export-history")
        self.assertEqual(private["history_sha256"], history["manifest"]["sha256"])
        self.assertNotIn("https://", json.dumps(history))
        self.assertNotIn('"excerpt"', json.dumps(history))
        path = self.write("annual-history.json", history)

        # Independent roster and synthetic clock. No claim about real sessions.
        expected = {"JP": [], "HK": []}
        for issuer in ("JP.7974", "JP.8035", "JP.6857", "HK.00992", "HK.01810"):
            for year in range(2018, 2026):
                close = "12-31" if issuer == "HK.01810" else "03-31"
                prefix = f"annual.{issuer}.{year}-{close}."
                expected[issuer[:2]].append(prefix + "inventory")
                if issuer == "JP.6857":
                    expected["JP"].append(prefix + "orders")
        self.assertCountEqual([c["id"] for c in private["claims"]], expected["JP"] + expected["HK"])
        for market, ids in expected.items():
            calendar = self.write(market + ".json", dict(
                market="fixture-" + market, opens=[OPEN, NEXT], calendar_start="2026-02-01T00:00:00Z",
                expected=ids))
            lock = self.write(market + "-lock.json", command("event-study", path, calendar, "--freeze"))
            result = command("event-study", path, calendar, "--lock", lock, "--as-of", END)
            self.assertTrue(result["lock_verified"])
            self.assertEqual(result["missing"], [])
            self.assertCountEqual(result["missing_times"], [[key, 1] for key in ids])
            self.assertEqual(result["samples"], [])
            self.assertEqual(result["coverage"], 0)

    def test_selected_page_to_one_document(self):
        index, review = prepare(self.folder)
        for published in (None, SEEN):
            review["filings"][0]["published"] = published
            result = convert(index, review)
            self.assertEqual(result.returncode, 0, result.stderr)
            path = self.write("catalog.json", json.loads(result.stdout))

            def query(*args):
                return self.desk_cli("disclosures", "--catalog", path, *args)

            report = query()
            self.assertEqual(report["diligence"]["unknown"], ["1001"])
            (filing,) = report["filings"]
            self.assertEqual(filing["body"], "missing")
            self.assertEqual(filing["index_sha256"], review["filings"][0]["index_sha256"])
            self.assertEqual([s["code"] for s in filing["securities"]], ["000001", "000002"])
            for code in ("000001", "000002"):
                (row,) = query("--code", code)["filings"]
                self.assertEqual((row["id"], row["code"]), ("1001", code))
            self.assertEqual(len(query("--as-of", SEEN)["filings"]), int(published is not None))

    def test_snapshots_to_strict_open_audit(self):
        original = claim("revised", "2026-02-02T08:00:00+08:00")
        correction = dict(claim("revised", SEEN), version=2, note="corrected")
        correction["evidence"].append(
            dict(correction["evidence"][0], stance="refute", fields=["kind"], source="counter")
        )
        claims = [original, correction, claim("open", OPEN), claim("gap", None),
                  claim("coarse", SEEN, "date_end_proxy")]
        batch = self.write("batch.json", dict(schema="company-events.v1", claims=claims))
        calendar = self.write("calendar.json", dict(
            market="SSE", opens=[OPEN, NEXT], calendar_start="2026-02-01T00:00:00+08:00",
            expected=["absent", "gap", "coarse", "revised", "open"],
        ))

        def desk(*args):
            return self.desk_cli("company-events", "--store", self.folder / "events.sqlite", *args)

        def study(path, *args, succeeds=True):
            cmd = [sys.executable, "-B", "-m", "src.quant_alternative_data",
                   "event-study", path, calendar, *args]
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            if succeeds:
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(result.stdout)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("Traceback", result.stderr)
            self.assertNotIn(str(self.folder), result.stderr)

        self.assertEqual(desk("--import", batch)["inserted"], 5)
        self.assertEqual(desk("--import", batch)["duplicates"], 5)
        self.assertEqual(desk("--id", "open", "--as-of", OPEN)["results"][0]["version"], 1)
        history = desk("--export-history")
        path = self.write("history.json", history)
        self.assertNotIn("送样", path.read_text(encoding="utf-8"))
        payload = json.dumps(history["results"], sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(sha256(payload).hexdigest(), history["manifest"]["sha256"])
        self.assertEqual(study(path, "--as-of", OPEN)["samples"], [])
        self.assertEqual(study(path, "--as-of", NEXT)["pending_open"], [["open", 1]])
        report = study(path, "--as-of", END)
        self.assertEqual(report["history_sha256"], history["manifest"]["sha256"])
        self.assertEqual(report["missing"], ["absent"])
        self.assertEqual(report["missing_times"], [["gap", 1]])
        self.assertEqual(report["proxies"], [["coarse", 1]])
        self.assertEqual(report["coverage"], 2 / 5)
        self.assertEqual([(s["id"], s["version"], s["disputed"]) for s in report["samples"]],
                         [("open", 1, False), ("revised", 2, True)])
        self.assertEqual(report["samples"][1]["sha256"], history["results"][-1]["sha256"])

        frozen = study(path, "--freeze")
        self.assertEqual(report["input_lock"], frozen)
        self.assertNotIn("revised", json.dumps(frozen))
        lock = self.write("inputs.json", frozen)
        self.assertTrue(study(path, "--lock", lock, "--as-of", END)["lock_verified"])
        predictions = self.write("predictions.json", [dict(
            id="open", version=1, sha256=report["samples"][0]["sha256"],
            trained="2026-01-31T00:00:00Z", forecast=OPEN,
            outcome="2026-02-04T00:00:00Z", actual=2, baseline=0, augmented=1,
        )])
        study(path, "--forecasts", predictions, succeeds=False)
        study(path, "--freeze", "--forecasts", predictions, succeeds=False)
        scored = study(path, "--forecasts", predictions, "--lock", lock)
        self.assertEqual(scored["holdout"], dict(paired=1, unscored=1, mae_reduction=1))
        study(path, "--lock", self.write("null.json", None), succeeds=False)
        lock.write_text('{"market":"ambiguous",' + lock.read_text()[1:])
        study(path, "--lock", lock, succeeds=False)
        self.write("inputs.json", frozen)
        panel = json.loads(calendar.read_text())
        self.write("calendar.json", dict(panel, expected=["open"]))
        study(path, "--lock", lock, "--forecasts", predictions, succeeds=False)
        self.write("calendar.json", panel)

        query = self.write("query.json", desk("--history", "--query", "firstpass"))
        study(query, succeeds=False)
        preview = study(query, "--legacy-history")
        self.assertEqual(preview["legacy_samples"][-1]["version"], 1)
        self.assertNotIn("samples", preview)
        study(query, "--legacy-history", "--forecasts", self.write("empty.json", []), succeeds=False)
        study(query, "--legacy-history", "--freeze", succeeds=False)
        study(query, "--legacy-history", "--lock", lock, succeeds=False)
        tampered = deepcopy(history)
        tampered["results"].pop()
        study(self.write("truncated.json", tampered), succeeds=False)
        # An ambiguous JSON document must not be silently repaired by the parser.
        path.write_text('{"scope":"filtered",' + path.read_text(encoding="utf-8")[1:], encoding="utf-8")
        study(path, succeeds=False)
