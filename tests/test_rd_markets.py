from copy import deepcopy
import csv
import json
from unittest import TestCase

from src.quant_alternative_data.evaluation import rd_cases, rd_comparison, rd_markets as rm
from src.quant_alternative_data.paths import RD_DISCLOSURES, ROOT


def panel(n=40):
    return [rm.features(f"{i:04}", "a", [(100, 0), (200, i), (400, 0)], 100+i) for i in range(n)]


class MarketTests(TestCase):
    def test_two_denominators_and_expense_signs(self):
        reports = [(100, 10), (200, 20), (400, 40)]
        case = rm.features("a", "b", reports, 110)
        self.assertAlmostEqual(case["stock"], .516)
        self.assertAlmostEqual(case["own"], .244)
        self.assertAlmostEqual(case["sales_next"], .1)
        self.assertEqual(case["growth"], -.5)
        for bad in [None, (100, -1), (100, None), (0, 0), (100, float("nan"))]:
            self.assertIsNone(rm.features("a", "b", [*reports[:2], bad], 101))
        for invalid in [None, -2, 0, float("inf")]:
            self.assertIsNone(rm.features("a", "b", reports, invalid)["sales_next"])

    def test_formation_precedes_outcome_and_comparability_filters(self):
        rows = panel()
        for r in rows[-5:]:
            r["industry"] = "small"
        rows[-1]["sales_next"] = None
        formed, paired, stats = rm.growth(rows)
        self.assertEqual((len(formed), len(paired)), (40, 35))
        self.assertEqual(stats["groups"]["size"], 8)
        self.assertAlmostEqual(stats["current"], 1)
        with self.assertRaises(ValueError):
            rm.growth(rows+[rows[0]])

    def test_missing_extremes_stay_in_leg(self):
        rows = panel()
        rows[-1]["sales_next"] = None
        values = rm.groups(rows)
        self.assertEqual(values["high_missing"], 1)
        self.assertAlmostEqual(values["high"], .35)
        self.assertAlmostEqual(values["low"], .035)
        for r in rows:
            r["three_month"] = r["sales_next"]
        prices = rm.diagnostic(rows, rm.MAIN, "three_month")
        self.assertAlmostEqual(prices["stress"], .305)
        self.assertAlmostEqual(prices["adverse"], (7*.35-1)/8-.035-.01)
        self.assertIsNone(rm.groups(panel(29)))

    def test_empty_constant_and_collinear_samples(self):
        self.assertIsNone(rm.growth([])[2]["raw"])
        self.assertIsNone(rm.growth(panel(29))[2]["industry"])
        rows = panel(300)
        for r in rows:
            r["intensity"] = r["stock"]
        self.assertIsNone(rm.growth(rows)[2]["current"])
        self.assertIsNone(rm.groups(rows))
        for r in rows:
            r["stock"] = 0
        self.assertIsNone(rm.groups(rows))

    def test_valuation_does_not_depend_on_successful_exit(self):
        rows = panel()
        for i,r in enumerate(rows):
            r.update(size=1, sales_yield=1/(i+1), ps=i+1, margin=1, momentum=1)
            if i<20:
                r["sales_next"] = None
        formed, paired, stats = rm.growth(rows)
        actual = rm.mainland(formed, paired)
        self.assertIsNone(stats["current"])
        self.assertAlmostEqual(actual["valuation"]["industry"], 1)

    def test_same_records_and_protected_names(self):
        row = dict(panel()[1], sales_yield=.005)
        book = {(2020, "0001"):(100, 0), (2019, "0001"):(200, 1),
                (2018, "0001"):(400, 0), (2021, "0001"):(101, 0)}
        self.assertEqual(rd_comparison.match(row, book, set(), 2020)["ps"], 200)
        with self.assertRaises(ValueError):
            rd_comparison.match(row, book, {"0001"}, 2020)
        book[2018, "0001"] = (400, 8)
        with self.assertRaises(ValueError):
            rd_comparison.match(row, book, set(), 2020)

    def test_audit_must_match_counts_coefficients_and_medians(self):
        report = dict(rm.growth(panel())[2], year=2021)
        data = {"US": {"annual": [report]}}
        flat = dict(market="US", **report)
        flat.update(flat.pop("groups"))
        flat.update(ps_single=None, ps_industry=None, ps_current=None)
        row = {k: "" if v is None else str(v) for k,v in flat.items()}
        rm.verify([row], data)
        for bad in ([], [row,row], [dict(row, high="0")], [dict(row, raw="nan")],
                    [dict(row, n="39")], [dict(row, private="")]):
            with self.assertRaises(ValueError):
                rm.verify(bad, data)


class DisclosureTests(TestCase):
    def setUp(self):
        with RD_DISCLOSURES.open(newline="") as f:
            self.rows = list(csv.DictReader(f))

    def test_replay_public_cases_and_preserve_change_of_definition(self):
        self.assertEqual(len(self.rows), 65)
        cases = rd_cases.cases(self.rows)
        self.assertEqual(len(cases), 8)
        rows = cases["capcom"]["rows"]
        self.assertEqual([r["end"][:4] for r in rows if "stock" in r], ["2020","2021","2024","2025"])
        self.assertEqual(rows[4]["rd"], 29862)
        self.assertEqual(rows[4]["previous"]["rd"], 1877)
        self.assertEqual(cases["lenovo"]["ticker"], "00992")
        self.assertEqual((ROOT/"docs/rd-cases.mjs").read_text(),rd_cases.script())

    def test_wrong_dates_units_and_non_issuer_links_fail(self):
        target = next(i for i,r in enumerate(self.rows) if r["id"]=="lenovo")
        for change in (dict(unit="JPY_m"), dict(report_year="2018"), dict(published="2018-02-20"),
                       dict(url="https://www1.hkexnews.hk@example.org/2022.pdf"), dict(rd=""),
                       dict(rd="NaN"),dict(sales="0"),dict(basis="administration")):
            rows = deepcopy(self.rows)
            rows[target].update(change)
            with self.assertRaises(ValueError):
                rd_cases.cases(rows)
        with self.assertRaises(ValueError):
            rd_cases.cases([r for r in self.rows if r["edition"]!="original"])

    def test_no_stock_returns_or_constituents_in_public_study(self):
        text = (ROOT/"docs/rd-results.mjs").read_text()
        data = json.loads(text.removeprefix("export const results = ").removesuffix(";\n"))
        self.assertEqual(set(data), {"CN", "US"})
        for market, panel in data.items():
            self.assertEqual([r["year"] for r in panel["annual"]], list(rm.YEARS))
            self.assertEqual(panel["summary"], rm.overview(panel["annual"]))
            fields = {"year", "formed", "n", "groups", *rm.STAGES}
            if market=="CN":
                fields.update({"valuation","full"})
            for row in panel["annual"]:
                self.assertEqual(set(row), fields)
                self.assertEqual(set(row["groups"]), {"low","high","size","low_missing","high_missing"})
                if market=="CN":
                    self.assertEqual(set(row["valuation"]), {"single","industry","current"})
