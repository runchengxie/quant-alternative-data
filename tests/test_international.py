import unittest

from src.quant_alternative_data.evaluation.international import load_table, hong_kong, measure


class InternationalTest(unittest.TestCase):
    def test_q4_is_a_stock_not_an_annual_flow(self):
        r = {"SimFinId": "1", "Fiscal Period": "Q4", "Report Date": "2022-12-31",
             "Fiscal Year": "2022", "Currency": "USD", "Publish Date": "2023-01-30",
             "Restated Date": "2023-05-31", "Total Assets": "77"}
        name = "us-balance-annual-full.csv"
        self.assertEqual(load_table(name, [r], True), {("1", 2022): (77,)})
        self.assertEqual(load_table(name, [r, r], False), {})
        self.assertEqual(load_table("us-cashflow-annual-full.csv", [r], False), {})
        self.assertEqual(load_table("us-income-annual-full.csv", [r], True), {})
        for change in ("2023-06-01", "", "2022-12-01"):
            late = dict(r, **{"Restated Date": change})
            self.assertEqual(load_table(name, [late], True), {})
            self.assertTrue(load_table(name, [late], False))

    def test_hong_kong_is_a_case_not_a_portfolio(self):
        sample = hong_kong()
        self.assertAlmostEqual(sample["00700"][1]["quality"], (303052-229801)/2038986)
        self.assertAlmostEqual(sample["00981"][0]["roa"], 729993/49161248)
        self.assertNotIn("partial", measure([{"industry": "one"}]*4))
