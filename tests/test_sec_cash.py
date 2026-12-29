"""All ZIP and filing inputs are synthetic."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from src.quant_alternative_data.collection import sec_bulk
from src.quant_alternative_data.evaluation import sec_cash as study

CIK = "0000000101"
SECOND = "0000000102"
ACC = CIK+"-23-000001"
NAME = f"CIK{CIK}.json"


def block(acc=ACC):
    return dict(accessionNumber=[acc], form=["10-K"], reportDate=["2022-12-31"],
                filingDate=["2023-03-29"], acceptanceDateTime=["2023-03-29T19:20:00Z"],
                isXBRL=[1], primaryDocument=["original.htm"])


def issuer(cik=CIK, sic="3550"):
    return dict(cik=cik, sic=sic, filings=dict(recent=block(), files=[]))


class Selection(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.output = self.root / "work"
        self.enterContext(patch.object(study.cash_inputs, "git_marker", return_value=False))

    def pair(self, submissions, facts):
        for label, prefix, entries in (("submissions", "bulkdata", submissions), ("companyfacts", "xbrl", facts)):
            path = self.root / (label+".zip")
            with ZipFile(path, "w") as z:
                for name, record in entries.items():
                    z.writestr(name, json.dumps(record))
            meta = dict(url=sec_bulk.BASE+prefix+"/"+path.name, bytes=path.stat().st_size,
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest(), received_at="2026-12-28T03:00:00Z")
            path.with_suffix(".meta").write_text(json.dumps(meta))

    def test_original_on_history_page_and_shared_accession_with_excluded_pilot(self):
        page = f"CIK{CIK}-submissions-001.json"
        record = issuer()
        record["filings"]["recent"] = {k:[] for k in block()}
        record["filings"]["files"] = [dict(name=page, filingCount=1, filingFrom="2023-03-29", filingTo="2023-03-29")]
        other = f"CIK{SECOND}.json"
        self.pair({NAME:record, page:block(), other:issuer(SECOND)}, {NAME:dict(cik=101), other:dict(cik=102)})
        result = study.index(self.root, {SECOND}, self.output)
        self.assertEqual(result["shared"], [CIK])
        self.assertEqual(result["selection"], {"selected":1, "pilot":1})
        with (self.output/"index.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r["cik"] for r in rows], [CIK])
        self.assertEqual(rows[0]["accession"], ACC)
        with self.assertRaises(FileExistsError):
            study.index(self.root, {SECOND}, self.output)

    def test_missing_index_and_wrong_internal_identity_are_not_filled(self):
        self.pair({NAME:issuer()}, {NAME:dict(cik=102), f"CIK{SECOND}.json":dict(cik=102)})
        with self.assertRaisesRegex(ValueError, "No eligible"):
            study.index(self.root, set(), self.output)
        self.assertFalse((self.output/"selection.json").exists())

    def test_bad_history_is_counted_even_if_the_current_page_is_readable(self):
        other = issuer(SECOND)
        other["filings"]["files"] = [dict(name=f"CIK{SECOND}-submissions-001.json",
                                         filingCount=1, filingFrom="2023-01-01", filingTo="2023-01-01")]
        key = f"CIK{SECOND}.json"
        self.pair({NAME:issuer(),key:other}, {NAME:dict(cik=101),key:dict(cik=102)})
        result = study.index(self.root,set(),self.output)
        self.assertEqual(result["selection"], {"selected":1,"history_review":1})

    def test_incorrect_zip_is_rejected_before_output(self):
        self.pair({NAME:issuer()},{NAME:dict(cik=101)})
        with (self.root/"submissions.zip").open("ab") as f:
            f.write(b"change")
        with self.assertRaises(ValueError):
            study.index(self.root,set(),self.output)
        self.assertFalse(self.output.exists())

    def panel(self, company):
        self.pair({NAME:company},{NAME:dict(cik=101)})
        study.index(self.root, set(), self.output)
        data = []
        for y in sec_bulk.WINDOW:
            r = dict.fromkeys(study.PANEL, "")
            r.update(cik=CIK, sic="3550", audit="verified", year=y, status="missing",
                     amendments=0, received="2026-12-28T03:00:00Z")
            if y == 2022:
                r.update(accession=ACC, filed="2023-03-29", accepted="2023-03-29T19:20:00Z",
                         status="original", assets=100, profit=1, ocf=9, inventory=4, receivables=6, payables=3)
            data.append(r)
        return data

    def write_panel(self, data):
        p = self.root/"panel.csv"
        with p.open("w",newline="") as f:
            w = csv.DictWriter(f,study.PANEL)
            w.writeheader()
            w.writerows(data)
        return p

    def test_cash_signs_and_missing_dates_are_preserved(self):
        panel = self.write_panel(self.panel(issuer()))
        out = self.root/"observations"
        study.prepare(self.output,panel,out)
        with (out/"accounts.csv").open() as f:
            a = list(csv.DictReader(f))
        self.assertEqual(len(a),9)
        self.assertEqual(a[5]["next_ocf"], "9000")
        self.assertEqual(a[6]["next_ocf"], "")
        self.assertEqual([a[6][key] for key in ("inventory","receivables","payables")], ["-4000","-6000","3000"])

    def test_incomplete_grid_or_mismatched_metadata_cannot_enter(self):
        data = self.panel(issuer())
        for rows in [data[:-1],data+[data[0]]]:
            with self.assertRaises(ValueError):
                study.prepare(self.output,self.write_panel(rows),self.root/"bad")
        for change in [dict(accepted="2023-06-01T08:00:00Z"),dict(cik=SECOND),dict(sic="3560"),
                       dict(received="2025-12-28T03:00:00Z"),dict(accession=""),dict(amendments=1),
                       dict(conflicts="OCF"),dict(year=2024)]:
            with self.subTest(change=change),self.assertRaises(ValueError):
                study.prepare(self.output,self.write_panel(data[:6]+[data[6]|change]+data[7:]),self.root/"bad")

    def test_ambiguous_late_and_non_xbrl_rows_do_not_contribute_facts(self):
        for update in [dict(isXBRL=[0]),dict(acceptanceDateTime=["2023-06-01T05:00:00Z"]),
                       {k:v+block("0000000101-23-000002")[k] for k,v in block().items()}]:
            with self.subTest(update=update):
                company = issuer()
                company["filings"]["recent"].update(update)
                self.output = self.root/next(iter(update))
                data = self.panel(company)
                with self.assertRaises(ValueError):
                    study.prepare(self.output,self.write_panel(data),self.root/"bad")

    def test_non_xbrl_keeps_original_identity_but_no_numbers(self):
        company = issuer()
        company["filings"]["recent"]["isXBRL"] = [0]
        rows = self.panel(company)
        r = rows[6]
        r.update(status="non_xbrl", **dict.fromkeys(study.METRICS, ""))
        with self.assertRaises(ValueError):
            study.prepare(self.output, self.write_panel(rows[:6]+[r|{"profit":"1"}]+rows[7:]), self.root/"bad")
        study.prepare(self.output, self.write_panel(rows), self.root/"review")
        with (self.root/"review/accounts.csv").open() as f:
            self.assertTrue(all(row["stage"] == "undated" for row in csv.DictReader(f)))

    def test_empty_bulk_member_cannot_stand_in_for_a_different_issuer(self):
        data = json.dumps({"cik":101, "facts":{}})
        check = study.edgar_check.parse_facts
        self.assertEqual(check(data, CIK, {}, allow_no_gaap=True)[ACC], [])
        with self.assertRaises(ValueError):
            check(data, SECOND, {}, allow_no_gaap=True)

    def test_release_requires_matching_source_and_distinct_numeric_checks(self):
        panel = self.write_panel(self.panel(issuer()))
        out = self.root / "observations"
        receipt = study.prepare(self.output, panel, out)
        source = self.root / "agreement.json"
        agreement = dict(edgartools="6.7.0", firms=1, observations=10, checks=60, populated=6,
                         panel_sha256=receipt["panel_sha256"], selection_sha256=receipt["selection_sha256"])
        self.assertEqual(receipt["populated"], agreement["populated"])
        ref, audit = self.root / "ref.csv", self.root / "audit.csv"
        model = study.cash_forecast
        with (out / "accounts.csv").open() as f:
            data, _ = model.evaluate(model.read(f, us_only=True))
        for table in (ref, audit):
            with table.open("w", newline="") as f:
                writer = csv.DictWriter(f, model.HEADER)
                writer.writeheader()
                for market, rows in data.items():
                    writer.writerows(dict(market=market, **r) for r in rows)
        for bad in (dict(checks=50), dict(firms=2), dict(populated=5), dict(observations=9),
                    dict(panel_sha256="0"*64), dict(selection_sha256="f"*64)):
            source.write_text(json.dumps(agreement | bad))
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "agreement"):
                study.compare(out, audit, ref, source)
        source.write_text(json.dumps(agreement))
        with self.assertRaisesRegex(ValueError, "different"):
            study.compare(out, audit, audit, source)
        self.assertEqual(study.compare(out, audit, ref, source), data)
        frozen = {"accounts.csv":receipt["accounts_sha256"], "selection.json":receipt["selection_sha256"],
                  "panel.csv":receipt["panel_sha256"], "agreement.json":study.cash_inputs.digest(source)}
        result = study.compare(out, audit, ref, source, frozen=frozen)
        self.assertEqual(result, data)
        self.assertNotIn(CIK, model.script(result, replay=True))
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            study.compare(out, audit, ref, source, frozen=frozen | {"accounts.csv":"0"*64})
        ref.write_text(ref.read_text().replace("US,2016,1,", "US,2016,2,"))
        with self.assertRaisesRegex(ValueError, "differs"):
            study.compare(out, audit, ref, source)
