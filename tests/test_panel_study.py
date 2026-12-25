import unittest

from src.quant_alternative_data.research.cn_rd.panel_study import summarize


class SummaryTests(unittest.TestCase):
    def test_zero_changes_and_incomplete_sample(self):
        rows = [dict(year=y, code=str(i), status="ok", similarity=0.6,
                     change_per_10000=dict(rd=i-1, inventory=0, supplier_concentration=-1))
                for y in [2024, 2025] for i in range(30)]
        self.assertEqual(summarize(rows)[2024]["rd"]["up"], 28)
        self.assertEqual(summarize(rows)[2025]["inventory"]["flat"], 30)
        rows[-1]["status"] = "blocked"
        with self.assertRaises(ValueError):
            summarize(rows)
