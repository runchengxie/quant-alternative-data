from decimal import Decimal
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import business_reference as ref


class BusinessReferenceTest(unittest.TestCase):
    def test_date_and_instrument_matched_jointly(self):
        key = ("600000.SH", "20241231", "20250428")
        docs = [{"year":"2024", "url":"https://static.cninfo.com.cn/finalpage/2025-04-28/391.PDF"}]
        values = [(Decimal("100.00"), Decimal(".01")), (Decimal("50"), Decimal("1")),
                  (Decimal("120.10"), Decimal(".01"))]
        sales = ("100.00", "50.49")
        assets = ("120.10",)
        def check(a,b):
            return ref.matched("600000.SH", docs[0], values, (a,b))
        self.assertTrue(check({key:[sales]}, {key:[assets]}))
        self.assertTrue(check({key:[sales], ("600000.SH","20241231","20250429"):[("11","22")]}, {key:[assets]}))
        self.assertFalse(check({key:[sales, ("90", "50.49")]}, {key:[assets]}))
        self.assertFalse(check({key:[sales, ("100.00", "49.90")]}, {key:[assets]}))
        self.assertFalse(check({key:[sales]}, {key:[(None,)]}))
        self.assertFalse(check({key:[("100", "50.50")]}, {key:[assets]}))
        for bad in [("600000.SZ","20241231","20250428"),("600000.SH","20241231","20250429"),
                    ("600000.SH","20251231","20250428")]:
            self.assertFalse(check({bad:[sales]}, {key:[assets]}))
            self.assertFalse(check({key:[sales]}, {bad:[assets]}))

    def test_file_list_is_bounded_and_checks_even_empty_partitions(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            path = root / "sample.parquet"
            path.write_bytes(b"test")
            m = root / "inventory.json"
            entry = {"sha256":sha256(b"test").hexdigest(), "rows":1}
            def check(name, data):
                m.write_text(json.dumps({"income":{name:data}, "balancesheet":{name:data}, "sector":{name:data}}))
                return ref.files(root, m, sha256(m.read_bytes()).hexdigest())
            for bad in ("../sample.parquet", str(path), "missing"):
                with self.assertRaises(ValueError):
                    check(bad, entry)
            path.write_bytes(b"changed")
            for n in (0,1):
                with self.assertRaises(ValueError):
                    check(path.name, entry | dict(rows=n))

    def test_only_the_matched_industry_and_original_filing_at_issue(self):
        import duckdb
        with TemporaryDirectory() as tmp, duckdb.connect(":memory:") as db:
            inputs = {}
            def parquet(name, sql):
                path = str(Path(tmp)/f"{name}.parquet")
                db.execute("copy ("+sql+") to ? (format parquet)", [path])
                inputs[name] = [path]
            parquet("sector", """select * from (values
                ('600000.SH','sw2021_l3','A','20240531','20250531'),
                ('600000.SH','sw2021_l3','B','20250531',''),
                ('600000.SH','sw2021_l3','C','20250601',''),
                ('000001.SZ','sw2021_l3','C','20240331',''),
                ('000002.SZ','sw2021_l3','D','20210101',''),
                ('000002.SZ','sw2021_l3','E','20240531','')
                ) as s(symbol,industry_system,industry_code,effective_date,end_date)""")
            source = """ from (values
                ('600000.SH','20241231','20250428','1','1'),
                ('600000.SH','20241231','20250429','1','1'),
                ('600000.SH','20241231','20250428','4','1'),
                ('600000.SH','20241231','20250428','1','2'),
                ('000001.SZ','20241231','20250428','1','1')
                ) as a(ts_code,end_date,f_ann_date,report_type,comp_type)"""
            parquet("income", "select *,100 as revenue,50 as oper_cost"+source)
            parquet("balancesheet", "select *,200 as total_assets"+source)
            group, (sales, assets) = ref.query(db, inputs, {"600000.SH","000002.SZ"})
            self.assertEqual(group, {"600000.SH":"B"})
            key = ("600000.SH","20241231","20250428")
            self.assertEqual(sales[key], [(100,50)])
            self.assertEqual(assets[key], [(200,)])
            self.assertEqual(len(sales), 2)
