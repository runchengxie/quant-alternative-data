import csv
from io import StringIO
from unittest import TestCase

from src.quant_alternative_data.evaluation import inventory, inventory_results as timing
from src.quant_alternative_data.paths import INVENTORY_RESULTS, ROOT


class InventoryResults(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = timing.load()
        cls.annual = inventory.load()
        cls.source = INVENTORY_RESULTS.read_text(encoding="utf8")

    def test_compare_all_five_series_and_keep_each_date(self):
        self.assertEqual((ROOT / "docs/inventory-results.mjs").read_text(encoding="utf8"),
                         timing.script(self.data))
        stats = timing.summary(self.data)
        self.assertEqual(stats["all"], dict(total=40, earlier=40, identical=40, earlierIdentical=40,
                                            minimum=8, median=47.5, maximum=64))
        self.assertEqual([s["median"] for s in stats["firms"].values()], [52.5, 47.5, 61, 15.5, 34])
        self.assertEqual(stats["changes"], 0)
        self.assertEqual(stats["outcomeChanges"], 0)
        self.assertEqual(stats["build"], dict(total=15, comparable=15, sales=11, joint=8, upper=8))
        self.assertEqual(stats["other"], dict(total=15, comparable=12, sales=5, joint=4, upper=7))
        for name, book in self.data.items():
            for i, r in enumerate(book["rows"]):
                annual = self.annual[name]["rows"][i]
                self.assertEqual(r["end"], annual["end"])
                self.assertNotEqual(r["url"], annual["url"])
                self.assertEqual("group" in r, 0 < i < 7)
                self.assertEqual("outcome" in r, r["phase"] == "paired")
                self.assertEqual(r.get("outcome"), r.get("releaseOutcome"))
                if r["phase"] == "paired":
                    self.assertEqual((r["group"], r["outcome"]), (annual["group"], annual["outcome"]))
        self.assertEqual(self.data["xiaomi"]["rows"][3]["dated"], "2022-03-22")

    def test_keep_unscored_changes_in_their_technical_groups(self):
        breaks = [(name, row["end"]) for name, book in self.data.items() for row in book["rows"]
                  if row["phase"] == "policy" and row["group"] != "both"]
        self.assertEqual(breaks, [("electron", "2021-03-31"), ("electron", "2022-03-31"),
                                  ("advantest", "2019-03-31")])

    def test_revised_stock_moves_its_own_and_following_changes_without_backfill(self):
        data = timing.review(StringIO(self.source.replace("135470", "200000", 1)), self.annual)
        year = data["nintendo"]["rows"][1]
        self.assertFalse(year["match"])
        self.assertEqual((year["group"], year["annualGroup"]), ("both", "neither"))
        self.assertEqual(timing.summary(data)["changes"], 1)
        data = timing.review(StringIO(self.source.replace("135470", "80000", 1)), self.annual)
        following = data["nintendo"]["rows"][2]
        self.assertTrue(following["match"])
        self.assertEqual((following["group"], following["annualGroup"]), ("both", "neither"))
        # An offset between categories survives even if the total still agrees.
        data = timing.review(StringIO(self.source.replace("220497,75504", "220498,75503")), self.annual)
        self.assertFalse(data["electron"]["rows"][0]["match"])
        self.assertEqual(timing.summary(data)["all"]["earlierIdentical"], 39)

    def test_bad_units_unsafe_urls_shifted_pages_and_missing_amounts_are_errors(self):
        for old, new in [("2018-04-26", "2018-03-31"), ("2018-04-26", "2018-04-27"),
                         ("2018-03-31", "2019-03-31"), ("JPY_m", "CNY_k"),
                         ("141795", ""), ("141795", "0"), ("1055682", "+1055682"),
                         ("220497,75504", "220497,"), (",,,9,7,1,", ",,,9,8,1,"),
                         ("www.nintendo.co.jp", "www.nintendo.co.jp.example.org"),
                         ("180426.pdf", "190425.pdf"), ("2018Q4.pdf", "2018Q4.pdf#page=2")]:
            self.assertIn(old, self.source)
            with self.subTest(old=old, new=new), self.assertRaises(ValueError):
                timing.review(StringIO(self.source.replace(old, new, 1)), self.annual)
        for raw in [self.source.rsplit("\n", 2)[0], self.source + self.source]:
            with self.assertRaises(ValueError):
                timing.review(StringIO(raw), self.annual)

    def test_future_release_changes_outcome_without_rewriting_assignment(self):
        data = timing.review(StringIO(self.source.replace("1308519", "1100000")), self.annual)
        signal = data["nintendo"]["rows"][1]
        self.assertEqual(signal["group"], signal["annualGroup"])
        self.assertEqual((signal["outcome"], signal["releaseOutcome"]), ("both", "neither"))
        self.assertGreater(timing.summary(data)["outcomeChanges"], 0)

    def test_java_comparison_includes_dates_scope_and_missing_outcomes(self):
        buf = StringIO()
        writer = csv.writer(buf)
        writer.writerow(["id", "end", *timing.OUTPUT])
        for name, book in self.data.items():
            for row in book["rows"]:
                writer.writerow([name, row["end"], *(str(row.get(k, "")).lower() for k in timing.OUTPUT)])
        inventory.verify(self.data, StringIO(buf.getvalue()), timing.OUTPUT)
        for old, new in [("2018-04-26", "2018-04-27"), ("policy,", "policy,both"), ("true", "false")]:
            with self.assertRaises(ValueError):
                inventory.verify(self.data, StringIO(buf.getvalue().replace(old, new, 1)), timing.OUTPUT)
