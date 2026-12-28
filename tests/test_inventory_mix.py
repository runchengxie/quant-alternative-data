from io import StringIO
from unittest import TestCase

from src.quant_alternative_data.evaluation import inventory, inventory_mix as mix
from src.quant_alternative_data.paths import ADVANTEST_ORDERS, INVENTORY_NOTES, ROOT


class InventoryMix(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = mix.load()
        cls.original = inventory.load()

    def test_originals_must_reconcile_without_imputing_missing_amounts(self):
        self.assertEqual((ROOT / "docs/inventory-notes.mjs").read_text(encoding="utf8"), mix.script(self.data))
        for name, info in self.data.items():
            for i, row in enumerate(info["rows"]):
                ref = self.original[name]["rows"][i]
                self.assertEqual(row["end"], ref["end"])
                self.assertEqual(row["inputs"] + row["finished"] + row["rest"] + row["rounding"], ref["stock"])
                self.assertIn(row["rounding"], (0, 1, 2) if name == "nintendo" else (0,))
                self.assertEqual("outcome" in row, ref["phase"] == "paired")
                self.assertEqual("delta_total" in row, i > 0 and not inventory.broke(ref))
                if "delta_total" in row:
                    self.assertEqual(row["delta_total"], sum(row["delta_" + key]
                                     for key in ("finished", "inputs", "rest", "rounding")))
                if name == "lenovo":
                    self.assertNotIn("work", row)
                    self.assertNotIn("materials", row)
                if name == "electron":
                    self.assertEqual(row["page"], ref["inventoryPage"])
        self.assertNotIn("charge", self.data["lenovo"]["rows"][1])
        self.assertNotIn("transfer", self.data["xiaomi"]["rows"][3])
        self.assertEqual(self.data["xiaomi"]["rows"][4]["dated"], "2023-03-24")

    def test_screen_changes_the_examples(self):
        table = mix.summary(self.data)
        self.assertEqual([list(row.values()) for row in table.values()], [
            [[4, 4], [4, 11], [0, 0]], [[4, 4], [4, 9], [0, 0]], [[3, 3], [4, 8], [0, 0]], [[4, 6], [6, 13], [0, 0]]])
        late = [(name, r["end"]) for name, group in self.data.items() for r in group["rows"]
                if r.get("group") == "amount" and r["larger"] == "finished"]
        self.assertEqual(late, [("electron", "2019-03-31"), ("xiaomi", "2021-12-31")])

    def test_sales_and_orders_are_distinct(self):
        series = self.data["advantest"]["rows"]
        self.assertEqual([r["orders"] for r in series[:5]], [247778, 275178, 287840, 330611, 700316])
        self.assertTrue(all("orders" not in r and "backlog" not in r for r in series[5:]))
        self.assertEqual([r["systems"] for r in series[-3:]], [404252, 331542, 598128])
        self.assertEqual([r["charge"] for r in series[-3:]], [6344, 7347, 17712])

    def test_keep_allowance_and_transfers_separate(self):
        s = self.data["xiaomi"]["rows"]
        self.assertEqual([s[i]["rest"] for i in (4, 5, 6)], [1596180, 2270172, 1903952])
        self.assertEqual([r["allowance"] for r in s[-2:]], [2476129, 3002386])
        self.assertEqual(s[6]["transfer"], 5462849)
        self.assertEqual(s[6]["charge"] - s[6]["transfer"], 299733)

    def test_missing_orders_and_unbalanced_amounts_are_errors(self):
        notes = INVENTORY_NOTES.read_text(encoding="utf8")
        sales = ADVANTEST_ORDERS.read_text(encoding="utf8")
        for old, new in [("668142", ""), ("668142", "668143"), ("5655257", "5655256"), ("results,", "note,"), ("3857581", "3"),
                         ("face,", "note,"), ("1957057", "1957056"), ("7343118", "-7343118"),
                         ("700316", "0"), (",,,39,", ",1,1,39,"), ("598128", "598129")]:
            self.assertIn(old, notes + sales)
            with self.subTest(old=old), self.assertRaises(ValueError):
                mix.review(StringIO(notes.replace(old, new, 1)), StringIO(sales.replace(old, new, 1)), self.original)
