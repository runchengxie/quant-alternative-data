import json
from dataclasses import asdict, replace
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import revenue_continuations as cc
from src.quant_alternative_data.evaluation import revenue_pages as pages, revenue_rows as rows
from tests.test_revenue_pairs import RECEIPT, TEXT, filing


class AlternateReadingTest(unittest.TestCase):
    def test_cli_has_the_completed_page_manifest_digest(self):
        from src.quant_alternative_data.paths import REVENUE_CONTINUATIONS
        pins = json.loads(REVENUE_CONTINUATIONS.read_bytes())
        self.assertRegex(pins.get("complete", ""), "^[a-f0-9]{64}$")

    def setUp(self):
        self.ref = RECEIPT | dict(pages="13")
        self.win = dict(sha256=self.ref["sha256"], first=12, last=13)
        self.cells = rows.independent([TEXT], 2025)
        self.java = {k: str(v) for k, v in asdict(self.cells).items()} | RECEIPT | dict(
            status="candidate", page="13", title_page="12", title_line="54",
            years_page="13", years_line="2", line="3")
        self.java.pop("pages")

    def test_physical_page_is_part_of_each_coordinate(self):
        self.assertEqual(rows.java_result(self.java, self.ref, window=self.win).prior, Decimal("-1146"))
        with self.assertRaises(ValueError):
            rows.java_result(self.java, self.ref)
        for change in (dict(title_page="11"), dict(years_page="14"), dict(page="14"),
                       dict(years_page="12", years_line="48"), dict(years_line="3"),
                       dict(line="0"), dict(title_line=""), dict(prior_step="0.03"),
                       dict(years_page=""), dict(years_page="013"), dict(title_page="13")):
            with self.subTest(change=change), self.assertRaises(ValueError):
                rows.java_result(self.java | change, self.ref, window=self.win)
        blocked = {k: "" for k in self.java} | dict(status="discontinuity",
                  sha256=self.ref["sha256"], layout_sha256=self.ref["layout_sha256"])
        self.assertIsNone(rows.java_result(blocked, self.ref, window=self.win))
        with self.assertRaises(ValueError):
            rows.java_result(blocked | dict(years_page="13"), self.ref, window=self.win)

    def test_agreement_ignores_line_numbers_but_needs_both_cells_and_units(self):
        a = self.cells
        self.assertEqual(cc.grade(a, replace(a, line=200), "ok"), "agree")
        for change in (dict(amount=a.amount + 1), dict(step=Decimal("1")), dict(currency="unit_only"),
                       dict(prior=a.prior + 1), dict(prior_step=Decimal("1")), dict(scale=3)):
            self.assertEqual(cc.grade(a, replace(a, **change), "ok"), "conflict")
        self.assertEqual(cc.grade(a, None, "timeout"), "timeout")
        self.assertEqual(cc.grade(None, a, "ok"), "pdfbox_only")
        self.assertEqual(cc.grade(a, None, "ok"), "java_only")
        self.assertEqual(cc.grade(None, None, "ok"), "neither")

    def test_hash_is_required_even_for_a_self_consistent_replacement(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / (self.win["sha256"] + ".json")
            dest.write_text(json.dumps(pages.record(self.win, "ok", TEXT)))
            expected = sha256(dest.read_bytes()).hexdigest()
            self.assertEqual(cc.checked_page(root, self.win, expected)["text"], TEXT)
            dest.write_text(json.dumps(pages.record(self.win, "ok", TEXT + "\n")))
            with self.assertRaises(ValueError):
                cc.checked_page(root, self.win, expected)

    def test_no_later_current_row_can_change_the_first_report_in_date_sensitivity(self):
        key = ("600000", "20241231")
        first = dict(ts_code="600000.SH", report_type="1", f_ann_date="20250428", revenue="1")
        day_conflict = first | dict(revenue="2")
        later = first | dict(f_ann_date="20260428", revenue="3")
        prior = later | dict(report_type="4")
        other = later | dict(ts_code="600000.SZ")
        earlier = first | dict(f_ann_date="20250122")
        undated = first | dict(f_ann_date="")
        original = [first, day_conflict, later, prior, other, earlier, undated]
        result = cc.by_day({key: original}, "600000.SH", [filing(2024), filing(2025)])
        self.assertEqual(result[key], [first, day_conflict, prior, other, earlier, undated])
        self.assertEqual(len(original), 7)
        self.assertEqual(cc.by_day({key: [later]}, "600000.SH", [filing(2024)])[key], [])

    def test_same_page_requires_original_agreement_as_well(self):
        self.assertFalse(cc.use("candidate", "java_only", "agree"))
        self.assertFalse(cc.use("candidate", "agree", "java_only"))
        self.assertFalse(cc.use("split_page", "neither", "conflict"))
        self.assertTrue(cc.use("split_page", "neither", "agree"))
        self.assertTrue(cc.use("candidate", "agree", "agree"))

    def test_first_review_kept_and_future_conflict_is_separate(self):
        from src.quant_alternative_data.evaluation import revenue_pairs as pairs
        master = dict(ts_code="600000.SH", list_date="20151119", delist_date="", fullname="示例股份有限公司")
        origin = dict(ts_code="600000.SH", end_date="20241231", f_ann_date="20250428",
                      report_type="1", revenue="2900.01")
        current = origin | dict(end_date="20251231", f_ann_date="20260428")
        later = origin | dict(f_ann_date="20260428", revenue="-1146.0")
        records = [origin, current, later, later | dict(report_type="4")]
        receipts = [RECEIPT, RECEIPT | dict(sha256="c" * 64)]
        docs = []
        readings = {}
        for year, record in zip((2024, 2025), receipts, strict=True):
            java = {k: str(v) for k, v in asdict(self.cells).items()} | record | dict(status="candidate")
            java.pop("pages")
            docs.append(filing(year) | dict(sha256=record["sha256"], java=java))
            readings[record["sha256"]] = self.cells
        data = dict(names=[], references=records, listings=[master], receipts=receipts)
        pair = pairs.classify(docs, list(readings.values()), master, [], cc.index_income(records))
        old = json.dumps(pair)
        result = cc.summarize({}, list(cc.evaluate(data, [pair], set(), readings)))
        self.assertEqual(json.dumps(pair), old)
        self.assertEqual(result["original"]["baseline"]["screened"], [0, 0, 0])
        self.assertEqual(result["original"]["checked"]["numeric"], [0, 0, 1])
        self.assertEqual(result["original"]["dated"]["screened"], [0, 0, 1])
        self.assertNotIn("600000", json.dumps(result))
        self.assertNotIn("2900", json.dumps(result))
        del readings[RECEIPT["sha256"]]
        result = cc.summarize({}, list(cc.evaluate(data, [pair], set(), readings)))
        self.assertEqual(result["original"]["baseline"]["numeric"], [0, 0, 1])
        self.assertEqual(result["original"]["checked"]["numeric"], [0, 0, 0])
        docs[0].update(outcome="neither", java={"status": "split_page"})
        missed = pairs.classify(docs, [], master, [], {})
        result = cc.summarize({}, list(cc.evaluate(data, [missed], {"600000"}, readings)))
        self.assertEqual(result["inspected"]["eligible"], 1)
        self.assertEqual(result["inspected"]["checked"]["numeric"], [0, 0, 0])
        readings[RECEIPT["sha256"]] = self.cells
        result = cc.summarize({}, list(cc.evaluate(data, [missed], set(), readings)))
        self.assertEqual(result["remaining"]["checked"]["numeric"], [0, 0, 1])
        self.assertEqual(result["inspected"]["eligible"], 0)
        self.assertEqual(result["original"]["eligible"], 0)
        self.assertEqual(missed["numeric"], "unreadable")
