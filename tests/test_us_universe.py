"""Every session list, security, issuer, cap and timestamp used here is SYNTHETIC."""
import contextlib
import csv
from datetime import date, datetime, time, timedelta
import io
import json
from pathlib import Path
import tempfile
import unittest

from src.quant_alternative_data.universe import us_universe
from src.quant_alternative_data.universe.us_universe import NEW_YORK


def at(day, hour, minute=0):
    return datetime.combine(day, time(hour, minute), NEW_YORK).isoformat()


def weekdays(first, last):
    """Weekdays only: holidays are ignored in this synthetic calendar."""
    days = (first + timedelta(n) for n in range((last - first).days + 1))
    return [d for d in days if d.weekday() < 5]


DAYS = weekdays(date(2016, 1, 4), date(2017, 1, 2))
ENDS = [(a, b) for a, b in zip(DAYS, DAYS[1:]) if a.month != b.month]


def session(day, **changes):
    return {"day": day.isoformat(), "open_at": at(day, 9, 30), "close_at": at(day, 16)} | changes


def row(name, cap, day, **changes):
    return {"security_id": name, "issuer_id": f"I-{name}", "eligible": True,
            "listed_on": "2010-01-04", "delisted_on": None, "free_float_cap": cap,
            "cap_date": day.isoformat(), "available_at": at(day, 17)} | changes


def snapshot(month, *rows, **changes):
    day, following = ENDS[month - 1]
    rows = list(rows) or [row("A", 9, day), row("B", 5, day)]
    return {"market": "US", "as_of": day.isoformat(), "cutoff": at(day, 18),
            "execution_date": following.isoformat(), "row_count": len(rows), "rows": rows} | changes


class USUniverseTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.sessions = [session(d) for d in DAYS]
        self.snapshots = [snapshot(m) for m in range(1, 13)]
        self.runs = 0

    def write(self):
        with (self.root / "sessions.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, ["day", "open_at", "close_at"])
            writer.writeheader()
            writer.writerows(self.sessions)
        lines = [s if isinstance(s, str) else json.dumps(s) for s in self.snapshots]
        (self.root / "snapshots.jsonl").write_text("".join(line + "\n" for line in lines))
        self.runs += 1
        return tuple(self.root / name for name in (
            "sessions.csv", "snapshots.jsonl", f"out{self.runs}"))

    def run_all(self, from_year=2016, to_year=2016, top_n=1):
        paths = self.write()
        summary = us_universe.run(*paths, from_year, to_year, top_n)
        self.assertEqual(json.loads((paths[2] / "summary.json").read_text()), summary)
        with (paths[2] / "members.csv").open(newline="") as stream:
            return summary, list(csv.DictReader(stream))

    def assertRejected(self, message):
        with self.assertRaisesRegex(ValueError, message):
            self.run_all()
        self.assertFalse((self.root / f"out{self.runs}").exists())

    def assertBlocked(self, reasons, month=1):
        summary, members = self.run_all()
        item = summary["months"][month - 1]
        self.assertEqual((item["status"], item["reasons"]), ("blocked", reasons))
        self.assertEqual((item["eligible"], item["execution_open_at"]), (None, None))
        self.assertNotIn(item["month"], {m["month"] for m in members})
        self.assertEqual(summary["counts"], {"ok": 11, "missing": 0, "blocked": 1})

    def test_full_year_in_any_line_order(self):
        self.snapshots.reverse()
        summary, members = self.run_all()
        self.assertEqual(summary["counts"], {"ok": 12, "missing": 0, "blocked": 0})
        self.assertEqual(summary["months"][0], {
            "month": "2016-01", "status": "ok", "reasons": {}, "as_of": "2016-01-29",
            "cutoff": "2016-01-29T18:00:00-05:00", "execution_date": "2016-02-01",
            "execution_open_at": "2016-02-01T09:30:00-05:00", "eligible": 2, "top": 1})
        self.assertEqual(summary["months"][11]["execution_date"], "2017-01-02")
        self.assertEqual([(m["month"], m["rank"], m["in_top"], m["security_id"])
                          for m in members[:3]],
                         [("2016-01", "1", "1", "A"), ("2016-01", "2", "0", "B"),
                          ("2016-02", "1", "1", "A")])

    def test_default_range_and_top_800(self):
        self.sessions = [session(d) for d in weekdays(date(2016, 1, 4), date(2026, 1, 2))]
        day = ENDS[0][0]
        self.snapshots = [snapshot(1, *(row(f"{n:04d}", n + 1, day) for n in range(801)))]
        paths, output = self.write(), io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(us_universe.main([str(p) for p in paths]), 1)
        summary = json.loads((paths[2] / "summary.json").read_text())
        self.assertEqual(summary["counts"], {"ok": 1, "missing": 119, "blocked": 0})
        first = summary["months"][0]
        self.assertEqual((first["eligible"], first["top"]), (801, 800))
        self.assertIn("2025-12 missing no_snapshot", output.getvalue())

    def test_ids_come_only_from_each_month(self):
        days = [ENDS[0][0], ENDS[1][0]]
        self.snapshots[:2] = [snapshot(1, row("OLD", 9, days[0], issuer_id="X")),
                              snapshot(2, row("NEW", 9, days[1], issuer_id="X"))]
        _, members = self.run_all()
        self.assertEqual([m["security_id"] for m in members[:2]], ["OLD", "NEW"])

    def test_missing_month_is_exposed_and_not_filled(self):
        del self.snapshots[1]
        summary, members = self.run_all()
        self.assertEqual((summary["months"][1]["status"], summary["months"][1]["reasons"]),
                         ("missing", {"no_snapshot": []}))
        self.assertNotIn("2016-02", {m["month"] for m in members})

    def test_snapshot_before_last_session_is_blocked(self):
        day, following = date(2016, 1, 28), date(2016, 1, 29)
        self.snapshots[0] = snapshot(1, row("A", 9, day), as_of=day.isoformat(),
                                     cutoff=at(day, 18), execution_date=following.isoformat())
        self.assertBlocked({"as_of_not_last_session": []})

    def test_cutoff_and_next_session_are_checked(self):
        for change, reason in (({"cutoff": at(ENDS[0][1], 9, 30)}, "cutoff_not_between_sessions"),
                               ({"cutoff": at(ENDS[0][0], 16)}, "cutoff_not_between_sessions"),
                               ({"execution_date": "2016-02-02"}, "execution_not_next_session")):
            self.snapshots[0] = snapshot(1, **change)
            with self.subTest(change):
                self.assertBlocked({reason: []})

    def test_unknown_values_block_with_security_ids(self):
        day = ENDS[0][0]
        for change, reason in (({"free_float_cap": None}, "missing_rank"),
                               ({"available_at": None}, "not_available_at_cutoff"),
                               ({"available_at": "2016-01-29T17:00:00"}, "not_available_at_cutoff"),
                               ({"eligible": None}, "unknown_eligibility"),
                               ({"issuer_id": "I-A"}, "duplicate_issuer")):
            self.snapshots[0] = snapshot(1, row("A", 9, day), row("B", 5, day, **change))
            with self.subTest(change):
                names = ["A", "B"] if reason == "duplicate_issuer" else ["B"]
                self.assertBlocked({reason: names})

    def test_decimal_caps_are_ranked_and_written_exactly(self):
        text = json.dumps(self.snapshots[0]).replace(
            '"free_float_cap": 9', '"free_float_cap": 1000000000000000000.1').replace(
            '"free_float_cap": 5', '"free_float_cap": 1000000000000000000.2')
        self.snapshots[0] = text
        _, members = self.run_all()
        self.assertEqual([(m["security_id"], m["free_float_cap"]) for m in members[:2]],
                         [("B", "1000000000000000000.2"), ("A", "1000000000000000000.1")])

    def test_rejects_malformed_snapshots(self):
        good, day = snapshot(1), ENDS[0][0]
        for bad, message in (
                ("", "line 1"), ("[]", "exactly these Snapshot"),
                (good | {"extra": 1}, "exactly these Snapshot"),
                (good | {"rows": {}}, "rows must be a list"),
                (good | {"as_of": "20160129"}, "line 1"), (good | {"as_of": 1}, "ISO text"),
                (good | {"cutoff": "2016-01-29T18:00:00"}, "timezone-aware"),
                (good | {"market": "CN"}, "expected only 'US'"),
                (snapshot(1, row("A", 9, day, current_ticker="Z")), "exactly these Row"),
                (snapshot(1, row("A", 9, day, listed_on="2010-02-30")), "line 1"),
                (snapshot(1, row("A", float("nan"), day)), "not valid JSON"),
                (json.dumps(good)[:-1] + ', "market": "US"}', "repeated JSON key"),
                (self.snapshots[1], "two snapshots")):
            self.snapshots[0] = bad
            with self.subTest(bad=bad):
                self.assertRejected(message)

    def test_rejects_bad_sessions(self):
        good = self.sessions
        day = DAYS[1]
        for bad, message in (
                (good[:-1], "Incomplete monthly calendar"),
                (good[:5] + good[10:], "gap"), (good[1::-1] + good[2:], "out of order"),
                (good[:1] + good, "out of order"),
                *((good[:1] + [session(day) | change] + good[2:], "line 3") for change in (
                    {"open_at": f"{day}T09:30:00"}, {"open_at": f"{day}T09:30:00+00:00"},
                    {"close_at": at(day, 15)}, {"open_at": ""}, {"day": "2016-01"})),
                (good + [session(date(2017, 1, 7))], "not a regular US session")):
            self.sessions = bad
            with self.subTest(message=message):
                self.assertRejected(message)

    def test_utc_times_and_early_closes_are_accepted(self):
        day = ENDS[6][0]
        self.sessions[DAYS.index(day)] = session(
            day, open_at=f"{day}T13:30:00+00:00", close_at=f"{day}T17:00:00Z")
        self.assertEqual(self.run_all()[0]["counts"]["ok"], 12)

    def test_output_must_be_new_and_outside_git(self):
        sessions, snapshots, output = self.write()
        output.mkdir()
        checkout = self.root / "checkout"
        (checkout / ".git").mkdir(parents=True)
        for target in (output, checkout / "out"):
            with self.subTest(target), self.assertRaisesRegex(ValueError, "OUTPUT"):
                us_universe.run(sessions, snapshots, target, 2016, 2016, 1)

    def test_command_line_exit_codes(self):
        paths = [str(p) for p in self.write()]
        options = ["--from-year", "2016", "--to-year", "2016", "--top", "1"]
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.assertEqual(us_universe.main(paths + options), 0)
            with self.assertRaises(SystemExit) as stopped:
                us_universe.main(paths + options)
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn("already exists", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
