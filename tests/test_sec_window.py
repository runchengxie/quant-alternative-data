"""Every CIK, filing, archive and receipt time used here is SYNTHETIC. Nothing is requested."""
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.request

from src.quant_alternative_data.collection import sec_window
from src.quant_alternative_data.collection.sec_collect import BASE, MANIFEST
from tests.test_sec_collect import entry, old
from tests.test_sec_index import main as main_file, page, row

NONE = dict.fromkeys(("10-K", "10-K/A", "10-Q", "10-Q/A", "8-K", "8-K/A"), 0)


class WindowTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.object(urllib.request.OpenerDirector, "open",
                                       side_effect=AssertionError("network request")))

    def names(self, cik=42):
        return [f"CIK{cik:010d}{end}.json" for end in ("", "-submissions-001", "-submissions-002")]

    def archive(self, cik=42, root=None, received="2026-01-01T00:00:00+00:00", **changes):
        """Write a valid archive, with whole files replaced (or dropped if None) by changes."""
        main, new, older = self.names(cik)
        index = main_file(row(1), row(2, "10-K/A"), row(3, "4"), row(4, "8-K"), cik=str(cik))
        index["filings"]["files"] = [entry(new, 3, "2015-12-31", "2017-01-01"),
                                     entry(older, 1, "2010-01-01", "2014-12-31")]
        site = {main: index, older: page(old(9, 2012)), new: page(
            row(5, "10-Q", filingDate="2015-12-31"), row(6, "10-Q", filingDate="2016-01-01"),
            row(7, "10-Q/A", filingDate="2017-01-01"))}
        keys = {"main": main, "new": new, "older": older}
        site |= {keys[key]: payload for key, payload in changes.items()}
        folder = (root or self.root) / f"CIK{cik:010d}"
        folder.mkdir(parents=True)
        files = {}
        for name, payload in site.items():
            if payload is not None:
                raw = json.dumps(payload).encode()
                (folder / name).write_bytes(raw)
                files[name] = {"url": BASE + name, "sha256": sha256(raw).hexdigest(),
                               "received_at": received}
        self.manifest(folder, cik=f"{cik:010d}", files=files)
        return folder

    def manifest(self, folder, **changes):
        path = folder / MANIFEST
        saved = json.loads(path.read_bytes()) if path.exists() else {}
        path.write_text(json.dumps(saved | changes))

    def audit(self, folder, first=2016, last=2025):
        return sec_window.audit(folder, first, last)

    def assertIssues(self, folder, *messages, years=(2016, 2025)):
        report = self.audit(folder, *years)
        self.assertEqual((report["status"], report["forms"]), ("issues", None))
        self.assertEqual(len(report["issues"]), len(messages), report["issues"])
        for message, issue in zip(messages, report["issues"]):
            self.assertRegex(issue, message)
        return report

    def test_counts_forms_by_filing_date_with_both_edges(self):
        folder = self.archive()
        before = {path: path.read_bytes() for path in folder.iterdir()}
        base = NONE | {"10-K": 1, "10-K/A": 1, "8-K": 1}
        for years, forms, needed in (
                ((2016, 2025), base | {"10-Q": 1, "10-Q/A": 1}, 1),
                ((2015, 2025), base | {"10-Q": 2, "10-Q/A": 1}, 1),
                ((2015, 2015), NONE | {"10-Q": 1}, 1),
                ((2016, 2016), NONE | {"10-Q": 1}, 1), ((2017, 2017), NONE | {"10-Q/A": 1}, 1),
                ((2018, 2023), NONE, 0), ((2010, 2014), NONE | {"10-K": 1}, 1)):
            with self.subTest(years):
                report = self.audit(folder, *years)
                self.assertEqual((report["status"], report["issues"]), ("ok", []))
                self.assertEqual(report["forms"], forms)
                self.assertEqual(report["historical_pages"],
                                 {"listed": 2, "needed": needed, "checked": needed})
        self.assertEqual({path: path.read_bytes() for path in folder.iterdir()}, before)

    def test_merges_repeats_and_reports_conflicts_between_files(self):
        main, new, _ = self.names()
        index = main_file(old(5, 2016), old(6, 2017, form="10-Q"))
        index["filings"]["files"] = [entry(new, 2, "2016-01-01", "2017-12-31")]
        same = self.archive(main=index, new=page(old(5, 2016), old(7, 2016)), older=None)
        self.assertEqual(self.audit(same)["forms"], NONE | {"10-K": 2, "10-Q": 1})
        clash = self.archive(root=self.root / "other", main=index, older=None,
                             new=page(old(5, 2016), old(6, 2016)))
        self.assertIssues(clash, "Conflicting filing 0000000042-24-000006")

    def test_page_outside_the_years_is_optional(self):
        folder = self.archive(older=None)
        self.assertEqual(self.audit(folder)["status"], "ok")
        self.assertIssues(folder, "002.json: needed .* not archived", years=(2014, 2025))

    def test_lists_every_file_problem_at_once(self):
        folder = self.archive()
        _, new, older = self.names()
        (folder / new).write_bytes(b"{}")
        (folder / older).unlink()
        (folder / "notes.txt").touch()
        (folder / ".left.part").touch()
        report = self.assertIssues(folder, "001.json: SHA-256 mismatch",
                                   "002.json: file is missing", "notes.txt: not in the manifest")
        self.assertEqual(report["historical_pages"], {"listed": 2, "needed": 1, "checked": 0})

    def test_page_must_match_count_dates_and_main_list(self):
        good = [old(n, 2016) for n in (5, 6, 7)]
        for number, (rows, message) in enumerate((
                (good[:2], "expected 3 filings, found 2"),
                ([*good[:2], old(7, 2018)], "outside the listed range"),
                ([*good[:2], row(7, "10-K", filingDate="2016-02-30")], "row 3"))):
            with self.subTest(message):
                self.assertIssues(self.archive(root=self.root / str(number), new=page(*rows)),
                                  "001.json: .*" + message)
        self.assertIssues(self.archive(root=self.root / "x", main=main_file(row(1)), older=None),
                          "001.json: not listed in the main file")

    def test_main_file_problems(self):
        main = self.names()[0]
        for number, (payload, messages) in enumerate((
                (None, ["not verified"]), ([], ["^CIK0000000042.json: .*JSON object"]),
                (main_file(row(1), cik="43"), ["belongs to CIK"]))):
            with self.subTest(messages):
                folder = self.archive(root=self.root / str(number), main=payload)
                self.assertIssues(folder, *messages)
        folder = self.archive()
        (folder / main).write_bytes(b"{}")
        self.assertIssues(folder, "SHA-256 mismatch", "not verified")

    def test_index_must_be_received_after_the_last_year(self):
        folder = self.archive(received="2025-12-31T23:59:59+00:00")
        self.assertIssues(folder, "received before 2025 ended")
        self.assertEqual(self.audit(folder, 2016, 2024)["index_received_on"], "2025-12-31")
        self.assertEqual(self.audit(folder, 2016, 2024)["status"], "ok")

    def test_invalid_manifest_or_directory(self):
        folder = self.archive()
        saved = json.loads((folder / MANIFEST).read_bytes())
        older = self.names()[2]
        for change, message in (({"url": BASE}, "URL"), ({"received_at": None}, "UTC"),
                                ({"received_at": "2026-01-01T00:00:00"}, "UTC")):
            with self.subTest(change):
                files = saved["files"] | {older: saved["files"][older] | change}
                self.manifest(folder, files=files)
                self.assertIssues(folder, message)
        self.manifest(folder, files=saved["files"] | {"../x.json": saved["files"][older]})
        self.assertIssues(folder, "unexpected name", "not listed")
        for text in ("{", "[]", '{"cik": "0000000043", "files": {}}'):
            (folder / MANIFEST).write_text(text)
            with self.subTest(text):
                self.assertIssues(folder, "^collection.manifest: ")
        (folder / MANIFEST).unlink()
        self.assertIssues(folder, "collection.manifest: file is missing")
        for path in (self.root, self.root / "CIK0000000099"):
            self.assertIssues(path, "expected an existing")
        self.assertFalse((self.root / "CIK0000000099").exists())

    def run_main(self, *argv):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            try:
                code = sec_window.main(list(map(str, argv)))
            except SystemExit as stopped:
                code = stopped.code
        return code, output.getvalue()

    def test_command_line_keeps_good_issuers_beside_bad_ones(self):
        years = "--from-year", 2016, "--to-year", 2025
        good, bad = self.archive(42), self.archive(43, new=None)
        code, output = self.run_main(*years, good)
        self.assertEqual((code, json.loads(output)["ok"]), (0, 1))
        code, output = self.run_main(*years, bad, self.root / "absent", good)
        report = json.loads(output)
        self.assertEqual((code, report["ok"], report["with_issues"]), (1, 1, 2))
        self.assertEqual([(i["cik"], i["status"]) for i in report["issuers"]],
                         [("0000000043", "issues"), (None, "issues"), ("0000000042", "ok")])
        code, output = self.run_main(*years, good, good)
        self.assertEqual((code, json.loads(output)["with_issues"]), (1, 2))
        for argv in (("--from-year", 2020, "--to-year", 2019, good),
                     ("--from-year", 1992, "--to-year", 2019, good), years):
            self.assertEqual(self.run_main(*argv), (2, ""))


if __name__ == "__main__":
    unittest.main()
