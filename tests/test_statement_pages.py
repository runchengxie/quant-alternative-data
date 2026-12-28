import csv
from decimal import Decimal
import io
import unittest

from src.quant_alternative_data.evaluation import statement_pages as pages

ID = "7" * 64
DOC = {"sha256": ID, "year": "2024", "group": "both", "code": "000100"}
KEY = (ID, "ocf_net")
ENTRY = [ID, "2024", "ocf_net", "row", "consolidated", "1", "1", "2", "CNY", "6", "-237"]
CHECKED = [ID, "2024", "ocf_net", "consolidated", "-237000000", "1000000"]


def csv_data(header, *lines):
    text = io.StringIO()
    csv.writer(text).writerows((header, *lines))
    return text.getvalue().encode("utf-8")


class ReadingAudit(unittest.TestCase):
    def verify(self, raw=ENTRY, checked=CHECKED, eligible=None):
        expected = {KEY: (DOC, "row", 2)} if eligible is None else eligible

        def compare(doc, key, amount, step):
            self.assertEqual(doc, DOC)
            self.assertEqual(key, "ocf_net")
            self.assertIsInstance(amount, Decimal)
            return "same" if amount == -237000000 and step == 1000000 else "different_amount"

        return pages.reconcile(csv_data(pages.HEADER, raw), csv_data(pages.AUDIT, checked), expected, compare)

    def test_signed_units_and_precision_from_printed_figure(self):
        self.assertEqual(self.verify()["fields"]["ocf_net"], {"same": 1})
        for raw, checked in [
            (["0", "12.30"], ["12.30","0.01"]),
            (["3", "12.30"], ["12300","10"]),
            (["4", "0.0"], ["0","1000"]),
            (["0", "-0.00"], ["0.00","0.01"]),
            (["6", "-1"], ["-1000000","1000000"])
        ]:
            with self.subTest(raw=raw):
                result = self.verify(ENTRY[:-2]+raw, CHECKED[:-2]+checked)
                self.assertEqual(result["fields"]["ocf_net"], {"different_amount": 1})

    def test_caption_and_unspecified_scope_never_emit_values(self):
        caption = ENTRY[:4] + ["caption"] + ENTRY[5:]
        scope = ENTRY[:4] + ["scope","1","","","","",""]
        for original in (scope, caption):
            label = original[4]
            output = self.verify(original, CHECKED[:3] + [label,"",""])
            self.assertEqual(output["fields"]["ocf_net"], {label: 1})
            with self.assertRaises(ValueError):
                self.verify(original, CHECKED[:3] + [label,"-237000000","1000000"])
        with self.assertRaises(ValueError):
            self.verify(scope[:-1]+["0"], CHECKED[:3]+["scope","",""])

    def test_no_missing_extra_or_repeated_fields(self):
        eligible = {KEY: (DOC, "row", 2)}
        raw, checked = csv_data(pages.HEADER, ENTRY), csv_data(pages.AUDIT, CHECKED)
        for data, audit in [(raw, csv_data(pages.AUDIT)), (csv_data(pages.HEADER), checked),
                            (csv_data(pages.HEADER, ENTRY, ENTRY), checked),
                            (raw, csv_data(pages.AUDIT, CHECKED, CHECKED)),
                            (raw, csv_data(pages.AUDIT, CHECKED+["x"])), (raw, raw)]:
            with self.assertRaises(ValueError):
                pages.reconcile(data, audit, eligible, lambda *args: "same")
        with self.assertRaises(ValueError):
            self.verify(eligible={})

    def test_reject_mistaken_receipt_and_altered_java_amount(self):
        for col, wrong in enumerate(["8"*64, "2025", "revenue", "candidate", "ok",
                                     "2", "0", "3", "HKD", "5", "-2.37E2"]):
            with self.subTest(col=col), self.assertRaises(ValueError):
                self.verify(ENTRY[:col]+[wrong]+ENTRY[col+1:])
        for col, wrong in enumerate(["1"*64, "2023", "net_profit", "scope", "237000000", "1"]):
            with self.subTest(java=col), self.assertRaises(ValueError):
                self.verify(checked=CHECKED[:col]+[wrong]+CHECKED[col+1:])

    def test_a_missing_label_never_replaces_a_number(self):
        def item(field, status):
            return DOC, field, {"status": status}, status
        rows = [item("revenue","row"), item("rd_expenses","row"), item("ocf_net","row"),
                item("net_profit","no_heading"), item("total_assets","different_amount")]
        visual = [(DOC, "net_profit", {}, "same")]
        result = pages.pending(rows, visual, {ID:2}, lambda d,f:f != "rd_expenses")
        self.assertEqual(result, {KEY:(DOC,"row",2)})

    def test_publication_uses_only_pinned_counts_and_no_receipt_details(self):
        counts = dict(zip(pages.FIELDS, (26, 5, 26, 24, 28), strict=True))
        example = {"documents": 28, "fields": {k: {"scope": n} for k, n in counts.items()},
                   "review": [{"sha256": ID, "site": "private"}]}
        result = pages.public_counts(example, pages.PUBLISHED, counts)
        self.assertNotIn("review", result)
        with self.assertRaises(ValueError):
            pages.public_counts(example, {k:v for k,v in pages.PUBLISHED.items() if k != "parts"}, counts)
        self.assertEqual(result["fields"]["ocf_net"], {"scope":28, "same":0, "caption":0})
        for name in pages.PUBLISHED:
            with self.subTest(name=name), self.assertRaises(ValueError):
                pages.public_counts(example, pages.PUBLISHED | {name: "wrong"}, counts)
        for row in [{"unknown":28}, {"same":27}, {"caption":-1, "same":29}, {"same":28.0}]:
            example["fields"]["ocf_net"] = row
            with self.assertRaises(ValueError):
                pages.public_counts(example, pages.PUBLISHED, counts)
