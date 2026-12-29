import csv
from dataclasses import replace
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import kr_cash as k
from src.quant_alternative_data.evaluation.kr_dart import Accounts


def panel():
    result = {}
    for year in range(2016,2026):
        items = {}
        for i in range(40):
            code = str(i).zfill(6)
            a = 100+i%5
            p = (i*3+year)%17-7
            c = (i*7+year)%19-6
            prior = result.get(year-1,{}).get(code)
            items[code] = Accounts("ok", format(i,"064x"), str(200+i//10), "KOSPI-listed", a, p, c,
                                   a if prior else None, prior.profit if prior else None, prior.cash if prior else None)
        result[year] = items
    return result


def audit_text(rows):
    target = io.StringIO()
    keys = sorted(set().union(*(set(r) for r in rows)))
    writer = csv.DictWriter(target, keys)
    writer.writeheader()
    writer.writerows(rows)
    return target.getvalue()


class KoreaCashTest(unittest.TestCase):
    def test_dates_and_matched_issuers_are_separate_from_the_current_cohort(self):
        years = panel()
        year = 2020
        before = k.formation(years[year])
        later = years[year+1]
        del later["000000"]
        later["000001"] = replace(later["000001"], name="changed")
        later["000002"] = replace(later["000002"], status="no_cash", cash=None, sector="291")
        later["000003"] = replace(later["000003"], prior_profit=900)
        later["000004"] = replace(later["000004"], prior_profit=None)
        for i in range(10,16):
            del later[f"{i:06}"]
        strict = k.annual_scores(years,"name")[4]
        loose = k.annual_scores(years,"code")[4]
        self.assertEqual(k.formation(years[year]), before)
        self.assertEqual((strict["formed"],strict["renamed"],strict["missing_outcome"]),(40,1,7))
        self.assertEqual((strict["available"], strict["comparable"], strict["scored"]), (32,28,0))
        self.assertEqual(loose["comparable"],29)
        self.assertNotIn("gain",strict)
        later["000010"] = panel()[year+1]["000010"]
        after = k.annual_scores(years,"name")[4]
        self.assertEqual((after["available"],after["scored"],after["same"],
                          after["different"],after["missing"]), (33,33,31,1,1))
        self.assertEqual(k.annual_scores(years,"code")[4]["scored"],34)
        self.assertEqual(after["formed_hash"],loose["formed_hash"])

    def test_forecasts_are_frozen_before_the_next_comparison(self):
        years = panel()
        scores = k.annual_scores(years,"name")
        self.assertNotIn("gain",scores[2])
        self.assertNotIn("late_gain",scores[3])
        self.assertEqual((scores[3]["last"],scores[3]["train"],scores[4]["late_last"]), (2018,120,2018))
        self.assertEqual(scores[3]["lower"],scores[3]["upper"])
        self.assertAlmostEqual(scores[3]["same_gain"],scores[3]["gain"])
        self.assertIsNone(scores[3]["different_gain"])
        for code, r in years[2020].items():
            years[2020][code] = replace(r,prior_assets=10)
        altered = k.annual_scores(years,"name")
        self.assertEqual(altered[3]["different"],40)
        for field in ("gain","raw","partial","direct","base","extra","lower","upper"):
            self.assertEqual(altered[3][field],scores[3][field])
        self.assertEqual(altered[4:],scores[4:])
        years[2021].clear()
        skipped = k.annual_scores(years,"name")[6]
        self.assertEqual((skipped["last"],skipped["late_last"]), (2019,2019))
        self.assertEqual(skipped["gain"],skipped["late_gain"])

    def test_bound_contains_either_extreme_without_reranking(self):
        years = panel()
        cohort = k.formation(years[2020])
        history = [(r["x"],r["x"]["signal"]) for r in cohort]
        batches = [(y,history) for y in range(2016,2019)]
        labels = {r["code"]: 0 for r in cohort[:-5]}
        groups = {r["code"]:"same" for r in cohort}
        report = k.forecast(batches,cohort,labels,groups,False)
        self.assertLess(report["lower"],report["upper"])
        self.assertAlmostEqual((report["lower"]+report["upper"])/2,report["gain"]*35/40)
        self.assertAlmostEqual(report["flow_gain"],report["base"]-report["direct"])
        self.assertAlmostEqual(report["versus_gain"],report["extra"]-report["direct"])
        for key in ("flow_", "versus_"):
            self.assertAlmostEqual((report[key+"lower"]+report[key+"upper"])/2,report[key+"gain"]*35/40)
        for actual in (-1,0,1):
            expanded = labels|{r["code"]:actual for r in cohort[-5:]}
            observed = k.forecast(batches,cohort,expanded,groups,False)["gain"]
            self.assertTrue(report["lower"]-1e-10 <= observed <= report["upper"]+1e-10)
            for key in ("flow_","versus_"):
                value = k.forecast(batches,cohort,expanded,groups,False)[key+"gain"]
                self.assertTrue(report[key+"lower"]-1e-10 <= value <= report[key+"upper"]+1e-10)

    def test_comparison_catches_population_and_null_drift_and_drops_private_labels(self):
        years = panel()
        rows = [row for rule in k.RULES for row in k.annual_scores(years,rule)]
        text = audit_text(rows)
        result = k.verified(years,{},io.StringIO(text))
        self.assertEqual(result["name"]["metrics"]["gain"]["n"],6)
        self.assertNotIn("_hash",json.dumps(result))
        for key,bad in [("scored",41), ("formed_hash","different"), ("strata_hash","dropped"),
                        ("raw","nan"), ("partial",""), ("base",0.1), ("year",2017)]:
            corrupted = [rows[0]|{key:bad}]+rows[1:]
            with self.assertRaises(ValueError):
                k.check(io.StringIO(audit_text(corrupted)),rows)
        for bad in [text+text,text.splitlines()[0],text.replace("raw,", "year,",1),
                    audit_text([row|{"surprise":""} for row in rows])]:
            with self.assertRaises(ValueError):
                k.check(io.StringIO(bad),rows)

    def test_intermediate_panel_has_unique_keys_and_excludes_failed_rows(self):
        annual = panel()
        annual[2024]["000001"] = Accounts("multiple")
        target = io.StringIO()
        k.write_panel(annual,target)
        rows = list(csv.DictReader(io.StringIO(target.getvalue())))
        self.assertEqual(len({(r["code"],r["year"]) for r in rows}),399)
        self.assertEqual(rows[0]["prior_cash"],"")
        with TemporaryDirectory() as t:
            root = Path(t).resolve()
            (root/".git").touch()
            with self.assertRaises(ValueError):
                k.outside(root/"generated.csv")
            with self.assertRaises(ValueError):
                k.outside(Path("src"))
