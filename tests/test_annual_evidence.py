"""Reviewed report facts only. No downloads, outcomes, or historical receipt estimates."""
from collections import Counter
from copy import deepcopy
import json
import subprocess
import sys
from unittest import TestCase
from urllib.parse import urlsplit

from src.quant_alternative_data.evaluation import annual_evidence as evidence, inventory, inventory_mix
from src.quant_alternative_data.paths import ROOT


class AnnualEvidence(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.books = inventory.load()
        cls.details = inventory_mix.load()
        cls.packet = evidence.batch(cls.books, cls.details)
        cls.claims = {c["id"]: c for c in cls.packet["claims"]}

    def test_command_is_reproducible_and_keeps_unobserved_summaries_out_of_replay(self):
        command = [sys.executable, "-B", "-m", "src.quant_alternative_data", "annual-evidence"]
        output = subprocess.check_output(command, cwd=ROOT)
        self.assertEqual(json.loads(output), self.packet)
        self.assertEqual(self.packet["schema"], "company-events.v1")
        self.assertEqual(len(self.packet["claims"]), len(self.claims))
        self.assertEqual(Counter(row["kind"] for row in self.claims.values()),
                         {"inventory_balance": 40, "orders_backlog": 5, "orders_omitted": 3})
        self.assertEqual(len({row["evidence"][0]["source"] for row in self.claims.values()}), 40)
        for row in self.claims.values():
            self.assertEqual(row["version"], 1)
            self.assertIsNone(row["effective"])
            proof, = row["evidence"]
            self.assertEqual((proof["medium"], proof["stance"]), ("summary", "support"))
            self.assertEqual(proof["publication_precision"], "unknown")
            self.assertIsNone(proof["published"])
            self.assertIsNone(proof["first_seen"])
            self.assertNotIn("source_sha256", proof)
            self.assertEqual(proof["quote"], row["assertion"])
            self.assertIn(proof["quote"], proof["excerpt"])
            self.assertEqual(urlsplit(proof["source"]).scheme, "https")
            self.assertEqual(set(proof["fields"]), {f for f in (
                "issuer", "product", "kind", "assertion", "event", "unit") if row[f] is not None})
        self.assertNotIn(str(ROOT), output.decode())

    def test_balance_uses_the_exact_issuer_copy_unit_and_fiscal_close(self):
        for name, book in self.books.items():
            issuer = book["market"] + "." + book["ticker"]
            for annual in book["rows"]:
                end = annual["end"]
                row = self.claims[f"annual.{issuer}.{end}.inventory"]
                self.assertEqual((row["issuer"], row["unit"]), (issuer, book["unit"]))
                self.assertEqual(row["event"], dict(start=end, end=end, precision="day"))
                self.assertIn(str(annual["stock"]), row["assertion"])
                self.assertIn(annual["published"], row["note"])
                proof, = row["evidence"]
                self.assertEqual(proof["location"], f"PDF p. {annual['inventoryPage']}")
                self.assertEqual(proof["source"], annual["url"])
                if "document" in annual:
                    self.assertIn(annual["document"], row["note"])
                    self.assertNotIn(annual["document"], proof["source"])
                if name == "electron":
                    for n in annual["components"].values():
                        self.assertIn(str(n), proof["excerpt"])
                if "note" in annual:
                    self.assertIn(str(annual["note"]["page"]), row["note"])
        self.assertEqual(sum(r["issuer"] == "HK.00992" for r in self.claims.values()), 8)

    def test_omitted_orders_have_no_amount_or_unit_and_still_have_a_citation(self):
        for source in self.details["advantest"]["rows"]:
            row = self.claims[f"annual.JP.6857.{source['end']}.orders"]
            self.assertEqual(row["evidence"][0]["location"], f"PDF p. {source['orders_page']}")
            self.assertIsNone(row["event"])
            if source["end"] > "2022-03-31":
                self.assertEqual(row["kind"], "orders_omitted")
                self.assertIsNone(row["unit"])
                self.assertNotRegex(row["assertion"].replace(source["end"], ""), r"\d")
            else:
                self.assertEqual((row["kind"], row["unit"]), ("orders_backlog", "JPY_m"))
                for field in ("orders", "backlog"):
                    self.assertIn(str(source[field]), row["assertion"])

    def test_outcomes_and_other_notes_cannot_change_the_export(self):
        books, details = deepcopy(self.books), deepcopy(self.details)
        for data in (books, details):
            for firm in data.values():
                for row in firm["rows"]:
                    row.update(outcome="unavailable", group="future group", growth="later")
        self.assertEqual(evidence.batch(books, details), self.packet)

    def test_broken_links_and_incomplete_pairs_stop_the_whole_exchange(self):
        for change in (
            lambda d: d["advantest"]["rows"][0].pop("orders"),
            lambda d: d["advantest"]["rows"][0].pop("backlog"),
            lambda d: d["advantest"]["rows"][-1].update(orders=0, backlog=0),
            lambda d: d["advantest"]["rows"][2].update(orders_page=0),
            lambda d: d["nintendo"]["rows"].pop(),
            lambda d: d["electron"]["rows"].reverse(),
            lambda d: d["lenovo"].update(ticker="992"),
            lambda d: d["xiaomi"]["rows"][0].update(total=1),
        ):
            data = deepcopy(self.details)
            change(data)
            with self.assertRaises(ValueError):
                evidence.batch(self.books, data)
