import unittest

from src.quant_alternative_data.evaluation.income_check import classify, index_income, review_leads, summarize


class IncomeCheck(unittest.TestCase):
    doc = dict(code="000001", year="2021", url="https://example.org/finalpage/2022-04-22/a.pdf")

    def row(self, kind, value, **kwargs):
        return dict(dict(ts_code="000001.SZ", end_date="20211231", report_type=kind,
                         revenue=value, ann_date="20220421", f_ann_date="20220422",
                         update_flag="0"), **kwargs)

    def test_revisions_and_duplicate_rows(self):
        rows = [self.row("5", "100"), self.row("1", "101", update_flag="1"),
                self.row("4", "102"), self.row("1", "103")]
        index = index_income(rows * 2)
        self.assertEqual(classify(self.doc, "100", index), ("type5", ["conflicting_type1", "f_ann_date"]))
        self.assertEqual(classify(self.doc, "102", index)[0], "comparative_only")
        self.assertIn("updated_match", classify(self.doc, "101", index)[1])
        self.assertEqual(classify(self.doc, "103", index)[0], "type1")

    def test_no_automatic_substitution(self):
        index = index_income([self.row("1", "95", total_revenue="120")])
        self.assertEqual(classify(self.doc, "120", index), ("different", ["total_only"]))
        self.assertEqual(classify(self.doc, "100", index), ("different", []))
        self.assertEqual(classify(self.doc, "100", index, "10"), ("different", ["rounded"]))
        result = summarize([(self.doc, {}), (self.doc, dict(value="95", field="total_revenue"))], index)
        self.assertEqual(result["outcomes"], {"missing": 1, "other_field": 1})

    def test_scope(self):
        rows = [self.row("1", "", total_revenue="100"), self.row("6", "100"),
                self.row("1", "100", end_date="20210930")]
        self.assertEqual(classify(self.doc, "100", index_income(rows))[0], "no_revenue")
        rows.append(self.row("1", "100", ts_code="000001.SH"))
        self.assertEqual(classify(self.doc, "100", index_income(rows))[0], "ambiguous_security")

    def test_two_readers_can_agree_on_parent_revenue(self):
        index = index_income([self.row("1", "50000")])
        doc = dict(self.doc, sha256="abc")
        leads = [(doc, dict(value="410", page=94)), (doc, dict(value="50000", page=94))]
        self.assertEqual(list(review_leads(leads, index)),
                         [dict(sha256="abc", page=94, outcome="different", flags=[])])
