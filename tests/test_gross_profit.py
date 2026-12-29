from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import gross_profit as gp, business_pages as bp
from tests.test_business_rows import NOTE, INCOME, ASSETS

KEY = "1"*64
ISSUER = {"evidence":{"glossary":{"CNY":[2,3]}}}
DOC = dict(sha256=KEY, year="2025", url="https://static.cninfo.com.cn/finalpage/2026-04-27/123.PDF", issuer=ISSUER)
JAVA = dict(zip(bp.COLUMNS[-12:], ("880.00","730.00","1500.00","1296.00","120.00","110.00","-100.00","10.00",
                                  "1000.00","840.00","1400.00","1306.00"), strict=True),
            currency="unit_only",status="candidate")
ASSET = dict(status="candidate", scale="0", amount="2000.00", step="0.01")

def read(note=JAVA, doc=DOC, capital=ASSETS, income=INCOME, detail=NOTE):
    return gp.reading(doc, note, ASSET, detail, income, capital)


class GrossProfitTest(unittest.TestCase):
    def test_all_twelve_cells_need_both_value_and_precision(self):
        result = read()
        self.assertTrue(result.currency)
        self.assertEqual(result.accounts, gp.signal.Accounts(15000,1000,200000))
        self.assertEqual(result.prior,(150000,129600,-10000,1000))
        for label in bp.COLUMNS[-12:]:
            for money in ("234.56", JAVA[label].removesuffix("0")):
                with self.subTest(label=label, money=money):
                    self.assertEqual(read(JAVA | {label:money}).status,"note_conflict")
        self.assertEqual(read(capital=ASSETS.replace("2000.00","2100.00")).status,"assets_conflict")
        self.assertEqual(read(income=INCOME.replace("840.00","843.00")).status,"income_conflict")
        self.assertEqual(read(income="").status,"income_missing")
        self.assertEqual(read(detail="").status,"note_missing")
        self.assertEqual(read(capital="").status,"assets_missing")

    def test_currency_requires_positive_evidence_for_every_table(self):
        self.assertFalse(read(doc=DOC | dict(issuer={"evidence":{}})).currency)
        self.assertFalse(read(doc=DOC | dict(issuer={"evidence":{"glossary":{"CNY":[], "HKD":[]}}})).currency)
        self.assertEqual(read(JAVA | dict(currency="CNY")).status,"note_conflict")

    def test_receipts_and_reference_cannot_rescue_an_undated_or_renamed_issuer(self):
        earlier = DOC | dict(year="2024", url="https://static.cninfo.com.cn/finalpage/2025-05-31/145.PDF")
        pair = dict(documents=[earlier, DOC],identity="registration",listed=True,renamed=False,
                    capture=["retrieved","retrieved"])
        a = read()
        self.assertEqual(gp.limit(pair, [a,a]),"included")
        for reason,change in [("identity",dict(identity="master_differs")),("listing",dict(listed=False)),
                              ("listing",dict(renamed=True))]:
            self.assertEqual(gp.limit(pair | change,[a,a]),reason)
        self.assertEqual(gp.limit(pair, [a,replace(a,currency=False)]),"currency")
        self.assertEqual(gp.limit(pair, [a,gp.Read("header")]),"java")
        self.assertEqual(gp.limit(pair, [a,gp.Read("assets_missing")]),"confirmation")
        self.assertEqual(gp.limit(pair, [a,gp.Read("assets_unavailable")]),"assets")
        self.assertTrue(gp.strict(pair,True))
        self.assertFalse(gp.strict(pair,False))
        self.assertFalse(gp.strict(pair | dict(capture=["retrieved","seen_only"]),True))
        self.assertFalse(gp.strict(pair | dict(identity="name_only"),True))
        for day in ("2025-06-01","2026-01-01","2024-06-01"):
            pair["documents"][0] = earlier | dict(url=f"https://static.cninfo.com.cn/finalpage/{day}/1.PDF")
            self.assertEqual(gp.limit(pair,[a,a]),"dates")

    def test_alternate_windows_cannot_hide_missing_documents_or_extra_rows(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder/"complete.json"
            path.write_text(json.dumps({KEY:"abc"}))
            proof = bp.digest(path)
            self.assertEqual(gp.manifest(folder,proof,{KEY}),{KEY:"abc"})
            with self.assertRaises(ValueError):
                gp.manifest(folder,proof,{"2"*64})
            path.write_text(json.dumps({KEY:"def"}))
            with self.assertRaises(ValueError):
                gp.manifest(folder,proof,{KEY})

    def test_later_comparative_is_only_used_in_the_unchanged_subset(self):
        earlier = DOC | dict(year="2024", sha256="2"*64, url="https://static.cninfo.com.cn/finalpage/2025-05-31/148.PDF")
        pair = dict(code="600000", documents=[earlier,DOC], identity="registration", listed=True,
                    renamed=False, capture=["retrieved","retrieved"])
        security = "600000.SH"
        keys = [(security,"20241231","20250531"), (security,"20251231","20260427")]
        refs = ({k:[("1000","840")] for k in keys}, {k:[("2000",)] for k in keys})
        readings = {earlier["sha256"]:read(), KEY:read()}

        def run(record, rows, indexes=refs):
            output = list(gp.evaluate([record],rows,{"600000":security},{security:"private"},indexes))
            return gp.summarize(rows,output)

        raw = run(pair, readings)
        self.assertEqual(raw["exclusions"]["included"],1)
        self.assertEqual(raw["estimates"]["total"], raw["estimates"]["strict"])
        self.assertIsNone(raw["estimates"]["unchanged"])
        self.assertNotIn("private",json.dumps(raw))
        self.assertNotIn(pair["code"],json.dumps(raw))
        updated = readings | {KEY: replace(read(),prior=read().now)}
        edited = run(pair,updated)
        self.assertEqual(edited["estimates"]["unchanged"],raw["estimates"]["total"])
        self.assertEqual(edited["estimates"]["total"],raw["estimates"]["total"])
        unknown = run(pair,readings,({},{}))
        self.assertIsNone(unknown["estimates"]["strict"])
        self.assertEqual(unknown["estimates"]["total"],raw["estimates"]["total"])
        denied = run(pair | dict(renamed=True),readings)
        self.assertEqual(denied["exclusions"]["listing"],1)
        self.assertEqual(sum(denied["checks"].values()),0)
        self.assertIsNone(denied["estimates"]["total"])
        for docs in ([DOC,earlier],[DOC]):
            with self.assertRaises(ValueError):
                run(pair | dict(documents=docs), readings)

    def test_missing_asset_or_zero_denominator_never_becomes_zero_profit(self):
        self.assertEqual(read(capital=None).status, "assets_unavailable")
        asset = ASSET | dict(amount="0.00")
        result = gp.reading(DOC, JAVA, asset, NOTE, INCOME, ASSETS.replace("2000.00", "0.00"))
        self.assertEqual(result.status, "assets_nonpositive")
        self.assertIsNone(result.accounts)

    def test_independent_sql_from_the_printed_amounts_and_corruption(self):
        from dataclasses import asdict
        import duckdb
        from tests.check_gross_profit import audit
        evaluated, details = [], {}
        for i in range(50):
            a = gp.signal.Accounts(i+1, 10 - 2*i, 100)
            b = gp.signal.Accounts(i+1, 0, 100)
            item = gp.signal.Pair(a, b, str(i//5), True, True)
            r = dict(status="included", documents=[i, i+50], code=str(i), observation=asdict(item),
                     registration=True, receipts=True, external=[True,True])
            evaluated.append((r,item))
            details[i] = dict(currency=True,status="confirmed",now=[i+1,0,10,2*i])
            details[i+50] = dict(currency=True,status="confirmed",now=[i+1,0,0,0],prior=details[i]["now"])
        reports = {k: gp.Read("confirmed") for k in details}
        summary = gp.summarize(reports,evaluated)
        def verify():
            with duckdb.connect(":memory:") as db:
                return audit(db,[r for r,_ in evaluated],summary,details)
        self.assertEqual(verify(),50)
        summary["estimates"]["total"]["gain"] += .00001
        with self.assertRaisesRegex(ValueError, "gain"):
            verify()
