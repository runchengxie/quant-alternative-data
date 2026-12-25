"""Every security, announcement, value and timestamp used here is SYNTHETIC."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from itertools import permutations
import unittest

from src.quant_alternative_data.processing.cn_text import features
from src.quant_alternative_data.evaluation.factor_probe import Signal, probe
from src.quant_alternative_data.evaluation.pit_panel import processed_snapshot, snapshot
from tests.test_factor_probe import CUTOFF, ENTRY, EXIT, MONTH, RETURNS, TZ

TICK = timedelta(microseconds=1)


def when(year, month=4, day=1):
    return datetime(year, month, day, 18, tzinfo=TZ)


def row(security="A", year=2014, number="1", published=when(2015), received=None, rd=1.0,
        **changes):
    return dict(security=security, fiscal_year=year, announcement_id=number,
                published_at=published, received_at=received or published + timedelta(hours=1),
                values=dict(rd=rd, inventory=2.0, supplier_concentration=3.0)) | changes


class ProcessedTests(unittest.TestCase):
    def test_wait_for_processing_before_revision(self):
        original = row(processed_at=when(2015, 5))
        revised = row(number="2", published=when(2015, 6), rd=9, processed_at=CUTOFF)
        for order in permutations([original, revised]):
            self.assertEqual(processed_snapshot(order, CUTOFF, "rd"), {"A": Signal(1, when(2015, 5))})
            self.assertEqual(processed_snapshot(order, CUTOFF + TICK, "rd"), {"A": Signal(9, CUTOFF)})
        self.assertEqual(revised["received_at"], when(2015, 6) + timedelta(hours=1))

    def test_no_invented_completion_time(self):
        for item in (row(), row(processed_at=None), row(processed_at=when(2015)),
                     row(processed_at=datetime(2015, 5, 1))):
            with self.assertRaisesRegex(ValueError, "processed_at"):
                processed_snapshot([item], CUTOFF, "rd")

    def test_first_completed_copy_and_late_publication(self):
        late = row(processed_at=when(2015, 7))
        early = row(received=when(2015, 5), processed_at=when(2015, 6))
        self.assertEqual(processed_snapshot([late, early], CUTOFF, "rd")["A"].known_at, when(2015, 6))
        future = row(received=when(2015), processed_at=when(2015, 6), published=CUTOFF)
        self.assertEqual(processed_snapshot([future], CUTOFF, "rd"), {})


class SnapshotTests(unittest.TestCase):
    def select(self, *rows, cutoff=CUTOFF, factor="rd"):
        """Return {security: value}, checking that row order does not matter."""
        results = [snapshot(list(order), cutoff, factor) for order in permutations(rows)]
        self.assertTrue(all(result == results[0] for result in results))
        return {security: signal.value for security, signal in results[0].items()}

    def assertRejected(self, message, *rows, cutoff=CUTOFF, factor="rd"):
        for order in permutations(rows):
            with self.assertRaisesRegex(ValueError, message):
                snapshot(list(order), cutoff, factor)

    def test_returns_signals_without_changing_input(self):
        rows = [row("B", rd=0), row("A", received=when(2015, 5))]
        before = deepcopy(rows)
        result = snapshot(rows, CUTOFF, "rd")
        self.assertEqual(result, {"A": Signal(1.0, when(2015, 5)),
                                  "B": Signal(0, when(2015) + timedelta(hours=1))})
        self.assertEqual((list(result), rows), (["A", "B"], before))
        self.assertEqual(self.select(row(), factor="inventory"), {"A": 2.0})
        self.assertEqual(self.select(row(), factor="supplier_concentration"), {"A": 3.0})
        self.assertEqual(snapshot([], CUTOFF, "rd"), {})

    def test_known_at_is_the_later_time(self):
        early = row(received=when(2014, 12))
        self.assertEqual(snapshot([early], CUTOFF, "rd")["A"].known_at, when(2015))

    def test_both_times_must_be_strictly_before_the_cutoff(self):
        utc = CUTOFF.astimezone(timezone.utc)
        for name in ("published_at", "received_at"):
            for moment, visible in ((CUTOFF - TICK, True), (CUTOFF, False), (utc, False),
                                    (CUTOFF + TICK, False)):
                with self.subTest(name=name, moment=moment):
                    self.assertEqual(self.select(row(**{name: moment})),
                                     {"A": 1.0} if visible else {})

    def test_revision_is_used_only_once_received(self):
        original = row()
        revised = row(number="2", published=when(2015, 6), received=when(2015, 8), rd=9.0)
        for cutoff, value in ((when(2015, 6) + TICK, 1.0), (when(2015, 8), 1.0),
                              (when(2015, 8) + TICK, 9.0)):
            with self.subTest(cutoff=cutoff):
                self.assertEqual(self.select(original, revised, cutoff=cutoff), {"A": value})

    def test_fiscal_year_comes_before_publication_time(self):
        rows = (row(year=2013, number="1", published=when(2014), rd=1.0),
                row(year=2014, number="2", published=when(2015), rd=2.0),
                row(year=2013, number="3", published=when(2015, 9), rd=3.0))
        self.assertEqual(self.select(*rows), {"A": 2.0})
        self.assertEqual(self.select(*rows, cutoff=when(2015)), {"A": 1.0})

    def test_same_time_filings_are_ambiguous(self):
        other = row(number="2", published=when(2015).astimezone(timezone.utc))
        self.assertRejected("A: ambiguous", row(), other)
        self.assertRejected("A: ambiguous", row(), row(rd=5.0))
        self.assertRejected("A: ambiguous", row(), row(rd=None))
        # Neither a later filing nor a tie that is not yet visible is affected.
        later = row(number="3", published=when(2015, 6), rd=7.0)
        self.assertEqual(self.select(row(), other, later), {"A": 7.0})
        self.assertEqual(self.select(row(), other | {"received_at": CUTOFF}), {"A": 1.0})

    def test_copies_of_one_announcement_use_the_earliest_receipt(self):
        rows = [row(received=when(2015, month)) for month in (7, 5, 5)]
        for order in permutations(rows):
            self.assertEqual(snapshot(order, CUTOFF, "rd")["A"].known_at, when(2015, 5))

    def test_one_announcement_cannot_have_two_publication_times(self):
        moved = row(published=when(2015, 6))
        self.assertRejected("announcement 1 has two publication times", row(), moved)
        self.assertEqual(self.select(row(), moved | {"received_at": CUTOFF}), {"A": 1.0})

    def test_unknown_value_is_left_out_and_never_filled(self):
        revised = row(number="2", published=when(2015, 6), rd=None)
        rows = (row(), row(year=2013, number="0", published=when(2014)), revised)
        self.assertEqual(self.select(*rows, row("B", rd=0.0)), {"B": 0.0})
        self.assertEqual(self.select(*rows, factor="inventory"), {"A": 2.0})

    def test_malformed_input_is_rejected_even_after_the_cutoff(self):
        values = row()["values"]
        for message, bad in (
                ("exactly these keys", None), ("exactly these keys", row(extra=1)),
                ("exactly these keys", {k: v for k, v in row().items() if k != "received_at"}),
                ("text", row(security=" A")), ("text", row(announcement_id=1)),
                *(("fiscal_year", row(year=year)) for year in (2016, "2014", True, 0)),
                *(("timezone-aware", row(**{name: value})) for value in (
                    None, datetime(2015, 4, 1), "2015-04-01T00:00:00+08:00")
                  for name in ("published_at", "received_at")),
                ("values must have", row(values={"rd": 1})),
                ("values must have", row(values=values | {"other": 1})),
                *(("finite", row(values=values | {"inventory": value})) for value in (
                    True, "1", float("nan"), float("inf"), Decimal("NaN")))):
            with self.subTest(bad=bad):
                self.assertRejected("row 0: .*" + message, bad)
        self.assertRejected("fiscal_year", row(year=2030, published=when(2029)))
        for cutoff in (None, datetime(2016, 1, 29), CUTOFF.date()):
            self.assertRejected("cutoff", row(), cutoff=cutoff)
        for factor in ("other", None):
            self.assertRejected("factor must be", row(), factor=factor)

    def test_text_features_to_factor_probe(self):
        texts = {name: "研发" * count + "中" * (20_000 - 2 * count)
                 for name, count in dict(A=8, B=6, C=4, D=2).items()}
        rows = [row(name, number=name, values=features(text)["per_10000"])
                for name, text in texts.items()]
        # A revision that would reverse the ranking arrives exactly at the cutoff.
        rows.append(row("D", number="late", published=when(2015, 6), received=CUTOFF, rd=99.0))

        def run(rows, cutoff=MONTH.cutoff):
            return probe(MONTH, snapshot(rows, cutoff, "rd"), RETURNS, entry_at=ENTRY,
                         exit_at=EXIT, basket_size=1, round_trip_cost=0)

        result = run(rows)
        self.assertEqual((result.high, result.low), ((("A", 1.0),), (("D", 1.0),)))
        with self.assertRaisesRegex(ValueError, "D: signal was not known"):
            run(rows, CUTOFF + TICK)
        unreadable = row("B", number="B", values=features("")["per_10000"])
        for incomplete in ([rows[0], *rows[2:]], [rows[0], unreadable, *rows[2:]]):
            with self.assertRaisesRegex(ValueError, r"missing \['B'\]"):
                run(incomplete)


if __name__ == "__main__":
    unittest.main()
