"""Every issuer, announcement and response used here is SYNTHETIC. No network access."""
from contextlib import closing, redirect_stderr, redirect_stdout
from datetime import date, datetime
from email.message import Message
from http.client import IncompleteRead
import io
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs
import urllib.request
from urllib.response import addinfourl

from src.quant_alternative_data.collection import cn_collect
from src.quant_alternative_data.collection.archive import NoRedirect
from src.quant_alternative_data.collection.cn_collect import CHINA, URL, build_form, collect
from src.quant_alternative_data.processing.filings import ingest

DATES = date(2020, 1, 1), date(2020, 12, 31)
FORM = build_form("000001", "synthetic1", *DATES)
TIME = int(datetime(2020, 4, 1, tzinfo=CHINA).timestamp() * 1000)


def record(number, **changes):
    return dict(dict(announcementId=str(number), secCode="000001", orgId="synthetic1",
                     announcementTitle="合成年度报告", announcementTime=TIME,
                     adjunctUrl=f"finalpage/2020-04-01/{number}.PDF"), **changes)


def body(total, page=1, **changes):
    first = (page - 1) * 30 + 1
    return json.dumps(dict(dict(
        totalAnnouncement=total, totalRecordNum=total, hasMore=page * 30 < total,
        announcements=[record(n) for n in range(first, min(first + 30, total + 1))]),
        **changes)).encode()


def http_error(code):
    return HTTPError(URL, code, "synthetic", Message(), io.BytesIO())


class Response(io.BytesIO):
    status = 200


class Opener:
    """Replay scripted replies and record the requested pages."""
    def __init__(self, *replies):
        self.replies, self.pages, self.requests = list(replies), [], []

    def open(self, request, timeout):
        self.requests.append(request)
        self.pages.append(int(parse_qs(request.data.decode())["pageNum"][0]))
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return Response(reply)


class CollectTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "archive"
        self.delays = []

    def run_with(self, *replies, form=FORM):
        self.opener = Opener(*replies)
        return collect(form, self.out, self.opener, self.delays.append)

    def names(self):
        return sorted(path.name for path in self.out.iterdir())

    def assertStops(self, message, *replies, **options):
        with self.assertRaisesRegex(ValueError, message):
            self.run_with(*replies, **options)

    def test_raw_pages_are_archived_and_importable(self):
        pages = [body(61, n) for n in (1, 2, 3)]
        result = self.run_with(*pages)
        self.assertEqual((result["total"], result["security_codes"]), (61, ["000001"]))
        self.assertEqual((self.opener.pages, self.delays), ([1, 2, 3], [2, 2]))
        files = [self.out / f"page-000{n}.json" for n in (1, 2, 3)]
        self.assertEqual([path.read_bytes() for path in files], pages)
        self.assertEqual(self.names(), ["complete.json", *(p.name for p in files), "request.json"])
        with closing(sqlite3.connect(":memory:")) as db:
            self.assertEqual(ingest(db, files)["inserted"], 61)

    def test_request_names_one_stock_category_and_interval(self):
        self.run_with(body(1))
        request, = self.opener.requests
        fields = parse_qs(request.data.decode())
        self.assertEqual((request.full_url, request.get_method()), (URL, "POST"))
        self.assertEqual([fields[key] for key in ("stock", "category", "seDate", "pageSize")],
                         [["000001,synthetic1"], ["category_ndbg_szsh"],
                          ["2020-01-01~2020-12-31"], ["30"]])

    def test_completed_archive_is_checked_without_requests(self):
        for total in (0, 30):
            with self.subTest(total=total):
                self.out = self.out.with_name(f"archive{total}")
                result = self.run_with(body(total))
                self.assertEqual(self.run_with(), result)
        (self.out / "page-0001.json").write_bytes(body(30) + b" ")
        self.assertStops("do not match complete.json")
        (self.out / "page-0001.json").unlink()
        self.assertStops("missing page-0001.json")

    def test_server_requested_backoff_stops_batch(self):
        failure = http_error(503)
        failure.headers["Retry-After"] = "300"
        self.assertStops("Retry-After", failure, body(1))
        self.assertEqual(self.opener.pages, [1])

    def test_resume_requests_only_missing_pages(self):
        self.assertStops("HTTP 403", body(61), http_error(403))
        self.assertEqual(self.names(), ["page-0001.json", "request.json"])
        (self.out / ".partial-crash").write_bytes(b"half")
        self.run_with(body(61, 2), body(61, 3))
        self.assertEqual(self.opener.pages, [2, 3])

    def test_resume_rejects_changed_source_or_damaged_page(self):
        self.assertStops("HTTP 403", body(31), http_error(403))
        self.assertStops("total changed from 31 to 32", body(32, 2))
        self.assertNotIn("page-0002.json", self.names())
        (self.out / "page-0001.json").write_bytes(b"{")
        self.assertStops("Page 1")
        self.assertEqual(self.opener.pages, [])

    def test_transient_errors_are_retried_with_delays(self):
        self.run_with(http_error(503), IncompleteRead(b""), body(1))
        self.assertEqual((self.opener.pages, self.delays), ([1, 1, 1], [5, 20]))

    def test_retries_are_bounded(self):
        for error in (http_error(500), URLError("synthetic"), TimeoutError()):
            with self.subTest(error=error):
                self.assertStops("gave up", error, error, error, body(1))
                self.assertEqual(len(self.opener.pages), 3)

    def test_refusals_and_non_json_stop_at_once(self):
        for reply in (http_error(403), http_error(429), http_error(404), b"", b"<html>"):
            with self.subTest(reply=reply):
                self.assertStops("Page 1", reply, body(1))
                self.assertEqual((len(self.opener.pages), self.delays), (1, []))
        self.assertEqual(self.names(), ["request.json"])

    def test_redirect_is_not_followed(self):
        visited = []

        class FakeHTTPS(urllib.request.HTTPSHandler):
            def https_open(self, request):
                visited.append(request.full_url)
                headers = Message()
                headers["Location"] = "https://example.org/"
                response = addinfourl(io.BytesIO(), headers, request.full_url, status)
                response.msg = "synthetic"
                return response

        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status), self.assertRaises(ValueError):
                opener = urllib.request.build_opener(NoRedirect, FakeHTTPS)
                collect(FORM, self.out, opener, self.fail)
        self.assertEqual(visited, [URL] * 5)

    def test_inconsistent_page_is_not_saved(self):
        good = [record(n) for n in range(1, 31)]
        late = int(datetime(2021, 1, 1, tzinfo=CHINA).timestamp() * 1000)
        early = int(datetime(2020, 1, 1, tzinfo=CHINA).timestamp() * 1000) - 1
        cases = (
            ("duplicate", body(2, announcements=[record(1), record(1)])),
            ("record count", body(31, announcements=good[:-1])),
            ("hasMore", body(31, hasMore=False)),
            ("hasMore", body(1, hasMore=None)),
            ("missing or excessive total", body(1, totalAnnouncement=None, totalRecordNum=None)),
            ("excessive total", body(3001)),
            ("another issuer", body(1, announcements=[record(1, orgId="other")])),
            ("another issuer", body(1, announcements=[record(1, orgId=None, secCode="000002")])),
            ("outside the dates", body(1, announcements=[record(1, announcementTime=late)])),
            ("outside the dates", body(1, announcements=[record(1, announcementTime=early)])),
            ("adjunctUrl", body(1, announcements=[record(1, adjunctUrl="a.html")])),
            ("explicit zero", body(5, announcements=[])),
        )
        for message, reply in cases:
            with self.subTest(message=message):
                self.assertStops(message, reply)
                self.assertEqual(self.names(), ["request.json"])

    def test_later_page_cannot_repeat_an_earlier_id(self):
        self.assertStops("duplicate", body(31), body(31, 2, announcements=[record(1)]))
        self.assertNotIn("page-0002.json", self.names())

    def test_other_code_of_same_issuer_is_kept_and_reported(self):
        records = [record(1), record(2, secCode="200001")]
        self.assertEqual(self.run_with(body(2, announcements=records))["security_codes"],
                         ["000001", "200001"])

    def test_output_is_bound_to_one_request_and_outside_git(self):
        self.run_with(body(1))
        self.assertStops("different request", form=build_form("000002", "synthetic1", *DATES))
        foreign = self.out.with_name("foreign")
        foreign.mkdir()
        (foreign / "notes.txt").touch()
        checkout = self.out.with_name("checkout")
        (checkout / ".git").mkdir(parents=True)
        source = Path(cn_collect.__file__).resolve().parents[2]
        for output, message in ((foreign, "not empty"), (checkout / "new", "outside any Git"),
                                (source / "new", "outside any Git"), (Path("new"), "absolute")):
            with self.subTest(output=output):
                self.out = output
                self.assertStops(message)
        self.assertFalse((checkout / "new").exists() or (source / "new").exists())

    def test_symlink_and_extra_pages_are_rejected(self):
        self.run_with(body(1))
        (self.out / "page-0003.json").touch()
        self.assertStops("unexpected pages")
        (self.out / "page-0003.json").unlink()
        page = self.out / "page-0001.json"
        page.rename(self.out.with_name("moved"))
        page.symlink_to(self.out.with_name("moved"))
        self.assertStops("Not a regular file")

    def test_failed_write_leaves_no_partial_page(self):
        self.assertStops("HTTP 403", http_error(403))
        with patch.object(cn_collect.os, "fsync", side_effect=OSError("synthetic")):
            with self.assertRaises(OSError):
                self.run_with(body(1))
        self.assertEqual(self.names(), ["request.json"])

    def test_invalid_arguments(self):
        today = datetime.now(CHINA).date()
        for args in (("1", "org", *DATES), ("000001", "a,b", *DATES), ("000001", "", *DATES),
                     ("000001", "org", *DATES[::-1]), ("000001", "org", DATES[0], today)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                build_form(*args)

    def test_batch(self):
        calls = []

        def run(form, output):
            calls.append(output.name)
            return {"total": 2}

        lines = ["000001 org1", "000002 org2"]
        with self.assertRaises(ValueError):
            cn_collect.batch(lines * 2, *DATES, self.out, run, calls.append)
        self.assertEqual(calls, [])
        totals = cn_collect.batch(lines, *DATES, self.out, run, calls.append)
        self.assertEqual(calls, ["000001", cn_collect.PAGE_DELAY, "000002"])
        self.assertEqual(totals, {"000001": 2, "000002": 2})

    def test_command_line(self):
        args = ["--code", "000001", "--org-id", "synthetic1", "--start", "2020-01-01",
                "--end", "2020-12-31", "--output", str(self.out)]
        with patch.object(urllib.request, "build_opener", return_value=Opener(body(1))) as build:
            with redirect_stdout(io.StringIO()) as out:
                cn_collect.main(args)
        build.assert_called_once_with(NoRedirect)
        self.assertEqual(json.loads(out.getvalue())["total"], 1)
        with redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit):
            cn_collect.main([*args[:-1], "relative"])
        self.assertIn("absolute", err.getvalue())


if __name__ == "__main__":
    unittest.main()
