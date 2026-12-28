import csv
from decimal import Decimal
from hashlib import sha256
import json
import unittest

from src.quant_alternative_data.paths import CASH_ACCOUNTS, RD_ANNUAL, ROOT


class PublicAccounts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with CASH_ACCOUNTS.open(encoding="utf-8", newline="") as f:
            cls.rows = list(csv.DictReader(f))

    def test_edition_reproduces_24_originals_and_20_annual_comparisons(self):
        with RD_ANNUAL.open(encoding="utf-8", newline="") as f:
            registry = {(r["id"], r["end"]): r for r in csv.DictReader(f)}
        keys = [(key, str(year)) for key in ("tagen", "nintendo", "lenovo", "txn") for year in range(2020, 2026)]
        self.assertEqual([(r["id"], r["end"][:4]) for r in self.rows], keys)
        self.assertEqual(sha256(CASH_ACCOUNTS.read_bytes()).hexdigest(),
                         "94cbf91208b6529b9335dfd7677eeffc359a6c80b4db3d740077778e0f7c8b9b")
        script = (ROOT/"docs/cash-accounts.mjs").read_text()
        public = json.loads(script.removeprefix("export const cashAccounts = ").removesuffix(";\n"))
        previous = {}
        for row, shown in zip(self.rows, public, strict=True):
            issuer = row["id"]
            if issuer in ("nintendo", "lenovo"):
                original = registry[issuer, row["end"]]
                self.assertEqual(original["published"], row["published"])
                self.assertEqual(original["unit"], row["unit"])
                if issuer == "nintendo":
                    self.assertEqual(original["document"], row["document"])
            self.assertEqual(shown["basis"], "net" if issuer in ("tagen", "txn") else "pretax")
            amounts = [Decimal(row[key]) for key in ("earnings", "inventory", "receivables", "payables", "ocf")]
            amounts.insert(4, amounts[-1] - sum(amounts[:-1]))
            values = [x * (100 if issuer == "tagen" else 1) for x in amounts]
            delta = ([v-w for v, w in zip(values, previous[issuer], strict=True)] if issuer in previous else None)
            expected = {k:row[k] for k in ("id", "end", "published", "unit", "basis", "document")}
            expected["pages"] = [int(row[k+"_page"]) for k in ("earnings", "changes", "cash")]
            self.assertEqual(shown, expected | {"amounts":values, "change":delta})
            for series in (shown["amounts"], shown["change"]):
                if series is not None:
                    self.assertTrue(all(type(v) is int and abs(v) < 2**53 for v in series))
                    self.assertEqual(sum(series[:-1]),series[-1])
            previous[issuer] = values

    def test_lenovo_uses_the_net_amount_after_interest_and_tax(self):
        # Six group cash flow statements in the underlying table, in thousands of USD.
        source = [(3006556,404691,391942),(4585995,309361,623861),(5122034,315570,729485),
                  (3934656,605144,528110),(3368939,744049,613899),(2312940,725686,487432)]
        self.assertEqual([net-interest-tax for net,interest,tax in source],
                         [int(row["ocf"]) for row in self.rows if row["id"]=="lenovo"])

    def test_tagen_comparative_is_not_the_original_2022_profit(self):
        original = self.rows[2]
        new_profit = Decimal("1972705371.15")  # FY2023 comparative, p. 162
        delta = new_profit - Decimal(original["earnings"])
        self.assertEqual(delta, Decimal("2039994.50"))  # FY2023 policy note, p. 122
        self.assertEqual(delta, Decimal("659963148.72") - Decimal("657923154.22"))
        self.assertEqual(Decimal(original["ocf"]), Decimal("-1454597306.94"))

    def test_tagen_printed_inflows_and_outflows_confirm_2024_cash(self):
        self.assertEqual(Decimal(self.rows[4]["ocf"]), Decimal("22096857473.11") - Decimal("20956619528.26"))
