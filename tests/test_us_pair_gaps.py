"""Synthetic matched peers. No SEC access required."""
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import edgar_check, pair_filings as f, us_pair_gaps as g
from src.quant_alternative_data.evaluation.profit_pairs import Firm
from tests.test_sec_links import archive, primary, block, TWO, PREV, ACC, META


def report(accepted="2026-09-01T03:59:59Z", form="10-K"):
    return dict(form=form, accession=ACC, xbrl="1", accepted=accepted, filed="2026-08-31")


class USPairGapsTests(unittest.TestCase):
    def test_august_is_optional_and_depends_on_both_dates(self):
        valid = report()
        self.assertEqual("outside_window",edgar_check.original([valid],2025)[0])
        for doc,status in ((valid,"original"),(report("2026-09-01T04:00:00Z"),"outside_window"),
                           (dict(valid,filed="2026-09-01"),"outside_window"),
                           (dict(valid,form="10-K/A"),"missing"),(dict(valid,xbrl="0"),"non_xbrl")):
            self.assertEqual(status,edgar_check.original([doc],2025,through_august=True)[0])
        self.assertEqual("ambiguous",edgar_check.original([valid,report()],2025,through_august=True)[0])

    def test_only_one_mark_per_form_family_even_when_dates_overlap(self):
        def item(form,day="",accepted="2021-06-01T03:59:59Z"):
            return (form,day,"2021-05-31",accepted)
        history = {1:item("15-12G"),2:item("15-12B"),3:item("25-NSE"),4:item("25"),
                   5:item("10-K","2020-12-31"),6:item("15-15D/A"),7:item("NT 10-K","2020-12-31")}
        self.assertEqual(7,f.flags(history,2020))
        self.assertEqual([3,1,2,1,1,0,0],g.notices([7,2,0]))
        self.assertEqual(0,f.flags({1:item("25",accepted="2021-06-01T04:00:00Z")},2020))
        self.assertEqual(0,f.flags({1:item("25/A"),2:item("NT 10-K","2019-12-31")},2020))
        self.assertEqual(24,f.flags({1:item("10-K","2020-12-30"),2:item("20-F","2021-03-31")},2020))
        self.assertEqual(0,f.flags({1:item("40-F","2021-04-01")},2020))
        self.assertEqual(8,f.flags({1:item("10-KT","2020-12-31")},2020))

    def test_calendar_and_historical_pages(self):
        row = dict(accession=ACC,form=META[0],filed=META[2],accepted=META[3])
        f.check_calendar([row],{ACC:META},2020)
        with self.assertRaises(ValueError):
            f.check_calendar([row],{},2020)
        with self.assertRaises(ValueError):
            f.check_calendar([],{ACC:META},2020)

    def test_all_pages_for_the_same_issuer_including_unlisted(self):
        name = "CIK"+TWO+".json"
        with TemporaryDirectory() as folder:
            flag = Path(folder)/"STOP"
            with archive({name:primary(TWO,block(),PREV)}) as z:
                with self.assertRaises(ValueError):
                    f.histories(z,{TWO},flag)
            with archive({name:primary(TWO,block()), PREV:block(meta=("25","",*META[2:]))}) as z:
                with self.assertRaises(ValueError):
                    f.histories(z,{TWO},flag)
            with archive({name:primary(TWO,block()), PREV:block("OTHER",("25","",*META[2:]))}) as z:
                self.assertEqual({"OTHER",ACC},set(f.histories(z,{TWO},flag)[TWO]))
                flag.touch()
                with self.assertRaises(InterruptedError):
                    f.histories(z,{TWO},flag)

    def test_missing_and_zero_profit_are_distinct(self):
        d = Decimal
        for p,a,why in [(None,None,"neither"),(None,1,"profit"),(1,None,"assets"),(2,0,"nonpositive")]:
            self.assertEqual(why,f.measure(dict(profit=p,assets=a),set()).reason)
        self.assertEqual(f.Result("known",0),f.measure(dict(profit=d(0),assets=d(1)),{"OCF"}))
        self.assertEqual("conflict",f.measure({},{"PROFIT"}).reason)
        self.assertEqual("conflict",f.measure({},{"ASSETS"}).reason)
        self.assertEqual(-7812,f.measure(dict(profit=d(-1),assets=d(128)),set()).ratio)

    def test_wait_for_a_pair_only_when_both_outcomes_arrive(self):
        rows = {k:Firm("X",0,0,None if k != "D" else 4) for k in "ABCD"}
        late = f.Result("outside_window")
        now = f.Result("known",4)
        lost = f.Result("missing")
        details = {("A",2025):f.Member(late,now,0,"a"),
                   ("B",2025):f.Member(lost,lost,3,""),
                   ("C",2025):f.Member(late,f.Result("known",3),4,"c"),
                   ("D",2025):f.Member(now,now,1,"d")}
        out = g.annual(2024,[("A","B"),("C","D")],rows,details)
        self.assertEqual([0,0,0,1,0,1],out["may"])
        self.assertEqual([0,1,0,0,1,0],out["august"])
        self.assertEqual(2,out["late"][0])
        self.assertEqual([1,1,1,1,0,0,0],out["absent"])
        self.assertNotIn("ledger",g.release([out],[out],[out["may"]])[0])
        with self.assertRaises(ValueError):
            g.release([out],[dict(out,ledger="changed")],[out["may"]])
        details["D",2025] = f.Member(now,lost,0,"")
        with self.assertRaises(ValueError):
            g.annual(2024,[("C","D")],rows,details)
