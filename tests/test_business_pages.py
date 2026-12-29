import unittest
from src.quant_alternative_data.evaluation import business_pages as bp


class BusinessPagesTest(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 64
        self.doc = dict(sha256=self.sha, pages="112", layout_sha256="b" * 64)
        self.row = dict(sha256=self.sha, layout_sha256="b" * 64, status="candidate",
                        scope_page="20", scope_line="12", note_page="75", title_line="39",
                        main_page="75", main_line="46", other_page="76", other_line="3",
                        total_page="76", total_line="4", currency="unit_only", cost_page="17", cost_line="2")
        self.sales = dict(status="candidate", heading_page="16", page="16", columns="2", line="32", scale="0")
        self.assets = self.sales | dict(heading_page="13", page="14")

    def test_the_same_issuer_cannot_enter_both_sets(self):
        parts = [bp.phase(f"{i:06d}") for i in range(500)]
        self.assertEqual(set(parts), {"development", "evaluation"})
        self.assertEqual(parts, [bp.phase(f"{i:06d}") for i in range(500)])
        for bad in ("1", "ABCDEF", "000999.SZ", "000999 ", ""):
            with self.assertRaises(ValueError):
                bp.phase(bad)

    def test_use_only_the_selected_windows_and_reuse_completed_income_pages(self):
        windows = bp.windows(self.row, self.doc, self.sales, self.assets)
        for key, first, last in (("notes", 75, 76), ("costs", 16, 17), ("assets", 13, 14)):
            self.assertEqual(windows[key], dict(sha256=self.sha, first=first, last=last))
        ordinary = self.row | dict(cost_page="16", cost_line="36")
        self.assertNotIn("costs", bp.windows(ordinary, self.doc, self.sales, self.assets))
        pending = self.assets | dict(status="period", heading_page="", page="")
        self.assertNotIn("assets", bp.windows(self.row, self.doc, self.sales, pending))
        for delta in (dict(cost_page="18"), dict(cost_page="16", cost_line="31"),
                      dict(scope_page="77"), dict(main_page="74"), dict(other_page="75", other_line="3"),
                      dict(total_page="77"), dict(total_line="0"), dict(currency="USD"),
                      dict(sha256="z"), dict(layout_sha256="z")):
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                bp.windows(self.row | delta, self.doc, self.sales, self.assets)
