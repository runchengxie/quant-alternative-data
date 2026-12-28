from copy import deepcopy
import csv
from io import StringIO
from unittest import TestCase

from src.quant_alternative_data.evaluation import rd_annual as annual
from src.quant_alternative_data.paths import RD_ANNUAL, ROOT


class AnnualDisclosures(TestCase):
    def setUp(self):
        with RD_ANNUAL.open(encoding="utf8", newline="") as f:
            self.rows = list(csv.DictReader(f))
        self.reference = annual.reference()

    def test_fiscal_dates_without_earlier_listing_or_repeated_versions(self):
        result = annual.review(self.rows, self.reference)
        self.assertEqual(sum(len(r["rows"]) for r in result.values()), 64)
        self.assertEqual(result["netease"]["rows"][0]["end"], "2020-12-31")
        self.assertEqual(result["lenovo"]["rows"][-1]["published"], "2025-06-20")
        self.assertEqual(result["lenovo"]["rows"][-1]["end"], "2025-03-31")
        self.assertEqual(result["nintendo"]["rows"][-2]["published"], "2024-06-28")
        for panel in result.values():
            for i, r in enumerate(panel["rows"]):
                self.assertEqual(r["intensity"], r["rd"]/r["sales"])
                self.assertEqual(r["reportYear"], int(r["end"][:4]))
                self.assertEqual(i >= 2, "stock" in r)
                self.assertNotIn("price", r)
        bad = self.rows[0] | dict(id="netease")
        for rows in [self.rows[1:], self.rows+[self.rows[-1]], [bad]+self.rows[1:], self.rows[::-1]]:
            with self.assertRaises(ValueError):
                annual.review(rows, self.reference)

    def test_same_period_different_meanings(self):
        records = annual.review(self.rows, self.reference)["capcom"]["rows"]
        self.assertEqual([r["reportYear"] for r in records],list(range(2016,2026)))
        group = records[6]
        self.assertEqual((group["published"],group["rdPage"]),("2022-06-24",26))
        self.assertEqual((group["rd"],group["admin"],group["sales"]),(29862,1877,110054))
        self.assertTrue(all(r["basis"]=="investment" for r in records))
        self.assertNotIn("admin", records[7])
        self.assertAlmostEqual(group["stock"],(29862+.8*25375+.64*25843)/110054)
        self.assertNotIn("stock", self.reference["capcom"]["rows"][4])

    def test_only_current_filings_in_known_units(self):
        for key,change in [
            ("lenovo",dict(document="2025062000635_c.pdf")), ("xiaomi",dict(unit="CNY_m")),
            ("tencent",dict(published="2018-12-31")), ("netease",dict(published="2022-04-28")),
            ("netease",dict(document="../2021042802150.pdf")), ("lenovo",dict(end="2018-12-31")),
            ("nintendo",dict(published="2018-09-01")), ("nintendo",dict(published="20180629")),
            ("nintendo",dict(sales="1055681")), ("advantest",dict(rd="0")),
            ("capcom",dict(admin="")), ("capcom",dict(admin="99999")),
            ("advantest",dict(document="https://www.advantest.com:443/doc.pdf")),
            ("electron",dict(document="https://www.tel.co.jp/a/../yuho55q4.pdf")),
            ("electron",dict(document="https://www.tel.co.jp@invalid.example/yuho55q4.pdf")),
            ("nintendo",dict(document="https://www.nintendo.co.jp/ir/pdf/2019/security_q1903.pdf")),
            ("lenovo",dict(sales_page="0")), ("nintendo",dict(rd_page="")),("nintendo",dict(admin="0")),
        ]:
            rows = deepcopy(self.rows)
            next(r for r in rows if r["id"]==key).update(change)
            with self.subTest(key=key, change=change), self.assertRaises(ValueError):
                annual.review(rows,self.reference)

    def test_both_orders_and_boundary(self):
        def split(a,b,c,d):
            return annual.decompose({"sales":a,"rd":b},{"sales":c,"rd":d})
        self.assertEqual(split(100,10,90,11)["reason"], "sensitive")
        self.assertEqual(split(100,10,80,12)["reason"], "sensitive")
        self.assertEqual(split(100,8,60,7)["reason"], "sales")
        self.assertEqual(split(100,8,110,10)["reason"], "budget")
        self.assertEqual(split(100,8,110,8)["reason"], "flatOrLower")
        self.assertEqual(split(100,10,80,11)["reason"], "sales")
        self.assertEqual(split(100,10,80,13)["reason"], "sensitive")
        self.assertEqual(split(100,10,80,14)["reason"], "budget")
        for args in [(100,10,90,11),(100,0,100,11),(100,10,70,8)]:
            r=split(*args)
            for pair in ("budgetFirst","salesFirst"):
                self.assertAlmostEqual(sum(r[pair]),r["total"])

    def test_pages_match_annual_ledger(self):
        page=annual.script(annual.review(self.rows,self.reference))
        self.assertEqual((ROOT/"docs/rd-annual.mjs").read_text(),page)
        self.assertNotIn("hkexnews.hk",page)

    def test_audit_fails_on_blank_values_bad_order_wrong_driver_or_extra_rows(self):
        data = annual.review(self.rows, self.reference)
        output = StringIO()
        csv.writer(output).writerows([annual.AUDIT, *annual.audit_values(data)])
        lines = output.getvalue().splitlines()
        self.assertEqual(64, annual.verify(data, lines))
        for index, column, value in [(0, 0, "test"), (1, 3, "0"), (1, 2, "nan"), (4, 4, "inf"),
                                     (2, 6, "-1.2"), (3, 7, "4"), (3, 9, ""), (2, 10, "none")]:
            wrong = list(lines)
            fields = wrong[index].split(",")
            fields[column] = value
            wrong[index] = ",".join(fields)
            with self.assertRaises(ValueError):
                annual.verify(data, wrong)
        for bad in (lines[1:], lines[:-1], lines + lines[-1:], lines[:1] + lines[:0:-1]):
            with self.assertRaises(ValueError):
                annual.verify(data, bad)
