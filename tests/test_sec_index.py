"""Every CIK, accession number, date and document name used here is SYNTHETIC."""
import json
import unittest

from src.quant_alternative_data.processing.sec_index import parse

CIK = "0000000042"


def row(n, form="10-K", **changes):
    return {"accessionNumber": f"0000000042-24-{n:06d}", "filingDate": "2024-02-01",
            "reportDate": "2023-12-31", "acceptanceDateTime": f"2024-02-01T16:00:{n:02d}.000Z",
            "form": form, "primaryDocument": f"doc{n}.htm", "size": 100} | changes


def page(*rows):
    return {name: [r[name] for r in rows] for name in row(1)}


def main(*rows, cik="42"):
    return {"cik": cik, "filings": {"recent": page(*rows), "files": []}}


class SecIndexTests(unittest.TestCase):
    def test_main_and_historical_files_give_the_same_flat_records(self):
        rows = [row(3, "8-K"), row(1), row(2, "10-Q")]
        records = parse(main(*rows), 42)
        self.assertEqual(records[0], {
            "cik": CIK, "accession_number": "0000000042-24-000001", "form": "10-K",
            "filing_date": "2024-02-01", "report_date": "2023-12-31",
            "acceptance_datetime": "2024-02-01T16:00:01.000Z", "primary_document": "doc1.htm"})
        self.assertEqual([r["form"] for r in records], ["10-K", "10-Q", "8-K"])
        self.assertEqual(parse(page(*rows[::-1]), CIK), records)
        self.assertEqual(parse(json.dumps(page(*rows)).encode(), "42"), records)
        self.assertEqual(json.loads(json.dumps(records)), records)

    def test_keeps_amendments_and_skips_other_forms(self):
        forms = ["10-K", "10-K/A", "10-K/A", "10-Q/A", "8-K/A", "4", "10-KT", "10-K405"]
        records = parse(page(*(row(n, form) for n, form in enumerate(forms))), CIK)
        self.assertEqual([r["form"] for r in records], forms[:5])

    def test_merges_identical_rows_and_rejects_conflicts(self):
        self.assertEqual(len(parse(page(row(1), row(2), row(1)), CIK)), 2)
        for change in ({"form": "10-K/A"}, {"form": "4"}, {"size": 101}):
            with self.subTest(change), self.assertRaisesRegex(ValueError, "row 2: conflicting"):
                parse(page(row(1), row(1, **change)), CIK)

    def test_sorts_by_time_and_accession(self):
        same = "2024-02-01T16:00:05Z"
        records = parse(page(row(9, acceptanceDateTime="2024-02-01T16:00:05.500Z"),
                             row(8, acceptanceDateTime=same), row(7, acceptanceDateTime=same)), CIK)
        self.assertEqual([r["primary_document"] for r in records],
                         ["doc7.htm", "doc8.htm", "doc9.htm"])

    def test_empty_values_and_subfolders_are_kept(self):
        first, second = parse(page(row(1, reportDate="", primaryDocument=""),
                                   row(2, primaryDocument="sub/doc_2-a.htm")), CIK)
        self.assertEqual((first["report_date"], first["primary_document"]), ("", ""))
        self.assertEqual(second["primary_document"], "sub/doc_2-a.htm")
        self.assertEqual(parse(page(), CIK), [])

    def test_rejects_bad_values(self):
        cases = {
            "accessionNumber": ["000000004224000001", "0000000042-24-000001\n", None],
            "filingDate": ["", "20240201", "2024-02-30", None],
            "reportDate": ["2024-13-01", None],
            "acceptanceDateTime": ["", "2024-02-01", "2024-02-01T25:00:00Z",
                                   "2024-02-01T16:00:00"],
            "form": ["", "10-k", " 10-K", None],
            "primaryDocument": ["../a.htm", "/a.htm", "a//b.htm", "a/../b.htm", "a\\b.htm",
                                "https://x/a.htm", "a.htm?x", "a.htm\n", "%2e%2e/a.htm", None],
        }
        for name, values in cases.items():
            for value in values:
                with self.subTest(name=name, value=value), self.assertRaisesRegex(
                        ValueError, "row 1"):
                    parse(page(row(1, **{name: value})), CIK)

    def test_rejects_bad_structure(self):
        good = page(row(1))
        for payload in (
                None, [], "{", {}, {"cik": "42", "filings": None},
                {"cik": "42", "filings": {"recent": []}}, {"filings": {"recent": good}},
                good | {"filings": {"recent": good}}, main(row(1), cik="43"),
                good | {"form": ["10-K", "10-K"]}, good | {"size": []}, good | {"size": "1"},
                {k: v for k, v in good.items() if k != "reportDate"}):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                parse(payload, CIK)

    def test_rejects_bad_cik(self):
        for cik in (None, "", 0, -1, True, 42.0, "CIK42", "12345678901", "４２"):
            with self.subTest(cik=cik), self.assertRaisesRegex(ValueError, "invalid CIK"):
                parse(page(row(1)), cik)


if __name__ == "__main__":
    unittest.main()
