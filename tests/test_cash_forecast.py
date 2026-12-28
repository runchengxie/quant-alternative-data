"""Synthetic only. Deliberately make the three adjustments cancel in the total."""
import csv
import io
import unittest

from src.quant_alternative_data.evaluation import cash_forecast as test
from src.quant_alternative_data.evaluation.cash_inputs import COLUMNS, YEARS


def fixture(n=40):
    for market in ("CN","US"):
        for year in YEARS:
            for i in range(1,n+1):
                shared = market=="US" and i==2
                yield dict(market=market,year=year,symbol=f"689{i:03d}.SH" if market=="CN" else f"{i:010d}",
                           industry="34",shared=int(shared),stage="reported",
                           published=f"{year+1}0501" if market=="CN" else f"{year+1}-05-01",
                           ocf=i%2,profit=0,assets=100,inventory=i,receivables=-i,payables=0,
                           next_date=f"{year+2}0531" if market=="CN" else f"{year+2}-05-31",
                           next_ocf=i, next_assets=120,three_month=None,twelve_month=None)


def stream(rows, fields=COLUMNS):
    source=io.StringIO()
    writer=csv.DictWriter(source,fields)
    writer.writeheader()
    writer.writerows(rows)
    source.seek(0)
    return source


def run(rows):
    return test.evaluate(test.read(stream(rows)))


class Forecasts(unittest.TestCase):
    def test_lagged_training_and_same_candidates(self):
        rows=list(fixture())
        results, sensitivity=run(rows)
        self.assertEqual(len(results["CN"]),9)
        self.assertEqual(results["US_distinct"][-1]["universe"],39)
        self.assertEqual(results["US"][-1]["universe"],40)
        series=results["CN"]
        self.assertTrue(all(r["base"] is None for r in series[:3]))
        self.assertEqual([s["year"] for s in sensitivity],list(range(2019,2025)))
        row=series[3]
        self.assertEqual((row["train_end"],row["train_n"]),(2017,80))
        self.assertAlmostEqual(row["total"],row["base"])
        self.assertLess(row["split"],row["total"])
        # Editing t-1, or a future label, cannot change t. t-2 is permitted.
        for year in (2018,2020,2017):
            revised=[r|{"next_ocf":-r["next_ocf"]} if r["year"]==year else r for r in rows]
            result=run(revised)[0]["CN"][3]
            self.assertEqual(row==result,year!=2017)

    def test_two_sector_screens_and_rank_before_missing_labels(self):
        rows=list(fixture())
        for r in rows:
            x=r["inventory"]
            if x<=4:
                r["industry"]="11"
            elif x<=9:
                r["industry"]="22"
            if x in (9,27):
                for k in ("next_date","next_ocf","next_assets"):
                    r[k]=None
        actual=run(rows)[0]["CN"][-1]
        self.assertEqual([actual[k] for k in ("complete","formed","observed","paired")],[40,36,34,30])
        self.assertIsNotNone(actual["base"])
        # The unpaired observation still matters in the formation ranks.
        for r in rows:
            if r["year"]==2024 and r["inventory"]==27:
                r.update(inventory=999,receivables=-999)
        self.assertNotEqual(run(rows)[0]["CN"][-1]["split"],actual["split"])
        self.assertIsNone(run(fixture(29))[0]["CN"][-1]["split"])

    def test_missing_past_cohort_is_skipped_without_substituting_t_minus_one(self):
        rows=list(fixture())
        for r in rows:
            if r["year"]==2017 and r["inventory"]>29:
                r["inventory"]=None
        series=run(rows)[0]["US"]
        self.assertEqual(series[1]["all_three"],29)
        self.assertIsNone(series[3]["base"])
        self.assertEqual(series[4]["train_years"],2)
        self.assertEqual(series[4]["train_n"],80)

    def test_audit_must_match_every_row_and_column(self):
        results, costs=run(fixture())
        flat=[dict(market=m,**r) for m,rows in results.items() for r in rows]
        test.verify(results,stream(flat,test.HEADER))
        for invalid in (flat[:-1],flat+[flat[0]],flat[1:]+[flat[0]|{"split":.9}],
                        flat[:-1]+[flat[-1]|{"train_n":0}],flat[:-1]+[flat[-1]|{"base":"NaN"}]):
            with self.assertRaises(ValueError):
                test.verify(results,stream(invalid,test.HEADER))
        module=test.script(results)
        for key in ("symbol","shared","next_date","three_month","12m","689009.SH","adverse"):
            self.assertNotIn(key,module)

    def test_prices_use_formation_legs_costs_and_missing_exits(self):
        rows=[dict(symbol=str(i),three_month=None,twelve_month=None) for i in range(30)]
        for i,r in enumerate(rows):
            r["three_month"]=i/100
        rows[0]["three_month"]=None
        rows[29]["three_month"]=None
        self.assertIsNone(test.price_check(rows, [0]*30))
        check=test.price_check(rows, list(range(30)))
        self.assertEqual(check["width"],6)
        result=check["three_month"]
        self.assertEqual((result["missing_low"],result["missing_high"]),(1,1))
        self.assertAlmostEqual(result["after_cost"],.26-.03-.01)
        self.assertAlmostEqual(result["adverse"],(1.30-1-.15-1)/6-.01)
        self.assertIsNone(check["twelve_month"]["after_cost"])
        self.assertAlmostEqual(check["twelve_month"]["adverse"],-2.01)

    def test_reject_invalid_dates_counts_and_duplicates(self):
        rows=list(fixture())
        for edit in (dict(next_date="20180601"),dict(shared=1),dict(market="EU"),
                     dict(published="20160501"),dict(year=2025),dict(ocf="1.2"),dict(assets=0),
                     dict(next_ocf=None),dict(stage="unbalanced"),dict(twelve_month="inf")):
            with self.assertRaises(ValueError):
                run([rows[0]|edit,*rows[1:]])
        for bad in (rows+[rows[0]],[],[r for r in rows if r["market"]=="CN"]):
            with self.assertRaises(ValueError):
                run(bad)
