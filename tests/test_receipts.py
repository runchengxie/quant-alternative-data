import unittest
from unittest.mock import patch

from src.quant_alternative_data.evaluation import receipts
from src.quant_alternative_data.evaluation.windows import reorder


TABLE = "单位：元 币种：人民币\n主要会计数据 2024年 2023年 本期比上年同期增减(%)\n营业收入 1,100.00 1,000.00 10.00 900.00"


def record(year, amount, previous):
    return dict(code="000001", year=year, revenue=amount, prior=previous, status="candidate",
                growth_pct="10.00", source="example#page=2", sha256="a")


class RevenueTests(unittest.TestCase):
    def test_page_precision_and_unit(self):
        self.assertEqual(receipts.revenue("\f"+TABLE, 2024)["page"], 2)
        self.assertEqual(receipts.revenue(TABLE.replace("单位：元","单位：千元"), 2024)["revenue"],
                         "1100000.00")
        direct = "主要会计数据 2024年 2023年\n营业收入（元） 110.00 100.00 10.00%"
        self.assertEqual(receipts.revenue(direct, 2024)["growth_pct"], "10.00")

    def test_ambiguous_missing_and_wrong(self):
        for table in [TABLE+"\f"+TABLE, TABLE.replace("人民币","美元"), TABLE.replace("10.00 ", "20.00 "),
                      TABLE.replace("(%)",""), TABLE.replace("2023年","2022年"),
                      TABLE.replace("2023年", "2023年 调整前"), TABLE.replace("单位：元","")]:
            self.assertIsNone(receipts.revenue(table, 2024))

    def test_citations_and_gap(self):
        question = "000001 2023至2024年营收如何变化？"
        a, b = record(2023,"100","90"), record(2024,"110","100")
        self.assertEqual(receipts.answer([a,b],question)["change_pct"], "10.00")
        for rows in [[a], [a,b,b], [a, b | {"prior":"98"}]]:
            self.assertNotIn("change_pct", receipts.answer(rows,question))
        self.assertIsNone(receipts.answer([a,b | {"prior":"98"}],question)["years"][1]["growth_pct"])
        with patch.object(receipts, "frozen_sample", return_value={"000001"}):
            self.assertEqual(receipts.answer([a,b], question)["status"], "insufficient_evidence")

    def test_proposal(self):
        def entry(i):
            return dict(code=f"{i:06d}", year=2024, announcement_id=str(i),
                        adjunct_path=f"finalpage/2025-01-01/{i}.PDF")
        a,b,c = map(entry, [1,2,3])
        edits = [(("000002",2024), ("000003",2024))]
        records = {("000003",2024):c}
        self.assertEqual(reorder([a,b], edits, records, 1, set(), set()), [a,c,b])
        for locked, ids, excluded in [(2,set(),set()), (1,{"3"},set()), (1,set(),{"000003"})]:
            with self.assertRaises(ValueError):
                reorder([a,b], edits, records, locked, ids, excluded)

    def test_summary(self):
        a = record(2023, "100", "90") | dict(page=2, url="https://example.org/2.pdf")
        b = record(2024, "110", "99") | dict(page=2, url="https://example.org/3.pdf")
        profile = dict(code="000001", year=2023, id="2", result="parsed", unit="元",
                       revenue="100", previous_revenue="90", page="2")
        result = receipts.summarize([a,b], [profile])
        self.assertEqual(result["same_page_and_amounts"], 1)
        self.assertEqual(result["prior_conflicts"], 1)
        with self.assertRaises(ValueError):
            receipts.summarize([a,a], [])
