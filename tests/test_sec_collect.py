"""Every CIK, filing, identity and response used here is SYNTHETIC. Nothing is requested."""
import contextlib
from email.message import Message
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.request
from urllib.response import addinfourl

from src.quant_alternative_data.collection import sec_collect
from tests.test_sec_index import CIK, main as main_file, page, row

IDENTITY = "Synthetic Research test@example.invalid"
MAIN, OLD, OLDER = (f"CIK{CIK}{end}.json" for end in ("", "-submissions-001", "-submissions-002"))


def old(n, year, **changes):
    return row(n, filingDate=f"{year}-02-01", **changes)


def entry(name, count, first, last):
    return {"name": name, "filingCount": count, "filingFrom": first, "filingTo": last}


class CollectTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.folder = self.root / f"CIK{CIK}"
        self.index = main_file(row(1))
        self.index["filings"]["files"] = [entry(OLD, 2, "2015-01-01", "2016-12-31"),
                                          entry(OLDER, 1, "2010-01-01", "2014-12-31")]
        self.site = {MAIN: self.index, OLD: page(old(2, 2015), old(3, 2016)),
                     OLDER: page(old(4, 2012))}
        self.queue, self.requests, self.now, self.sleeps = [], [], 100.0, []
        test = self

        def https_open(handler, request):
            test.requests.append((request.full_url, request.get_header("User-agent"), test.now))
            reply = test.queue.pop(0) if test.queue else 200
            if isinstance(reply, Exception):
                raise reply
            status, headers = reply if isinstance(reply, tuple) else (reply, {})
            message = Message()
            for name, value in headers.items():
                message[name] = value
            body = json.dumps(test.site[request.full_url.rsplit("/", 1)[1]]).encode()
            response = addinfourl(io.BytesIO(body), message, request.full_url, status)
            response.msg = "synthetic"
            return response

        def sleep(seconds):
            test.sleeps.append(seconds)
            test.now += seconds

        self.enterContext(patch.object(urllib.request.HTTPSHandler, "https_open", https_open))
        self.enterContext(patch.object(sec_collect.time, "sleep", sleep))
        self.enterContext(patch.object(sec_collect.time, "monotonic", lambda: test.now))

    def collect(self, first=2016, last=2025, cik="42", root=None, identity=IDENTITY):
        return sec_collect.collect(cik, first, last, root or self.root, identity)

    def names(self):
        return [url.rsplit("/", 1)[1] for url, _, _ in self.requests]

    def test_collects_overlapping_pages_then_resumes_without_requests(self):
        result = self.collect()
        self.assertEqual((result["files"], result["downloaded"]), ([MAIN, OLD], 2))
        self.assertEqual((result["historical_pages_outside_years"],
                          result["indexed_filings_all_years"]), (1, 3))
        self.assertEqual([r[:2] for r in self.requests], [
            (f"https://data.sec.gov/submissions/{name}", IDENTITY) for name in (MAIN, OLD)])
        self.assertGreaterEqual(self.requests[1][2] - self.requests[0][2], 1)
        self.assertEqual(self.collect()["downloaded"], 0)
        self.assertEqual(self.collect(2014)["downloaded"], 1)
        self.assertEqual(self.names(), [MAIN, OLD, OLDER])
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()),
                         sorted([MAIN, OLD, OLDER, sec_collect.MANIFEST]))
        self.assertNotIn("example.invalid", (self.folder / sec_collect.MANIFEST).read_text())

    def test_year_overlap_includes_both_edges(self):
        for years, files in (((2017, 2025), [MAIN]), ((2016, 2016), [MAIN, OLD]),
                             ((1993, 2010), [MAIN, OLDER]), ((1993, 2009), [MAIN])):
            with self.subTest(years):
                self.assertEqual(self.collect(*years)["files"], files)

    def test_resumes_after_failure_and_interrupted_write(self):
        self.queue = [200, 403]
        with self.assertRaisesRegex(ValueError, "HTTP 403, not retried"):
            self.collect()
        self.assertEqual(self.names(), [MAIN, OLD])
        real, calls = os.replace, []

        def crash(source, target):
            calls.append(target)
            if len(calls) == 2:
                raise KeyboardInterrupt
            real(source, target)

        with patch.object(sec_collect.os, "replace", crash), self.assertRaises(KeyboardInterrupt):
            self.collect()
        self.assertFalse((self.folder / OLD).exists())
        self.assertEqual(list(self.folder.glob(".*")), [])
        self.assertEqual(self.collect()["downloaded"], 1)
        self.assertEqual(self.names(), [MAIN, OLD, OLD, OLD])

    def test_refuses_changed_or_unlisted_files(self):
        self.collect()
        for name in (OLD, OLDER):
            (self.folder / name).write_bytes(b"{}")
            with self.subTest(name), self.assertRaisesRegex(ValueError, "Refusing"):
                self.collect(2010)
            self.assertEqual((self.folder / name).read_bytes(), b"{}")
            (self.folder / name).unlink()
            self.collect(2010 if name == OLDER else 2016)

    def test_refuses_invalid_manifest(self):
        self.collect()
        for text in ("{", "[]", '{"cik": "0000000043", "files": {}}',
                     f'{{"cik": "{CIK}", "files": {{"{MAIN}": {{}}}}}}'):
            (self.folder / sec_collect.MANIFEST).write_text(text)
            with self.subTest(text), self.assertRaises(ValueError):
                self.collect()

    def test_retries_are_bounded_and_delayed(self):
        self.queue = [(429, {"Retry-After": "30"}), TimeoutError(), (200, {"Content-Length": "1"})]
        self.assertEqual(self.collect(2017)["downloaded"], 1)
        times = [r[2] for r in self.requests]
        self.assertEqual([b - a for a, b in zip(times, times[1:])], [30, 4, 8])
        self.requests.clear()
        self.queue = [503] * 9
        with self.assertRaisesRegex(ValueError, "HTTP 503 after 4 attempts"):
            self.collect()
        self.assertEqual(len(self.requests), 4)

    def test_stops_at_once_on_denial_redirect_or_long_wait(self):
        for reply in (403, 404, 204, (302, {"Location": "https://data.sec.gov/other"}),
                      (301, {"Location": "https://elsewhere.invalid/"}),
                      (429, {"Retry-After": "61"}),
                      (503, {"Retry-After": "Fri, 25 Dec 2026 00:00:00 GMT"})):
            self.queue, self.requests = [reply], []
            with self.subTest(reply), self.assertRaises(ValueError):
                self.collect()
            self.assertEqual(len(self.requests), 1)
            self.assertFalse((self.folder / MAIN).exists())

    def test_rejects_oversized_response(self):
        with patch.object(sec_collect, "MAX_BYTES", 10), self.assertRaisesRegex(
                ValueError, "too large"):
            self.collect()

    def test_bad_main_file_is_not_archived(self):
        good = entry(OLD, 2, "2015-01-01", "2016-12-31")
        for files in (None, [None], [good, good], [good | {"name": "../x.json"}],
                      [good | {"name": "CIK0000000043-submissions-001.json"}],
                      [good | {"filingCount": True}], [good | {"filingCount": 0}],
                      [good | {"filingFrom": "2017-01-01"}], [good | {"filingTo": "20161231"}]):
            self.index["filings"]["files"] = files
            with self.subTest(files), self.assertRaises(ValueError):
                self.collect()
        for payload in (main_file(row(1), cik="43"), page(row(1)), []):
            self.site[MAIN] = payload
            with self.subTest(payload), self.assertRaises(ValueError):
                self.collect()
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_bad_page_is_not_archived(self):
        for payload in (page(old(2, 2015)), page(old(2, 2015), old(3, 2017)),
                        page(old(2, 2014), old(3, 2016)),
                        page(old(2, 2015), row(3, "4", filingDate="2016")),
                        main_file(old(2, 2015), old(3, 2016))):
            self.site[OLD] = payload
            with self.subTest(payload), self.assertRaises(ValueError):
                self.collect()
            self.assertFalse((self.folder / OLD).exists())

    def test_conflict_between_files_fails(self):
        self.site[OLD] = page(old(1, 2015), old(3, 2016))
        with self.assertRaisesRegex(ValueError, "Conflicting filing"):
            self.collect()

    def test_bad_settings_make_no_request(self):
        checkout = self.root / "checkout"
        (checkout / ".git").mkdir(parents=True)
        linked = self.root / "linked"
        linked.mkdir()
        (linked / f"CIK{CIK}").symlink_to(checkout, target_is_directory=True)
        for options in (
                *({"identity": i} for i in (None, "", "Name", "a@b.invalid",
                                            "A a@b.c\nX: y", "A \x00@b.c", "Näme a@b.invalid", "A  a@b.invalid")),
                *({"cik": c} for c in ("", "0", "../1", "12345678901")),
                {"first": 2020, "last": 2019}, {"first": 1992},
                *({"root": r} for r in (Path("relative"), sec_collect.REPO / "out", checkout,
                                        linked))):
            with self.subTest(options), self.assertRaises(ValueError):
                self.collect(**options)
        self.assertEqual(self.requests, [])
        self.assertFalse((sec_collect.REPO / "out").exists())

    def test_command_line_reads_identity_only_from_environment(self):
        argv = ["--cik", "42", "--from-year", "2016", "--to-year", "2025",
                "--archive", str(self.root)]
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            with patch.dict(os.environ, {"SEC_IDENTITY": IDENTITY}):
                sec_collect.main(argv)
            with patch.dict(os.environ), self.assertRaises(SystemExit) as stopped:
                os.environ.pop("SEC_IDENTITY", None)
                sec_collect.main(argv)
        self.assertEqual((json.loads(output.getvalue())["downloaded"], stopped.exception.code),
                         (2, 2))
        self.assertIn("SEC_IDENTITY", errors.getvalue())
        self.assertNotIn(IDENTITY, output.getvalue() + errors.getvalue())


if __name__ == "__main__":
    unittest.main()
