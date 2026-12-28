from datetime import date
from decimal import Decimal
from pathlib import Path
import tempfile
import unittest

from src.quant_alternative_data.evaluation import cash_inputs as inputs


class CashSources(unittest.TestCase):
    def test_first_filing_same_day_and_next_year_need_different_information(self):
        key = 2018, "600000.SH"
        member = dict(symbol=key[1], industry="A", three_month=0, twelve_month=None)
        reports = {
            "income":{key:("20190430",5)},
            "balancesheet":{key:("20190430",100),(2019,key[1]):("20200531",120)},
            "cashflow":{key:("20190430",10,10,-2,7,0), (2019,key[1]):("20200531",-3,None,None,None,None)},
        }
        def read():
            return inputs.china_row(2018,member,reports)

        row = read()
        self.assertEqual(row["stage"],"reported")
        self.assertEqual((row["ocf"],row["receivables"],row["payables"]), (10000,7000,0))
        self.assertEqual((row["next_ocf"],row["next_assets"]),(-3000,120000))
        self.assertEqual(row["three_month"],0)
        reports["balancesheet"][2019,key[1]]=("20200530",120)
        self.assertIsNone(read()["next_ocf"])
        self.assertEqual(read()["stage"],"reported")
        reports["cashflow"][key]=("20190430",10,10.01,-2,7,0)
        self.assertEqual(read()["stage"],"unbalanced")
        reports["cashflow"][key]=("20190430",10,None,-2,7,0)
        self.assertEqual(read()["stage"],"unbalanced")
        reports["income"][key]=("20190429",5)
        self.assertEqual(read()["stage"],"undated")
        reports["income"].clear()
        self.assertEqual(read()["stage"],"undated")

    def test_announcement_and_actual_dates_both_matter(self):
        def row(a="20190403",b="20190531",c="600000.SH"):
            return (c,"20181231",a,b,b,123)
        good=row()
        self.assertEqual(inputs.asof([good,row("20190601"),row(b="20181231"),row(c="600001.SH")],{"600001"}),
                         {(2018,"600000.SH"):("20190531",123)})
        self.assertFalse(inputs.asof([good,good],set()))

    def test_dover_2024_matches_the_cash_flow_statement(self):
        # SEC 0000029905-25-000006. Inventory, AR and AP increases, in dollars.
        row=inputs.effects({"inventory":"-4418000","receivables":"43894000","payables":"9076000"})
        self.assertEqual(row, (4418000000,-43894000000,9076000000))
        self.assertEqual(sum(row),-30400000000)
        self.assertEqual(inputs.effects({"inventory":"0","receivables":"","payables":"0"}),(0,None,0))
        self.assertEqual(inputs.milliunits(Decimal("-314.27")),-314270)
        self.assertIsNone(inputs.milliunits(None))
        for value in ["nan","inf","0.019",True]:
            with self.assertRaises(ValueError):
                inputs.milliunits(value)

    def test_signed_adjustments_require_same_original_in_both_extracts(self):
        keys=inputs.MATCH
        reports=[]
        for year in range(2015,2026):
            base={k:"x" for k in keys}
            reports.append(base|dict(cik="0000000009",year=str(year),status="original",audit="verified",
                                     sic="2810",accession=f"original-{year}",filed=f"{year+1}-04-01",
                                     assets="500",ocf="0",profit="0",inventory="",receivables="-2",payables="3"))
        tags=list(reversed(reports))
        sample=inputs.us_rows(reports,tags)
        self.assertEqual(len(sample),9)
        self.assertEqual(sample[-1]["next_ocf"],0)
        self.assertIsNone(sample[-1]["inventory"])
        self.assertEqual(sample[0]["receivables"],2000)
        changed = [r | {"profit":""} if r["year"]=="2024" else r for r in reports]
        r = inputs.us_rows(changed,tags)[-1]
        self.assertEqual(r["stage"],"incomplete")
        self.assertEqual(r["receivables"],2000)
        for bad in [tags[:-1],tags+[tags[0]], [tags[0]|{"accession":"amendment"}, *tags[1:]]]:
            with self.assertRaises(ValueError):
                inputs.us_rows(reports,bad)

    def test_sub_fen_adjustment_keeps_all_digits_without_filling_other_rows(self):
        key = (2023,"603682.SH")
        books = {
            "income":{key:("20240330",1)}, "balancesheet":{key:("20240330",50)},
            "cashflow":{key:("20240330",100,100,None,-84336646.703,5)}
        }
        row = inputs.china_row(2023,dict(symbol=key[1],industry="X",three_month=None,twelve_month=None),books)
        self.assertIsNone(row["inventory"])
        self.assertEqual(row["receivables"],-84336646703)
        self.assertEqual(row["payables"],5000)
        self.assertEqual(row["ocf"],100000)
        with self.assertRaises(ValueError):
            inputs.milliunits("0.0004", precision=3)

    def test_fingerprints_and_output_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"x"
            path.write_text("a")
            inputs.checked(path,inputs.digest(path))
            with self.assertRaises(ValueError):
                inputs.checked(path,"b"*64)
            with self.assertRaises(FileExistsError):
                inputs.private_dir(path)
            temp=Path(folder)/"code"
            (temp/".git").mkdir(parents=True)
            with self.assertRaises(ValueError):
                inputs.private_dir(temp/"data")
