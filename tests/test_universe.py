"""Every security, issuer, cap, session and timestamp used here is SYNTHETIC."""
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import unittest

from src.quant_alternative_data.universe.selection import Row, Session, Snapshot, build_universe

TZ = timezone(timedelta(hours=8))
JAN, NEXT, FEB, LAST = date(2016, 1, 29), date(2016, 2, 1), date(2016, 2, 29), date(2016, 3, 1)


def at(day, hour):
    return datetime(day.year, day.month, day.day, hour, tzinfo=TZ)


SESSIONS = [Session(d, at(d, 9), at(d, 15)) for d in (JAN, NEXT, FEB, LAST)]


def row(name, cap, day=JAN, **changes):
    return replace(Row(name, f"I-{name}", True, date(2010, 1, 4), None, cap, day, at(day, 16)),
                   **changes)


def snap(*rows, day=JAN, execute=NEXT, **changes):
    return replace(Snapshot("SYN", day, at(day, 18), execute, len(rows), rows), **changes)


def build(*snaps, last=(2016, 1), top_n=1, sessions=SESSIONS):
    return build_universe("SYN", snaps, sessions, (2016, 1), last, top_n)


def ids(members):
    return [m.security_id for m in members]


class UniverseTests(unittest.TestCase):
    def assertBlocked(self, reason, snapshot, names=(), **options):
        month, = build(snapshot, **options)
        self.assertEqual((month.status, month.reasons), ("blocked", ((reason, names),)))
        self.assertIsNone(month.eligible)
        self.assertIsNone(month.top)

    def test_ranks_ties_and_full_universe_ignore_input_order(self):
        rows = [row("C", 5), row("B", 5.0), row("A", Decimal(1)), row("D", 9)]
        month, = build(snap(*rows), top_n=2)
        self.assertEqual((ids(month.top), ids(month.eligible)), (["D", "B"], list("DBCA")))
        self.assertEqual([m.rank for m in month.eligible], [1, 2, 3, 4])
        self.assertEqual(build(snap(*rows[::-1]), top_n=2), (month,))

    def test_large_decimals_keep_full_precision(self):
        low, high = Decimal("1" + "0" * 30), Decimal("1" + "0" * 29 + "1")
        month, = build(snap(row("A", low), row("B", high)))
        self.assertEqual(ids(month.eligible), ["B", "A"])

    def test_defaults_cover_120_months_and_top_800(self):
        months = build_universe(
            "SYN", [snap(*(row(f"{n:04d}", n + 1) for n in range(801)))], SESSIONS)
        self.assertEqual((len(months), months[0].month, months[-1].month),
                         (120, "2016-01", "2025-12"))
        self.assertEqual((len(months[0].top), len(months[0].eligible)), (800, 801))
        self.assertEqual({m.status for m in months[1:]}, {"missing"})
        self.assertTrue(all(m.top is None and m.eligible is None for m in months[1:]))

    def test_later_delisting_stays_in_history_and_is_not_carried_forward(self):
        before = snap(row("A", 9), row("B", 1))
        after = snap(row("A", 9, FEB, delisted_on=date(2016, 2, 15)), row("B", 1, FEB),
                     day=FEB, execute=LAST)
        first, second = build(before, after, last=(2016, 2))
        self.assertEqual((ids(first.eligible), ids(second.eligible)), (["A", "B"], ["B"]))
        self.assertEqual(build(before)[0], first)

    def test_listing_bounds_and_eligibility(self):
        month, = build(snap(
            row("A", 1, listed_on=JAN),
            row("B", 2, listed_on=NEXT),
            row("C", 3, delisted_on=NEXT),
            row("D", 4, delisted_on=NEXT + timedelta(1)),
            row("E", None, eligible=False)))
        self.assertEqual(ids(month.eligible), ["D", "A"])

    def test_bad_rows_block_the_whole_month(self):
        cases = {
            "missing_rank": [{"free_float_cap": c} for c in (
                None, 0, -1, float("nan"), float("inf"), Decimal("sNaN"), "5", True)],
            "stale_or_future_cap": [{"cap_date": d} for d in (None, date(2016, 1, 28), NEXT)],
            "not_available_at_cutoff": [{"available_at": t} for t in (
                None, at(JAN, 18), at(NEXT, 9), datetime(2016, 1, 29, 16))],
            "cap_available_before_close": [{"available_at": at(JAN, 14)}],
            "invalid_listing_dates": [{"listed_on": None}, {"delisted_on": date(2010, 1, 4)}],
            "unknown_eligibility": [{"eligible": None}],
            "invalid_id": [{"issuer_id": " "}],
        }
        for reason, changes in cases.items():
            for change in changes:
                with self.subTest(reason=reason, change=change):
                    self.assertBlocked(reason, snap(row("A", 9), row("B", 5, **change)), ("B",))

    def test_late_row_blocks_even_when_ineligible(self):
        late = row("B", 5, eligible=False, available_at=at(NEXT, 9))
        self.assertBlocked("not_available_at_cutoff", snap(row("A", 9), late), ("B",))

    def test_snapshot_completeness_and_uniqueness(self):
        a, b = row("A", 9), row("B", 5, issuer_id="I-A")
        self.assertBlocked("incomplete_snapshot", snap(a, row_count=2))
        self.assertBlocked("fewer_than_top_n", snap(a), top_n=2)
        self.assertBlocked("duplicate_security", snap(a, replace(a, issuer_id="X")), ("A",))
        self.assertBlocked("duplicate_issuer", snap(a, b), ("A", "B"))
        month, = build(snap(a, replace(b, eligible=False)))
        self.assertEqual(ids(month.eligible), ["A"])

    def test_cutoff_and_next_session_execution(self):
        a = row("A", 9)
        for cutoff in (at(JAN, 15), at(NEXT, 9)):
            self.assertBlocked("cutoff_not_between_sessions", snap(a, cutoff=cutoff))
        for day in (JAN, FEB):
            self.assertBlocked("execution_not_next_session", snap(a, execution_date=day))
        self.assertBlocked("no_next_session", snap(a), sessions=SESSIONS[:1])
        self.assertBlocked("as_of_not_a_session", snap(a), sessions=SESSIONS[1:])

    def test_session_label_matches_local_times(self):
        bad = replace(SESSIONS[0], close_at=at(NEXT, 8))
        with self.assertRaises(ValueError):
            build(snap(row("A", 1)), sessions=[bad, *SESSIONS[1:]])

    def test_malformed_runs_raise(self):
        good = snap(row("A", 9))
        for snaps, options in (
                ([replace(good, market="OTHER")], {}),
                ([good, good], {}),
                ([replace(good, as_of=FEB)], {}),
                ([replace(good, cutoff=datetime(2016, 1, 29, 18))], {}),
                ([good], {"top_n": 0}),
                ([good], {"last": (2015, 12)}),
                ([good], {"last": (2016, 13)}),
                ([good], {"sessions": SESSIONS[::-1]})):
            with self.subTest(snaps=snaps, options=options), self.assertRaises(ValueError):
                build(*snaps, **options)


if __name__ == "__main__":
    unittest.main()
