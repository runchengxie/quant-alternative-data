import csv
from datetime import date, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import exit_check as check, exit_evidence as stage, exit_trace as trace
from src.quant_alternative_data.evaluation.decade import digest


def position(symbol="000001.SZ", side="high", original=""):
    return dict(study="cash",year="2018",symbol=symbol,side=side,entry="20190603",target="20200601",
                initial="10",original=original,listed="20110101",delisted="")


def series(delay):
    start = date(2020,6,1)
    rows = []
    for n in range(21):
        day = (start+timedelta(days=n)).strftime("%Y%m%d")
        blank = dict(symbol="000001.SZ",target="20200601",day=day,offset=str(n),present="0",
                     volume="",close="",low="",high="",factor="1",up="11",down="9")
        if n>=delay:
            blank.update(present="1",volume="2",close="9",low="9",high="9")
        rows.append(blank)
    return rows


class ExitEvidenceTests(unittest.TestCase):
    def test_rank_groups_do_not_use_future_outcomes(self):
        rows = [dict(symbol=f"{n:06d}.SZ",industry="a",size=1,sales_yield=1,margin=1,growth=1,
                     momentum=1,quality=n,roa=1,twelve_month=None) for n in range(30)]
        def assigned():
            return [(k,r["symbol"]) for k,r in stage.groups(rows, "quality", "roa")]
        initial = assigned()
        self.assertEqual(len(initial),12)
        rows.reverse()
        for n,r in enumerate(rows):
            r["twelve_month"] = n/2 if n%2 else None
        self.assertEqual(assigned(),initial)
        rows[0]["symbol"] = rows[1]["symbol"]
        with self.assertRaisesRegex(ValueError,"duplicate"):
            assigned()

    def test_calendar_checks_first_june_session_and_followup(self):
        days = ["20190603"]+[r["day"] for r in series(1)]
        self.assertEqual(stage.window(days,2018,"20190603","20200601"),days[1:])
        for history in (days[:-1],["20190601"]+days):
            with self.assertRaises(ValueError):
                stage.window(history,2018,"20190603","20200601")

    def test_reasons_have_stable_precedence(self):
        for values,kind in [((0,None,None,None,None,None),"no_row"),
                            ((1,0,1,1,1,1),"volume"), ((1,2,0,0,0,0),"close"),
                            ((1,2,10,10,10,None),"factor"), ((1,2,10,10,10,1),"observed")]:
            self.assertEqual(stage.issue(values),kind)
        self.assertFalse(stage.same(None,0))

    def test_no_quote_means_unknown_until_separate_evidence_exists(self):
        p = position()
        k = p["symbol"], p["target"]
        self.assertEqual(trace.explain(p,{},{}),"unknown")
        self.assertEqual(trace.explain(p,{k:{("S","09:30-10:30")}},{}),"event_review")
        self.assertEqual(trace.explain(p,{k:{("R","")}},{}),"event_review")
        self.assertEqual(trace.explain(p,{k:{("S","")}},{}),"suspended")
        self.assertEqual(trace.explain(p,{}, {k:1}), "listing_suspended")
        self.assertEqual(trace.explain(p | {"delisted":p["target"]},{},{}),"delisted")
        self.assertEqual(trace.explain(p | {"delisted":p["target"]},{k:{("S","")}},{}),"conflict")

    def test_zero_and_missing_delayed_data_are_distinct(self):
        p = position()
        rows = series(5)
        r = check.reference(p,rows)
        self.assertEqual((r["reason"],r["offset"],r["risk"]),("no_row","5","one_price"))
        self.assertIsNone(p.get("change"))
        self.assertEqual(p["original"],"")
        self.assertAlmostEqual(float(r["change"]),-.1)
        self.assertEqual(check.reference(p|{"delisted":rows[5]["day"]},rows)["offset"],"")
        self.assertEqual(check.reference(p|{"listed":p["target"]},rows)["offset"],"")
        self.assertEqual(check.reference(p|{"listed":""},rows)["offset"],"")
        self.assertEqual(check.reference(p|{"original":"0"},[series(0)[0]|{"close":"10","high":"10"}])["offset"],"")
        with self.assertRaises(ValueError):
            check.reference(p,rows[:-1])
        rows[7]["day"]=rows[6]["day"]
        with self.assertRaises(ValueError):
            check.reference(p,rows)

    def test_later_quotes_change_only_the_labeled_scenario(self):
        p = position()
        high = p | check.reference(p,series(5))
        low = position("000002.SZ","low") | check.reference(position(side="low"),series(21))
        stats = check.stress([high,low])
        self.assertAlmostEqual(stats[0],-2.01)
        self.assertEqual(stats[1],stats[0])
        self.assertAlmostEqual(stats[5],-1.11)
        self.assertEqual(stats[20],stats[5])
        self.assertEqual(check.counts([high,low])["recovered"],{0:0,1:0,5:1,20:1})

    def test_followup_stops_before_delisting_and_at_data_boundary(self):
        days = [(date(2020,6,1)+timedelta(days=n)).strftime("%Y%m%d") for n in range(300)]
        until, status = trace.path_end(days,days[0],days[32],days[-1])
        self.assertEqual((until[0][0],until[-1][0],status),(21,31,"delisted_before_quote"))
        until,status = trace.path_end(days,days[0],"",days[56])
        self.assertEqual((len(until),status),(36,"censored"))
        self.assertEqual(trace.path_end(days,days[0],days[0],days[-1]),([],"delisted_by_target"))
        self.assertEqual(trace.path_end(days,days[0],"",days[-1])[0][-1][0],252)

    def test_changed_inputs_and_side_swaps_are_rejected(self):
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            def write(name,header,rows):
                with (folder/name).open("x",newline="") as f:
                    writer=csv.DictWriter(f,fieldnames=header)
                    writer.writeheader()
                    writer.writerows(rows)
            p = position()
            write("positions.csv",stage.POSITION,[p])
            write("quotes.csv",stage.QUOTE,series(5))
            a = {k:p[k] for k in ("study","year","symbol")}
            write("audit.csv",check.OUTPUT,[a | {"side":"low"} | check.reference(p,series(5))])
            exports = {f:digest(folder/f) for f in ("positions.csv","quotes.csv")}
            (folder/"manifest.json").write_text(json.dumps({"exports":exports}))
            with self.assertRaisesRegex(ValueError,"Side changed"):
                check.verify(folder,folder/"audit.csv")
            (folder/"positions.csv").write_text("")
            with self.assertRaisesRegex(ValueError,"Changed input"):
                check.verify(folder,folder/"audit.csv")

    def test_real_listing_sources_only_explain_the_reviewed_date(self):
        cases = trace.notices(trace.LISTING_SUSPENSIONS)
        self.assertEqual(len(cases),3)
        p = position("300028.SZ") | dict(entry="20180601",target="20190603",delisted="20200803")
        self.assertEqual(trace.explain(p,{},cases),"listing_suspended")
        self.assertEqual(trace.explain(p|dict(target="20190604"),{},cases),"unknown")

    def test_exchanges_and_optional_cash_cannot_be_treated_as_proceeds(self):
        rows = trace.reviewed_terms(trace.DELISTING_TERMS)
        self.assertEqual(len(rows),61)
        swap = rows["601989.SH","20250905"]
        self.assertEqual((swap["successor"],swap["shares_per_old"]),("600150.SH","0.1339"))
        self.assertEqual(swap["cash_option_cny"],"")
        self.assertEqual(rows["600213.SH","20241017"]["form"],"election")
        with TemporaryDirectory() as temp:
            path = Path(temp)/"terms.csv"
            path.write_text(trace.DELISTING_TERMS.read_text().replace("election,,,6.42","exchange,,,6.42"))
            with self.assertRaisesRegex(ValueError, "Inconsistent"):
                trace.reviewed_terms(path)

    def test_public_export_excludes_identifiers_and_fails_on_unexplained_cases(self):
        single = dict(reasons=dict(suspended=1),total=1,
                      by_session={"1":0,"5":1,"20":1,"60":1,"120":1,"252":1},symbol="secret")
        result = dict(single,dates={"20210601":single},delisting_proceeds_verified=False)
        self.assertNotIn("secret",trace.public_counts(result))
        single["by_session"]["20"] = 0
        with self.assertRaises(ValueError):
            trace.public_counts(result)
        single["by_session"]["20"] = 1
        single["reasons"] = {"unknown":1}
        with self.assertRaises(ValueError):
            trace.public_counts(result)

    def test_suspend_receipt_requires_valid_digest_window_and_count(self):
        import duckdb
        with TemporaryDirectory() as temp, duckdb.connect() as db:
            path = Path(temp)/"suspend_d.parquet"
            db.execute("""copy (select '000001.SZ' ts_code,'20200601' trade_date,
                       'S' suspend_type, '' suspend_timing) to ? (format parquet)""",[str(path)])
            receipt = path.with_suffix(".receipt.json")
            meta = dict(dataset="suspend_d",semantics="explicit_exchange_suspension_events",
                        quality_status="complete",sha256=digest(path),query_start_date="20200531",
                        query_end_date="20200601",rows=1)
            receipt.write_text(json.dumps(meta))
            rows,_ = trace.suspension_events(db,path,{"20200601"})
            self.assertEqual(rows["000001.SZ","20200601"],{("S","")})
            for change in ({"rows":2},{"sha256":"bad"},{"query_end_date":"20200531"},{"quality_status":"partial"}):
                receipt.write_text(json.dumps(meta|change))
                with self.assertRaises(ValueError):
                    trace.suspension_events(db,path,{"20200601"})
