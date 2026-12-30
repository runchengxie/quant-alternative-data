from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from src.quant_alternative_data.evaluation import kr_annual as annual
from tests.test_kr_cash import panel
from tests.test_kr_dart import filedata, firm


class KoreaAnnualTest(TestCase):
    def test_a_later_label_can_remove_the_target_without_removing_the_earlier_forecast(self):
        rows = panel()
        for y in (2023, 2024, 2025):
            rows[y].clear()
        checks = annual.cash.annual_scores(rows, "name")
        for year, prediction in enumerate(checks, start=2016):
            self.assertEqual(prediction["year"],year)
            self.assertEqual(prediction["formed"],40 if year<=2022 else 0)
            self.assertEqual(prediction["scored"],40 if year<=2021 else 0)
            self.assertEqual("direct" in prediction,2019<=year<=2021)
            self.assertEqual("late_direct" in prediction,2020<=year<=2021)
        self.assertEqual(checks[6]["missing_outcome"],40)

    def test_filter_rows_before_collapsing_duplicate_or_conflicting_amounts(self):
        a,p,c = firm()
        item, group, strict, _ = annual.per_year(2024,[a,p,c,replace(a,implicit=True)],{})
        self.assertEqual(group[a.code].assets,strict[a.code].assets)
        self.assertEqual(item["mixed"],1)
        self.assertEqual(item["fields"]["assets"]["mixed"],1)
        self.assertEqual(item["fields"]["assets"]["unsupported"],0)
        item, group, strict, _ = annual.per_year(2024,[a,p,c,replace(a,implicit=True,value=-7)],{})
        self.assertEqual(group[a.code].status,"outcome")
        self.assertEqual(strict[a.code].assets,100)
        self.assertEqual(item["strictEligible"],1)

    def test_missing_cash_does_not_delete_an_eligible_outcome(self):
        a,p,c = firm()
        item, group, strict, _ = annual.per_year(2024,[a,p,replace(c,implicit=True)],{})
        self.assertEqual((item["strictEligible"],item["strictOutcomes"]),(0,1))
        self.assertEqual(group[a.code].status,"ok")
        self.assertEqual(strict[a.code].status,"no_cash")
        self.assertEqual(item["patterns"][4],1)
        self.assertEqual(item["fields"]["cash"]["unsupported"],1)

    def test_every_combination_of_field_labels_is_counted_once(self):
        rows = []
        for mask in range(8):
            for bit,f in enumerate(firm()):
                rows.append(replace(f,code=f"{mask:06}",implicit=bool(mask & (1<<bit))))
        item, *_ = annual.per_year(2024,rows + [rows[0]],{})
        self.assertEqual(item["patterns"],[1]*8)
        self.assertEqual((item["explicit"],item["mixed"],item["implicit"]),(1,6,1))
        self.assertEqual((item["outcomes"],item["strictOutcomes"],item["strictEligible"]),(8,2,1))
        self.assertEqual(item["fields"]["assets"]["unsupported"],4)
        self.assertEqual(annual.per_year(2024,rows[::-1]+[rows[0]],{})[0],item)

    def test_earlier_null_challenge_never_changes_the_original_data(self):
        labels = Counter()
        for label in ("Annual Report","사업보고서","null","","Quarterly"):
            blob=filedata({8:label},year=2022)
            items=list(annual.dart.facts(blob,2022,"PL",labels=labels,include_early=True))
            self.assertEqual(len(items),int(label in {"Annual Report","사업보고서","null"}))
        self.assertEqual(labels,dict.fromkeys(annual.LABELS,1))
        a,p,c=firm(2022)
        item, _, _, uniform=annual.per_year(2022,[a,replace(p,implicit=True),c],labels)
        self.assertEqual((item["eligible"],item["early"],item["uniformEligible"]),(0,1,1))
        self.assertEqual(uniform[a.code].profit,7)
        self.assertEqual(list(annual.dart.facts(filedata({8:"null"},year=2022),2022,"PL")),[])

    def test_archive_must_finish_before_export(self):
        with TemporaryDirectory() as d:
            root=Path(d)
            manifest=root/"manifest.json"
            manifest.write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError,"Missing annual"):
                list(annual.dart.annual_rows(root,manifest,sha256(b"{}").hexdigest()))
            content=json.dumps({"2016_4Q_BS_20261220000000_ENG.zip":"unknown"}).encode()
            manifest.write_bytes(content)
            with self.assertRaises(InterruptedError):
                list(annual.dart.annual_rows(root,manifest,sha256(content).hexdigest(),stop=manifest))

    def test_chart_excludes_signatures_names_and_unapproved_keys(self):
        years=[annual.per_year(year,[],{})[0] for year in annual.dart.YEARS]
        scores=[dict(year=y,formed=0,scored=0,private="secret") for y in annual.dart.YEARS[:-1]]
        source=dict.fromkeys(annual.RULES,scores)
        source["years"]=years
        chart=annual.render(source)
        self.assertNotIn("Hash",chart)
        self.assertNotIn("secret",chart)
        scores[3]["direct"]=0.0
        with self.assertRaises(ValueError):
            annual.render(source)
        scores[3].update(scored=1,direct=float("nan"))
        with self.assertRaises(ValueError):
            annual.render(source)
        scores[3].pop("direct")
        years[2]["patterns"][4]=1
        with self.assertRaises(ValueError):
            annual.render(source)
