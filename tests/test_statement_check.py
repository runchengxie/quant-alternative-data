import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.quant_alternative_data.evaluation.income_check import index_income
from src.quant_alternative_data.evaluation.statement_check import compare_field, load_indexes, FIELDS


class Statements(unittest.TestCase):
    doc = dict(code="000001", year="2022", url="https://example.org/finalpage/2023-04-01/a.pdf")
    row = dict(ts_code="000001.SZ", end_date="20221231", report_type="1",
               f_ann_date="20230401", ann_date="20230401", update_flag="1",
               n_income="-123", n_income_attr_p="-100", rd_exp="", n_cashflow_act="0")

    def test_scope_and_sign(self):
        index = index_income([self.row])
        field = FIELDS["net_profit"][1]
        self.assertEqual(compare_field(self.doc, dict(value="-100"), index, field)[0], "different")
        status, flags = compare_field(self.doc, dict(value="-123"), index, field)
        self.assertEqual(status, "type1")
        self.assertIn("no_page", flags)
        self.assertIn("f_ann_date", flags)

    def test_zero_and_missing(self):
        index = index_income([self.row])
        self.assertEqual(compare_field(self.doc, dict(value=0), index, "rd_exp")[0], "no_rd_exp")
        self.assertEqual(compare_field(self.doc, dict(value=0), index, "n_cashflow_act")[0], "type1")
        self.assertEqual(compare_field(self.doc, {}, index, "rd_exp")[0], "missing")
        self.assertEqual(compare_field(self.doc, dict(error="Timeout"), index, "rd_exp")[0], "reader_error")

    def test_incomplete_export(self):
        with TemporaryDirectory() as tmp:
            (Path(tmp)/"income.csv").write_text("ts_code,n_income\n")
            with self.assertRaises(ValueError):
                load_indexes(Path(tmp))
