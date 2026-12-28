from collections import Counter
import csv
from io import StringIO
from unittest import TestCase

from src.quant_alternative_data.evaluation import inventory as study
from src.quant_alternative_data.paths import INVENTORY, INVENTORY_CHANGES, ROOT


class Inventory(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.load()
        cls.facts = INVENTORY.read_text(encoding="utf8")
        cls.notes = INVENTORY_CHANGES.read_text(encoding="utf8")

    def test_originals_end_at_2025_and_keep_each_usable_side(self):
        rows = [r for firm in self.data.values() for r in firm["rows"]]
        self.assertEqual(Counter(r["phase"] for r in rows), dict(first=5, paired=27, policy=3, pending=5))
        self.assertEqual(len({r["url"] for r in rows}), 40)
        self.assertEqual(sum("average" in r for r in rows), 33)
        for panel in self.data.values():
            years = panel["rows"]
            self.assertEqual([r["reportYear"] for r in years], list(range(2018, 2026)))
            self.assertNotIn("outcome", years[-1])
            self.assertNotIn("group", years[0])
            for prev, row in zip(years, years[1:]):
                self.assertLess(prev["published"], row["end"])
                if "average" in row:
                    self.assertAlmostEqual(row["average"], (prev["stock"] + row["stock"])/2 / row["cost"] * 365)
        self.assertEqual(self.data["xiaomi"]["rows"][0]["stock"], 29480685)
        self.assertEqual(self.data["xiaomi"]["rows"][-1]["document"], "2026042800527_c.pdf")
        self.assertEqual((ROOT / "docs/inventory-data.mjs").read_text(encoding="utf8"), study.script(self.data))

    def test_recognition_change_crosses_two_windows(self):
        before, after, later = self.data["electron"]["rows"][3:6]
        self.assertEqual([r["phase"] for r in [before, after, later]], ["policy", "policy", "paired"])
        self.assertNotIn("growth", before)
        self.assertNotIn("average", after)
        self.assertNotIn("average_up", later)
        self.assertEqual(after["stock"], 473844)
        self.assertEqual([round(r["days"], 1) for r in (before, after)], [181.7, 158.4])
        self.assertAlmostEqual(after["prior_basis_days"], 365*592434/1003899)
        self.assertAlmostEqual(after["prior_basis_margin"], 100*(1-1003899/1808747))
        self.assertNotIn("prior_basis_days", self.data["advantest"]["rows"][1])

    def test_different_sales_outcomes_and_five_overlapping_cases(self):
        a, b = self.data["advantest"]["rows"][5:7]
        self.assertEqual((a["group"], b["group"]), ("both", "both"))
        self.assertEqual([round(r["growth"], 2) for r in [a, b]], [-13.15, 60.27])
        self.assertEqual([round(r["margin_change"], 2) for r in [a, b]], [-6.39, 6.51])
        table = study.summary(self.data)
        self.assertEqual(table["both"], dict(count=15, outcomes=dict(neither=2, both=8, margin=2, sales=3),
                                             days_fell=8, all_three=5))
        self.assertEqual(table["exclude"], dict(none=[[8, 15], [4, 12]], nintendo=[[7, 13], [2, 8]],
                         electron=[[6, 12], [4, 11]], advantest=[[6, 11], [3, 11]],
                         lenovo=[[7, 11], [4, 10]], xiaomi=[[6, 13], [3, 8]], xiaomi2019=[[8, 15], [3, 11]]))
        self.assertEqual(table["comparable"], 21)
        self.assertEqual(table["changes"], [(n, y) for n in ("lenovo", "xiaomi") for y in (2023, 2024)])
        self.assertEqual(table["closing"], [[8, 13], [2, 8]])
        self.assertEqual(table["average"], [[7, 11], [3, 10]])

    def test_reject_edited_paths_units_headers_and_policy_notes(self):
        books = study.register()
        for old, new in [("29480685", "29480685,1"), ("652141", "652144"), ("29480685", "0"),
                         ("1055682", "1055683"), ("220497", ""), ("2018-03-31", "2017-03-31"),
                         ("2018%20AR.pdf", "2019_AR_E.pdf"), ("ir.mi.com", "ir.mi.com.invalid"),
                         ("ar2018.pdf", "ar2018.pdf#page=2"), ("id,end", "id,id")]:
            with self.subTest(old=old), self.assertRaises(ValueError):
                study.review(StringIO(self.facts.replace(old, new, 1)), StringIO(self.notes), books)
        for bad in [self.notes + self.notes, self.notes.replace("2019", "2020"), self.notes.replace("minor", "break"),
                    self.notes.replace("88084", ""), self.notes.replace("-2530", "2530"), self.notes.splitlines()[0]]:
            with self.assertRaises(ValueError):
                study.review(StringIO(self.facts), StringIO(bad), books)

    def test_java_output_must_match_each_unrounded_number_and_all_empty_cells(self):
        file = StringIO()
        writer = csv.writer(file)
        writer.writerow(["id", "end", *study.RESULTS])
        for name, panel in self.data.items():
            for r in panel["rows"]:
                writer.writerow([name, r["end"], *(str(r[k]).lower() if k in r else "" for k in study.RESULTS)])
        text = file.getvalue()
        study.verify(self.data, StringIO(text))
        for bad in [text.replace("false", "true", 1), text.replace("141795", "141796", 1),
                    text.replace("first", "paired", 1), text.replace(",,", ",0,", 1),
                    text.replace("79.36194", "NaN", 1), text + text, text.splitlines()[0]]:
            with self.assertRaises(ValueError):
                study.verify(self.data, StringIO(bad))
