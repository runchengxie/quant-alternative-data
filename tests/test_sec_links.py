"""An accession can be visible under more than one SEC company identifier."""
from datetime import date
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile

from src.quant_alternative_data.evaluation import sec_links as links


ACC = "0000123456-21-000001"
ONE, TWO, THREE = ("000000000" + str(n) for n in range(1, 4))
META = ("10-K", "2020-12-31", "2021-05-31", "2021-06-01T02:14:04.000Z")
PREV = "CIK" + TWO + "-submissions-001.json"


def block(key=ACC, meta=META):
    return dict(zip(("accessionNumber", "form", "reportDate", "filingDate", "acceptanceDateTime",
                     "primaryDocument"), ([x] for x in (key, *meta, "annual.htm")), strict=True))


def primary(cik, rows, *refs):
    return {"cik":int(cik), "filings":{"recent":rows, "files":[{"name":name} for name in refs]}}


def archive(entries):
    b = io.BytesIO()
    with ZipFile(b, "w") as z:
        for name, doc in entries.items():
            z.writestr(name, json.dumps(doc))
    b.seek(0)
    return ZipFile(b)


class LinksTests(TestCase):
    def test_wrong_owner_and_manual_stop_do_not_return_partial_counts(self):
        with archive({"CIK"+ONE+".json":primary(TWO, block())}) as z:
            with self.assertRaisesRegex(ValueError, "belongs"):
                links.scan(z, {ACC})
        with TemporaryDirectory() as folder, archive({"CIK"+ONE+".json":primary(ONE,block())}) as z:
            stop = Path(folder)/"STOP"
            stop.touch()
            with self.assertRaises(InterruptedError):
                links.scan(z, {ACC}, stop=stop)

    def test_all_registrants_agreeing_does_not_make_bad_dates_valid(self):
        for i,value in [(1,"2020-02-30"),(2,"2020-12-31"),(3,"2021-06-01T26:00:00Z"),
                        (3,""),(2,"20210531"),(1,"2020-W53-4"),(3,"2021-06-01T00:00:00+00:00")]:
            row = list(META)
            row[i] = value
            self.assertIsNone(links.event([(ONE,*row),(TWO,*row)]))

    def test_historical_counterparty_does_not_need_its_own_companyfacts(self):
        entries = {PREV:block(), "CIK"+ONE+".json":primary(ONE, block()),
                   "CIK"+TWO+".json":primary(TWO, block("0000000008-21-000002"), PREV)}
        with archive(entries) as z:
            counts, matches, unresolved = links.scan(z, {ACC})
        self.assertFalse(unresolved)
        self.assertEqual(counts, dict(files=3, companies=2, pages=1, other=0, orphan=0,
                                      orphan_repeats=0, orphan_unique=0, missing=0, duplicates=0))
        self.assertEqual(sorted(matches[ACC]), sorted([(ONE,*META), (TWO,*META)]))
        self.assertEqual(links.event(matches[ACC]), date(2021,5,31))

    def test_distinct_dates_and_conflicting_forms_are_quarantined(self):
        for index, value in enumerate(("10-K/A", "2019-12-31", "2021-06-01", "2021-06-01T04:00:00Z")):
            changed = list(META)
            changed[index] = value
            self.assertIsNone(links.event([(ONE,*META), (TWO,*changed)]))
        late = (*META[:3], "2021-06-01T04:00:00Z")
        self.assertEqual(links.event([(ONE,*late), (TWO,*late)]), date(2021,6,1))
        self.assertIsNone(links.event([(ONE,*META)]))

    def test_do_not_promote_orphan_or_incomplete_history(self):
        with archive({PREV:block()}) as z, self.assertRaisesRegex(ValueError,"Unlisted"):
            links.scan(z, {ACC})
        with archive({"CIK"+ONE+".json":primary(ONE, block(), PREV)}) as z, self.assertRaises(ValueError):
            links.scan(z, {ACC})
        with archive({"CIK"+TWO+".json":primary(TWO, block(), PREV)}) as z, self.assertRaisesRegex(ValueError,"Missing"):
            links.scan(z, {ACC})

    def test_one_owner_repeated_and_one_missing_match(self):
        entries = {PREV:block(), "CIK"+TWO+".json":primary(TWO, block(), PREV)}
        with archive(entries) as z:
            counts, matches, _ = links.scan(z, {ACC})
        self.assertEqual(counts["duplicates"], 1)
        self.assertEqual(matches[ACC], [(TWO,*META)])
        with archive(entries) as z, self.assertRaisesRegex(ValueError, "Missing"):
            links.scan(z, {"0000000003-20-000003"})

    def test_do_not_ignore_new_members_or_modified_placeholders(self):
        for key in ("placeholder.txt", "other.txt"):
            with archive({"CIK"+ONE+".json":primary(ONE, block()), key:"S" * 14}) as z:
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    links.scan(z, {ACC})

    def test_unlisted_duplicate_is_not_a_new_owner_but_a_new_claim_requires_review(self):
        entries = {PREV:block(), "CIK"+TWO+".json":primary(TWO,block())}
        with archive(entries) as z:
            counts, matches, bad = links.scan(z,{ACC})
        self.assertEqual((counts["orphan"],counts["orphan_repeats"],counts["orphan_unique"]),(1,1,0))
        self.assertEqual(matches[ACC],[(TWO,*META)])
        self.assertFalse(bad)
        entries = {PREV:block(), "CIK"+ONE+".json":primary(ONE,block())}
        with archive(entries) as z:
            counts, matches, bad = links.scan(z,{ACC})
        self.assertEqual(counts["orphan_unique"],1)
        self.assertEqual(matches[ACC],[(ONE,*META)])
        self.assertEqual(bad,{ACC})
        with archive(dict(reversed(list(entries.items())))) as z:
            self.assertEqual(links.scan(z,{ACC}),(counts,matches,bad))
