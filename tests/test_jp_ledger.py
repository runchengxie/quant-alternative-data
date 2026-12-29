"""Synthetic Japanese daily lists. No credentials or real identifiers."""

import copy
import json
import unittest
from datetime import date
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from src.quant_alternative_data.evaluation import jp_ledger as jp

COMPANIES = {"E00001": "00010", "E00002": "11A20"}


def filing(doc="S1000001", day="2023-06-30", **overrides):
    row = {
        "seqNumber": 1,
        "docTypeCode": "120",
        "docID": doc,
        "edinetCode": "E00001",
        "secCode": "00010",
        "ordinanceCode": "010",
        "formCode": "030000",
        "periodStart": "2022-04-01",
        "periodEnd": "2023-03-31",
        "parentDocID": None,
        "submitDateTime": day + " 13:20",
        "withdrawalStatus": "0",
        "disclosureStatus": "0",
        "docInfoEditStatus": "0",
        "pdfFlag": "1",
        "xbrlFlag": "1",
    }
    return {**row, **overrides}


def correction(doc="S2000001", day="2024-06-29", parent="S1000001", **overrides):
    return filing(
        doc,
        day,
        docTypeCode="130",
        formCode="030001",
        parentDocID=parent,
        periodEnd=None,
        periodStart=None,
        **overrides,
    )


def daily(day, *rows):
    return {
        "metadata": {
            "parameter": {"date": day, "type": "2"},
            "resultset": {"count": len(rows)},
            "status": "200",
            "message": "OK",
        },
        "results": list(rows),
    }


def summary(*rows, end="2026-12-28"):
    book = jp.Ledger(COMPANIES)
    for row in rows:
        day = row["submitDateTime"][:10]
        book.receive(day, daily(day, row))
    return book.summarize(date.fromisoformat(end))


class LedgerTest(unittest.TestCase):
    def test_publish_only_whitelisted_integer_totals(self):
        data = summary(filing())
        data["totals"].update(directory=2, index_bytes=1024, report_bytes=10)
        data["pilot"] = {
            "pairs": 1,
            "issuers": 1,
            "domestic": 1,
            "ifrs": 0,
            "us": 0,
            "consolidated": 0,
            "standalone": 1,
            "complete": 1,
            "facts": 3,
            "doc": "S1000001",
        }
        data["calendar"][0]["code"] = "E00001"
        raw = jp.public_counts(data)
        self.assertTrue(raw.startswith("export const japan = "))
        self.assertNotIn("E00001", raw)
        self.assertNotIn("S1000001", raw)
        for bad in (True, "1", -1, 1.0, None, 10**11):
            data["fiscal"][0]["eligible"] = bad
            with self.assertRaises(ValueError):
                jp.public_counts(data)

    def test_minute_cutoffs_and_change_of_hours(self):
        for y, stamp, bucket in [
            (2023, "08:59", "pre_open"),
            (2023, "09:00", "pre_close"),
            (2023, "15:00", "after"),
            (2024, "10:00", "weekend"),
            (2025, "15:29", "pre_close"),
            (2025, "15:30", "after"),
        ]:
            with self.subTest(year=y, minute=stamp):
                row = filing(
                    periodStart=f"{y - 1}-04-01", periodEnd=f"{y}-03-31", submitDateTime=f"{y}-06-30 {stamp}"
                )
                year = summary(row)["fiscal"][y - 2016]
                self.assertEqual(1, year[bucket])
                self.assertEqual(1, year["march_only"])

    def test_day_91_changes_membership_not_the_period(self):
        data = summary(filing(), correction(), correction("S2000002", day="2024-06-30"))
        self.assertEqual(
            (1, 2, 1), (data["totals"]["eligible"], data["links"]["matched"], data["links"]["affected"])
        )
        year = data["fiscal"][7]
        self.assertEqual(
            (2023, 1, 0, 1, 1, 1, 1),
            tuple(
                year[k]
                for k in ("year", "standard", "day90", "month3", "month_only", "followed", "changed365")
            ),
        )
        self.assertEqual(1, year["march_only"])
        self.assertEqual(2, data["calendar"][8]["amendments"])
        self.assertEqual(0, data["calendar"][7]["amendments"])

    def test_calendar_month_can_end_earlier(self):
        first = filing(day="2023-03-01", periodStart="2021-12-01", periodEnd="2022-11-30")
        self.assertEqual(date(2023, 2, 28), jp.three_months(date(2022, 11, 30)))
        self.assertEqual(0, summary(first)["fiscal"][6]["day90"])
        # January 31 to April 30 is 89 days in 2023.
        second = filing(day="2023-05-01", periodStart="2022-02-01", periodEnd="2023-01-31")
        year = summary(second)["fiscal"][7]
        self.assertEqual((1, 0), (year["day_only"], year["month3"]))
        self.assertEqual(0, summary(second, end="2023-08-31")["fiscal"][7]["followed"])

    def test_duplicate_document_and_two_distinct_ends_do_not_get_two_votes(self):
        repeat = filing(docInfoEditStatus="1")
        another = filing("S1000002", "2023-12-15", periodEnd="2023-09-30", periodStart="2023-04-01")
        year = summary(filing(), repeat)["fiscal"][7]
        self.assertEqual((1, 1, 0), (year["eligible"], year["repeated"], year["standard"]))
        year = summary(filing(), another)["fiscal"][7]
        self.assertEqual(
            (2, 2, 1, 1, 0), tuple(year[k] for k in ("eligible", "periods", "issuers", "multiple", "unique"))
        )
        with self.assertRaises(ValueError):
            summary(filing(), filing())

    def test_explicit_parent_and_issuer_required(self):
        corrections = [
            correction(parent=None),
            correction("S2000002", parent="S1111111"),
            correction("S2000003", edinetCode="E00002"),
            correction("S2000004", day="2023-06-29"),
            correction("S2000005", secCode=None),
            correction("S2000006", day="2024-06-30"),
        ]
        data = summary(filing(), *corrections)
        links = data["links"]
        self.assertEqual(
            (2, 1, 1, 2, 1),
            tuple(links[k] for k in ("unresolved", "issuer", "earlier", "matched", "code_change")),
        )
        self.assertEqual(1, data["fiscal"][7]["changed365"])
        self.assertEqual(0, summary(filing(), corrections[-1])["fiscal"][7]["changed365"])

    def test_equal_repeats_do_not_inflate_corrections_or_signals(self):
        data = summary(filing(), correction(docInfoEditStatus="2"), correction(docInfoEditStatus="1"))
        self.assertEqual(1, data["links"]["matched"])
        self.assertEqual(1, data["links"]["repeats"])
        self.assertEqual(1, data["fiscal"][7]["changed365"])
        different = summary(filing(), correction(), correction(parent="S1999999"))
        self.assertEqual(1, different["links"]["ambiguous"])
        self.assertEqual(0, different["links"]["matched"])
        opposite = summary(filing(), correction(submitDateTime="2023-06-30 12:59"))
        self.assertEqual(1, opposite["links"]["earlier"])

    def test_eligibility_gates_and_short_stub_period(self):
        changes = {
            "docInfoEditStatus": "2",
            "disclosureStatus": "1",
            "withdrawalStatus": "1",
            "formCode": "080000",
            "ordinanceCode": "030",
            "secCode": "00020",
            "edinetCode": "E00009",
            "xbrlFlag": "0",
            "pdfFlag": "0",
        }
        for field, value in changes.items():
            with self.subTest(field=field):
                self.assertEqual(0, summary(filing(**{field: value}))["totals"]["eligible"])
        year = summary(filing(periodStart="2023-01-01"))["fiscal"][7]
        self.assertEqual((1, 0), (year["unique"], year["standard"]))
        self.assertEqual(1, summary(filing(secCode="11A20", edinetCode="E00002"))["totals"]["eligible"])

    def test_nonconsecutive_sequence_is_valid_but_bad_metadata_is_not(self):
        day = "2023-06-30"
        raw = daily(day, filing(seqNumber=5), filing("S1000002", seqNumber=8))
        book = jp.Ledger(COMPANIES)
        book.receive(day, raw)
        for parts, bad in [
            (("metadata", "parameter", "date"), "2022-06-30"),
            (("metadata", "resultset", "count"), 1),
            (("metadata", "status"), "429"),
            (("results", 1, "seqNumber"), 5),
            (("results", 1, "submitDateTime"), "2023-04-31 10:09"),
            (("results", 1, "docID"), "../other"),
        ]:
            row = data = copy.deepcopy(raw)
            for part in parts[:-1]:
                row = row[part]
            row[parts[-1]] = bad
            with self.assertRaises(ValueError):
                jp.Ledger(COMPANIES).receive(day, data)

    def test_receipt_endpoint_hash_bytes_and_clock(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            blob = folder / "data.json"
            file = folder / "data.receipt"
            blob.write_bytes(b"{}")
            info = {
                "endpoint": "x",
                "received_at": "2026-12-29T02:00:00+00:00",
                "size": 2,
                "sha256": sha256(b"{}").hexdigest(),
            }
            file.write_text(json.dumps(info))
            scan = jp.Inputs()
            self.assertEqual(b"{}", scan.checked(blob, file, "x", "2026-12-28"))
            for key, value in (
                ("size", 1),
                ("sha256", "0" * 64),
                ("endpoint", "other"),
                ("received_at", "2026-12-27T11:00:00Z"),
                ("received_at", "2026-12-29T02:00:00"),
            ):
                file.write_text(json.dumps({**info, key: value}))
                with self.assertRaises(ValueError):
                    scan.checked(blob, file, "x", "2026-12-28")
            file.write_text(json.dumps(info))
            alias = folder / "alias"
            alias.symlink_to(blob)
            with self.assertRaises(ValueError):
                scan.checked(alias, file, "x", "2026-12-28")

    def test_replay_matches_only_complete_intake(self):
        data = summary(filing())
        totals = data["totals"]
        totals["days"] = 3652
        status = {
            **totals,
            "state": "complete",
            "date": "2026-12-28",
            "total_days": 3652,
            "pairs": 99,
            "review": 0,
            "utc": "2026-12-29T02:00:00Z",
        }
        logs = jp.Inputs()
        logs.times.append(jp.datetime.fromisoformat("2026-12-29T01:00:00Z"))
        jp.reconcile(status, data, 99, [logs])
        for key, value in [
            ("days", 3651),
            ("pairs", 100),
            ("review", 1),
            ("state", "running"),
            ("eligible", 2),
            ("utc", "2026-12-28T12:00:00Z"),
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                jp.reconcile({**status, key: value}, data, 99, [logs])

    def test_contiguous_window_and_changed_daily_body(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            folder = root / "index"
            folder.mkdir()
            start, end = date(2023, 6, 30), date(2023, 7, 1)
            previous = None
            for last in (end, start):
                day = last.isoformat()
                payload = daily(day, filing()) if last == start else daily(day)
                data = json.dumps(payload).encode()
                (folder / f"{day}.json").write_bytes(data)
                info = {
                    "endpoint": f"documents.json?date={day}&type=2",
                    "received_at": "2026-12-29T00:00:00Z",
                    "size": len(data),
                    "sha256": sha256(data).hexdigest(),
                }
                (folder / f"{day}.receipt").write_text(json.dumps(info))
                if last == end:
                    with self.assertRaises(ValueError):
                        jp.scan(root, COMPANIES, start, end)
            for _ in range(2):
                book, inputs = jp.scan(root, COMPANIES, start, end)
                digest = inputs.seal.hexdigest()
                if previous:
                    self.assertEqual(previous, digest)
                self.assertEqual(["S1000001"], list(book.selected))
                previous = digest
            (folder / "2023-07-01.json").write_text("{}")
            with self.assertRaises(ValueError):
                jp.scan(root, COMPANIES, start, end)

    def test_java_comparison_catches_substitution_and_boolean_change(self):
        from io import StringIO

        book = jp.Ledger(COMPANIES)
        day = "2023-06-30"
        book.receive(day, daily(day, filing()))
        text = (
            "2023,1,1,1,0,1,0,0,0\nlinks,0,0,0,0,0,0,0,0\n"
            "doc,issuer,start,end,filed,minute,clock,changed,unique,standard,day90,month3,followed,changed365\n"
            "S1000001,E00001,2022-04-01,2023-03-31,2023-06-30,13:20,pre_close,,true,true,false,true,true,false\n"
        )
        jp.check_timing(book, StringIO(text))
        for replacement in (
            text.replace("E00001", "E00002"),
            text.replace("false", "true"),
            text.replace("links,0", "links,1"),
            text.splitlines()[0],
            text + text,
        ):
            with self.assertRaises(ValueError):
                jp.check_timing(book, StringIO(replacement))
