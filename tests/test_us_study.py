from datetime import date
from decimal import Decimal
from pathlib import Path
from io import BytesIO
import tarfile
from contextlib import nullcontext
from unittest.mock import patch
import tempfile
from types import SimpleNamespace
import unittest

from src.quant_alternative_data.evaluation import edgar_check as check, sec_cohort, us_study


class UsVintageTests(unittest.TestCase):
    def test_fixed_cohort_does_not_depend_on_row_order_or_later_filings(self):
        def row(i, year=2020):
            return (str(i).zfill(10), "3510", "id", "10-K", f"{year}-12-31", f"{year+1}-02-01", "", "1")
        source = [row(i) for i in range(1, 48)]
        result = sec_cohort.choose(source)
        self.assertEqual(len(result), 40)
        self.assertEqual(sec_cohort.choose([row(51, 2023), *reversed(source)]), result)
        self.assertNotIn(result[0], sec_cohort.choose([*source, row(int(result[0]))]))
        self.assertFalse(sec_cohort.choose([("1", "6200", *row(1)[2:])]))

    def test_same_end_date_does_not_identify_the_filing_or_flow(self):
        report = dict(filed="2021-02-12", accession="A")
        fact = dict(concept="us-gaap:Revenues", unit="USD", form_type="10-K", accession="A",
                    fiscal_year=2020, fiscal_period="FY", period_end=date(2020,12,31),
                    filing_date=date(2021,2,12), period_start=date(2020,1,1), numeric_value=5)
        changes = [dict(accession="B"), dict(fiscal_year=2021), dict(period_start=date(2020,10,1)),
                   dict(unit="EUR"), dict(form_type="10-K/A"), dict(filing_date=date(2022,2,12))]
        excluded = [SimpleNamespace(**(fact | values | {"numeric_value":9})) for values in changes]
        values, conflicts = check.facts_for_year([SimpleNamespace(**fact), *excluded], 2020, report)
        self.assertEqual(values, {"revenue":Decimal(5)})
        self.assertFalse(conflicts)
        second = fact | dict(concept="us-gaap:SalesRevenueNet", numeric_value=8)
        values, conflicts = check.facts_for_year([SimpleNamespace(**f) for f in (fact, second)], 2020, report)
        self.assertIsNone(values["revenue"])
        self.assertEqual(conflicts, {"REVENUE"})

    def test_exact_cash_concepts_do_not_import_related_balances(self):
        fact = dict(concept="us-gaap:IncreaseDecreaseInAccountsPayable", unit="USD", form_type="10-K",
                    accession="A", fiscal_year=2020, fiscal_period="FY", period_end=date(2020,12,31),
                    filing_date=date(2021,2,1), period_start=date(2020,1,1), numeric_value=-47)
        document = {"accession":"A", "filed":"2021-02-01"}
        broader = fact | dict(concept=fact["concept"]+"AndAccruedLiabilities", numeric_value=88)
        records = [SimpleNamespace(**f) for f in (fact, fact, broader)]
        values, conflicts = check.facts_for_year(records, 2020, document, check.CASH_TAGS)
        self.assertEqual(values, {"payables":Decimal(-47)})
        self.assertEqual(conflicts, set())
        self.assertEqual(check.facts_for_year(records, 2020, document), ({},set()))
        records.append(SimpleNamespace(**(fact|{"numeric_value":48})))
        values, conflicts = check.facts_for_year(records, 2020, document, check.CASH_TAGS)
        self.assertIsNone(values["payables"])
        self.assertEqual(conflicts, {"PAYABLES"})

    def test_timezone_and_amendments(self):
        first = dict(accession="a", form="10-K", filed="2021-05-31", accepted="2021-06-01T03:59:59Z", xbrl="1")
        late = first | dict(accepted="2021-06-01T04:00:00Z")
        amend = first | dict(accession="b", form="10-K/A")
        self.assertEqual(check.original([first, amend], 2020), ("original", first, 1))
        self.assertEqual(check.original([late], 2020), ("outside_window", None, 0))
        self.assertEqual(check.original([amend], 2020), ("missing", None, 1))
        self.assertEqual(check.original([first, first], 2020), ("ambiguous", None, 0))

    def test_zero_or_ambiguous_cik_cannot_join(self):
        pairs = [("0","1"), ("","2"), ("5","3"), ("5","4"), ("6","7"), ("8","7"), ("19","10")]
        rows = [dict(CIK=cik, SimFinId=sid) for cik, sid in pairs]
        self.assertEqual(us_study.unique_ids(rows), {"0000000019":"10"})

    def test_retains_years_without_outcomes_and_separates_review(self):
        def row(i, y):
            return dict(year=str(y), cik=str(i), sic="3810", audit="review" if i==0 else "verified",
                        status="original", rd="75", profit="0", revenue="100", assets="120", ocf="-3")
        rows = [row(i,y) for y in check.WINDOW for i in range(6)]
        tables = us_study.from_sec(rows)
        self.assertEqual(next(iter(tables.values()))["1",2020], (100,0,-75))
        counts = us_study.steps(tables, 2020)
        self.assertEqual(counts["pairs"],5)
        self.assertEqual(counts["comparable"],5)
        self.assertEqual(us_study.steps(tables, 2025)["pairs"],0)
        self.assertEqual(us_study.steps(us_study.from_sec(rows, True), 2020)["pairs"],6)
        with self.assertRaisesRegex(ValueError,"including missing"):
            us_study.from_sec(rows[:-1])
        with self.assertRaisesRegex(ValueError,"Repeated"):
            us_study.from_sec([*rows, rows[-1]])

    def test_rejects_incomplete_or_unverified_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"panel.csv"
            p.write_text("mode,year\nLATEST,2020\n")
            with self.assertRaisesRegex(ValueError,"coverage"):
                us_study.check_snapshot({"LATEST":{}}, p)
            receipt = Path(tmp)/"report.json"
            receipt.write_text('{"panel_sha256":"bad"}')
            with self.assertRaisesRegex(ValueError,"does not match"):
                us_study.summary(p, receipt, None, None)

    def test_stage_verifies_digest_members_and_never_reuses_a_directory(self):
        def tar(names):
            stream = BytesIO()
            with tarfile.open(fileobj=stream, mode="w") as out:
                for name in names:
                    member = tarfile.TarInfo("USA/"+name)
                    member.size = 2
                    out.addfile(member, BytesIO(b"ok"))
            stream.seek(0)
            return nullcontext(stream)

        names = list(us_study.TABLES)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)/"inputs"
            source = Path(tmp)/"archive"
            source.write_bytes(b"x")
            with self.assertRaisesRegex(ValueError, "snapshot mismatch"):
                us_study.stage(source, "bad", folder)
            for case in (names[:2], names+[names[0]]):
                with patch.object(us_study, "decompress", return_value=tar(case)), self.assertRaises(ValueError):
                    us_study.stage(source, "hash", folder)
                self.assertFalse(folder.exists())
            with patch.object(us_study, "decompress", return_value=tar(names+["../stray"])):
                us_study.stage(source, "hash", folder)
            self.assertFalse((Path(tmp)/"stray").exists())
            self.assertEqual(sorted(f.name for f in folder.iterdir()), sorted(names))
            with self.assertRaises(FileExistsError):
                us_study.stage(source, "hash", folder)
