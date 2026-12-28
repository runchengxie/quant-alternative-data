import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

from src.quant_alternative_data.research.us_earnings.announcements import INDEX
from src.quant_alternative_data.evaluation.release_coverage import coverage, release_id

DAY = "2026-12-24"
FIRST = "2026-12-24T09:30:00-05:00"
LATER = "2026-12-28T09:30:00-05:00"
LAST = "2026-12-29T09:30:00-05:00"
END = "2026-12-29T09:00:00-05:00"
PANEL = dict(
    market="NASDAQ",
    calendar_start="2026-12-23T00:00:00-05:00",
    opens=[FIRST, LATER, LAST],
    expected=["ir.A.Q1"],
)
ROW = dict(
    ticker="A",
    fiscal_label="Q1",
    release_date=DAY,
    published_at="2026-12-24T09:00:00-05:00",
    url="https://example.org/release",
    first_seen_at=FIRST,
    sha256=sha256(b"test").hexdigest(),
)


class ReleaseCoverage(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.body = self.root / "release.html"
        self.receipt = self.root / "release.html.meta"
        self.save(ROW)

    def save(self, row):
        self.body.write_bytes(b"test")
        self.receipt.write_text(
            json.dumps(
                dict(
                    url=row["url"],
                    first_seen=row["first_seen_at"],
                    sha256=row["sha256"],
                )
            )
        )

    def run_case(self, row=ROW, panel=PANEL, cutoff=END):
        return coverage([row], panel, self.root, cutoff)

    def test_open_boundary_and_holiday_do_not_move_receipts_to_release_day(self):
        before = self.run_case(cutoff=FIRST)
        self.assertEqual(before["ready"], 0)
        pending = self.run_case(cutoff=LATER)
        self.assertEqual(pending["ready"], 1)
        self.assertEqual(pending["opened"], 0)
        self.assertEqual(pending["pending"], 1)
        result = self.run_case()
        self.assertEqual(result["opened"], 1)
        self.assertEqual(result["timely"], 0)
        self.assertEqual(result["rows"][0]["missed_opens"], 1)
        self.assertEqual(result["rows"][0]["first_open"], "2026-12-28T14:30:00+00:00")
        early = dict(ROW, first_seen_at="2026-12-24T09:29:59.999999-05:00")
        self.save(early)
        self.assertEqual(self.run_case(early)["timely"], 1)

    def test_missing_inputs_stay_in_denominator(self):
        for row in (
            dict(ROW, published_at=""),
            dict(ROW, first_seen_at="", sha256=""),
            dict(ROW, published_at="", first_seen_at="", sha256=""),
        ):
            result = self.run_case(row)
            self.assertEqual(result["expected"], 1)
            self.assertEqual(result["opened"], 0)
            self.assertEqual(result["ready"], 0)
        self.body.unlink()
        self.assertEqual(self.run_case()["unverified"], ["ir.A.Q1"])
        self.assertEqual(self.run_case()["ready"], 0)
        self.receipt.unlink()
        self.assertEqual(self.run_case()["unverified"], ["ir.A.Q1"])

    def test_changed_versions_or_receipts_cannot_enter_the_sample(self):
        raw = self.receipt.read_text()
        self.receipt.write_text('{"url":"ambiguous",' + raw[1:])
        with self.assertRaises(ValueError):
            self.run_case()
        self.receipt.write_text(raw)
        self.body.write_bytes(b"different")
        with self.assertRaises(ValueError):
            self.run_case()
        self.save(dict(ROW, first_seen_at=LATER))
        with self.assertRaises(ValueError):
            self.run_case()
        self.save(ROW)
        self.body.unlink()
        self.body.symlink_to(self.receipt)
        with self.assertRaises(ValueError):
            self.run_case()

    def test_reject_misaligned_markets_universes_and_duplicate_schedule(self):
        for p in (
            dict(PANEL, market="XSHG"),
            dict(PANEL, expected=[]),
            dict(PANEL, expected=["other"]),
            dict(PANEL, opens=[LATER, LATER]),
            dict(PANEL, opens=[FIRST]),
            dict(PANEL, opens=["2026-12-24T09:30:00-04:00", LATER, LAST]),
        ):
            with self.assertRaises(ValueError):
                self.run_case(panel=p)

    def test_reviewed_universe_keeps_two_releases_per_name(self):
        with INDEX.open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len({release_id(r) for r in rows}), 20)
        self.assertEqual(len({r["ticker"] for r in rows}), 10)

    def test_release_cli_accepts_only_unambiguous_saved_inputs(self):
        with INDEX.open(encoding="utf8", newline="") as f:
            ids = [release_id(row) for row in csv.DictReader(f)]
        panel = dict(PANEL, expected=ids, calendar_start="2026-01-01T00:00:00Z")
        calendar = self.root / "calendar.json"
        calendar.write_text(json.dumps(panel))
        lock = self.root / "input.json"

        def run(*args):
            return subprocess.run([
                sys.executable, "-B", "-m", "src.quant_alternative_data",
                "release-coverage", calendar, "--archive", self.root, "--as-of", END,
                *args,
            ], text=True, capture_output=True)

        frozen = run("--freeze")
        self.assertEqual(frozen.returncode, 0, frozen.stderr)
        self.assertNotIn("rows", json.loads(frozen.stdout))
        lock.write_text(frozen.stdout)
        verified = run("--lock", lock)
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertTrue(json.loads(verified.stdout)["lock_verified"])
        for data in (json.dumps(dict(panel, opens=[FIRST, LAST])),
                     '{"market":"ambiguous",' + json.dumps(panel)[1:]):
            calendar.write_text(data)
            rejected = run("--lock", lock)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertEqual(rejected.stdout, "")
            self.assertNotIn(str(self.root), rejected.stderr)
            self.assertNotIn("Traceback", rejected.stderr)

    def test_no_duplicate_credit_from_an_identical_cached_copy(self):
        (self.root / "copy.html").write_bytes(self.body.read_bytes())
        (self.root / "copy.html.meta").write_bytes(self.receipt.read_bytes())
        self.assertEqual(self.run_case()["verified"], 1)
        self.assertEqual(self.run_case()["opened"], 1)

    def test_lock_detects_missing_session_index_and_receipt_drift(self):
        lock = self.run_case()["input_lock"]
        self.assertNotIn("example.org", json.dumps(lock))
        self.assertNotIn("ir.A.Q1", json.dumps(lock))
        self.assertTrue(coverage([ROW], PANEL, self.root, FIRST, lock=lock)["lock_verified"])
        shorter = dict(PANEL, opens=[FIRST, LAST])
        self.assertEqual(self.run_case(panel=shorter)["opened"], 0)
        with self.assertRaisesRegex(ValueError, "lock"):
            coverage([ROW], shorter, self.root, END, lock=lock)
        with self.assertRaisesRegex(ValueError, "lock"):
            coverage([dict(ROW, published_at="")], PANEL, self.root, END, lock=lock)
        self.body.unlink()
        self.assertEqual(self.run_case()["verified"], 0)
        with self.assertRaisesRegex(ValueError, "lock"):
            coverage([ROW], PANEL, self.root, END, lock=lock)
