import unittest

from src.quant_alternative_data.evaluation.benchmarks.score import check_order, compare, matches, supplement


class BenchmarkTests(unittest.TestCase):
    def test_published_precision(self):
        self.assertTrue(matches(4958311750.30, "4958311800", "100"))
        self.assertFalse(matches(11033073, "11033073000", "1000"))
        self.assertFalse(matches("9867498772200.00", "986749877.22", ".01"))

    def test_identity(self):
        for rows in (["a"],["b","a"],["a","a"]):
            with self.assertRaises(ValueError):
                check_order([dict(sha256=k) for k in rows], ["a","b"])

    def test_missing_reference_is_not_a_success(self):
        result = compare([dict(sha256="a",value=2), dict(sha256="b",error="timeout")],
                         {"a":dict(status="needs_review"), "b":dict(status="candidate")})
        self.assertEqual(result["new_unverified"],1)
        self.assertEqual(result["error"],1)
        self.assertNotIn("same_cents",result)

    def test_unverified_supplement_requires_two_and_page(self):
        blank = dict(sha256="h")
        a = dict(blank, value=22.5)
        b = dict(blank, value="22.50", field="revenue", page=9)
        self.assertEqual(supplement(blank,a,b),"lead")
        self.assertEqual(supplement(a,a,b),"original")
        for bad in [dict(b, page=None),dict(b,value="22500"),dict(b,field="revenue_total")]:
            self.assertEqual(supplement(blank,a,bad),"review")
        with self.assertRaises(ValueError):
            supplement(blank,a,dict(b,sha256="new"))

    def test_split_and_page(self):
        from src.quant_alternative_data.evaluation.benchmarks.score import triage
        row = dict(sha256="h",value="25",page=1,field="revenue")
        inputs = dict(local=[row,dict(sha256="h")],ashare=[row,row],moqian=[row,row])
        self.assertEqual(triage(inputs,2,1), {"lead":1})
        self.assertEqual(triage(inputs,2), {"lead":1,"original":1})
