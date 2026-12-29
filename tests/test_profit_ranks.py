"""The forecast and the top fifth are fixed before we see the next reports."""
from fractions import Fraction
import csv
import io
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import profit_inputs as source
from src.quant_alternative_data.evaluation import profit_ranks as run


def panel():
    rng = random.Random(159)
    rows = []
    for market in source.MARKETS:
        for year in source.YEARS:
            for j in range(63):
                income = rng.randrange(-10,40)
                cash = rng.randrange(-20,80)
                future = income + cash/4 if rng.random()>=.12 else None
                rows.append(source.member(market,year,f"{j:06}",str(j//15),income,cash,cash-income,future))
    return rows


class InputTest(unittest.TestCase):
    def test_formation_independent_of_missing_cash_or_name_change_next_year(self):
        def r(name,flow):
            return source.Report("abc",name,100,20,flow)
        book = {2016: {"1":r("A",0), "2":r("B",10), "3":r("C",None), "4":r("D",2)},
                2017: {"1":r("A",None), "2":r("C",None)}}
        rows = list(source.paired("KR",book))
        self.assertEqual(["1","2","4"],[r["code"] for r in rows])
        self.assertEqual([.2,None,None],[r["future"] for r in rows])
        self.assertEqual([0,10/100,2/100],[r["cash"] for r in rows])

    def test_reject_changes_and_excluded_codes(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)/"cash-2016.jsonl"
            row = dict(symbol="600000.SH",industry="A",roa=.125,quality=-.125,roa_next=None)
            path.write_text(json.dumps(row)+"\n")
            pin = {path.name:source.sha256(path.read_bytes()).hexdigest()}
            self.assertEqual(0,next(source.mainland(path.parent,pin,set()))["cash"])
            with self.assertRaises(ValueError):
                next(source.mainland(path.parent,pin,{"600000"}))
            path.write_text("{}\n")
            with self.assertRaises(ValueError):
                next(source.mainland(path.parent,pin,set()))

    def test_private_csv_contains_no_prices_and_preserves_signed_ratios(self):
        rows = panel()
        text = io.StringIO()
        source.write(rows,text)
        data = list(csv.DictReader(io.StringIO(text.getvalue())))
        self.assertEqual(list(source.HEADER),list(data[0]))
        self.assertFalse(set(data[0]) & {"name","three_month","twelve_month"})
        self.assertTrue(any(float(r["cash"])<0 for r in data))
        with self.assertRaises(ValueError):
            source.member("CN",2019,"abc","A",1,1,float("nan"),0)


class RankTest(unittest.TestCase):
    def test_insert_every_missing_name_even_when_unchanged(self):
        # The one missing name has zero active weight but can fall between a and b.
        base = dict(a=1,b=0,c=0)
        test = dict(a=0,b=1,c=0)
        data = run.decisions(base,test,dict(a=.5,b=1))
        self.assertEqual(50,data["pick_low"])
        self.assertEqual(50,data["pick_high"])
        self.assertAlmostEqual(100/3,data["rerank_low"])
        self.assertAlmostEqual(200/3,data["rerank_high"])

    def test_extremes_match_exhaustive_weak_orders_with_tied_weights(self):
        from itertools import product
        from src.quant_alternative_data.evaluation.decade import ranks
        rng = random.Random(29)
        source = [Fraction(1),Fraction(0),Fraction(1,2),Fraction(1,2),Fraction(0),Fraction(0)]
        for trial in range(24):
            base = dict(enumerate(source))
            rng.shuffle(source)
            other = dict(enumerate(source))
            # Place the missing items in every gap, in both observed ties or tied with one another.
            known = [4,8,8]
            values = []
            for hidden in product((1,2,3,4,5,6,7,8,9,10,11),repeat=3):
                scores = ranks(known+list(hidden))
                values.append(100*sum(float(other[k]-base[k])*scores[k] for k in base)/12)
            actual = run.decisions(base,other,dict(enumerate(known)))
            self.assertAlmostEqual(min(values),actual["rerank_low"])
            self.assertAlmostEqual(max(values),actual["rerank_high"])

    def test_sector_quota_and_fractional_ties(self):
        rows = [dict(code=str(i),industry=str(i//10)) for i in range(16)]
        values = [1,2,2,2,0,0,0,0,0,5]+[.1]*6
        scores = {str(i):x for i,x in enumerate(values)}
        picks = run.choose(rows,scores)
        self.assertEqual(3,sum(picks.values()))
        self.assertEqual(Fraction(1,3),picks["3"])
        self.assertEqual(Fraction(1),picks["9"])
        self.assertEqual(Fraction(1,6),picks["12"])
        self.assertEqual(picks,run.choose(rows[::-1],scores))

    def test_no_cost_for_common_missing_position(self):
        base = {"x":1, "a":1, "b":0}
        new = {"x":1, "a":0, "b":1}
        metrics = run.decisions(base,new,{"a":.3,"b":.7})
        self.assertAlmostEqual(20,metrics["pick_low"])
        self.assertAlmostEqual(20,metrics["pick_high"])
        self.assertAlmostEqual(50,metrics["changed"])
        self.assertEqual(0,metrics["missing_in"]+metrics["missing_out"])
        lost = run.decisions(base,new,{"a":.3})
        self.assertAlmostEqual(-15,lost["pick_low"])
        self.assertAlmostEqual(35,lost["pick_high"])
        self.assertAlmostEqual(10,lost["middle"])
        self.assertEqual(50,lost["missing_in"])

    def test_turnover_respects_entire_current_cohort_and_label_lag(self):
        rows=panel()
        results=run.score(rows)
        self.assertEqual(66,len(results))
        for r in results:
            self.assertEqual(60,r["formed"])
            self.assertEqual(12,r["slots"])
            self.assertEqual(4,r["groups"])
            self.assertEqual(r["last"],r["year"]-1-r["lag"])
            self.assertLessEqual(r["pick_low"],r["middle"])
            self.assertLessEqual(r["middle"],r["pick_high"])
            self.assertAlmostEqual(r["pick_high"]-r["pick_low"],r["missing_in"]+r["missing_out"])
            self.assertAlmostEqual(r["base"]-r["error"],r["gain"])
        def selected(result):
            return [r for r in result if r["year"]==2022]
        compare = selected(run.score([{**r,"future":0} if r["year"]==2022 else r for r in rows]))
        for before,after in zip(selected(results),compare,strict=True):
            self.assertEqual(before["picks"],after["picks"])
            self.assertNotEqual(before["scored"],after["scored"])

    def test_earlier_predictions_ignore_later_labels_and_audit_rejects_drift(self):
        rows=panel()
        results=run.score(rows)
        def before(result):
            return [r for r in result if r["year"]<2024]
        modified=[{**r,"future":.01} if r["year"]==2024 else r for r in rows]
        self.assertEqual(before(results),before(run.score(modified)))
        out=io.StringIO()
        audit=csv.DictWriter(out,results[0])
        audit.writeheader()
        audit.writerows(results)
        aggregate=run.compare(results,io.StringIO(out.getvalue()))
        self.assertNotIn("picks",aggregate[0])
        for key in ("picks","members","observations","gain","middle"):
            bad=out.getvalue().replace(str(results[0][key]),"nan",1)
            with self.assertRaises(ValueError):
                run.compare(results,io.StringIO(bad))
