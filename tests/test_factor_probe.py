"""Every security, signal, return and timestamp used here is SYNTHETIC."""
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import unittest

from src.quant_alternative_data.evaluation.factor_probe import Signal, probe
from src.quant_alternative_data.universe.selection import Row, Session, Snapshot, build_universe

TZ = timezone(timedelta(hours=8))
AS_OF, EXECUTE = date(2016, 1, 29), date(2016, 2, 1)


def at(day, hour):
    return datetime(day.year, day.month, day.day, hour, tzinfo=TZ)


CUTOFF, ENTRY, EXIT = at(AS_OF, 18), at(EXECUTE, 9), at(date(2016, 3, 1), 9)


def build(names="ABCD", top_n=4):
    rows = tuple(Row(name, f"I-{name}", True, date(2010, 1, 4), None, 100 - n, AS_OF,
                     at(AS_OF, 16)) for n, name in enumerate(names))
    sessions = [Session(day, at(day, 9), at(day, 15)) for day in (AS_OF, EXECUTE)]
    snapshot = Snapshot("SYN", AS_OF, CUTOFF, EXECUTE, len(rows), rows)
    return build_universe("SYN", [snapshot], sessions, (2016, 1), (2016, 1), top_n)[0]


MONTH = build()
RETURNS = dict(A=0.25, B=0.5, C=-0.25, D=-1)


def known(**values):
    return {name: Signal(value, at(AS_OF, 17)) for name, value in values.items()}


SIGNALS = known(A=4, B=3, C=2, D=1)


def run(month=MONTH, signals=SIGNALS, returns=RETURNS, **changes):
    return probe(month, signals, returns, **(dict(
        entry_at=ENTRY, exit_at=EXIT, basket_size=1, round_trip_cost=0) | changes))


class FactorProbeTests(unittest.TestCase):
    def assertRejected(self, message, **changes):
        with self.assertRaisesRegex(ValueError, message):
            run(**changes)

    def test_equal_weight_baskets_and_costs_on_both(self):
        result = run(basket_size=2, round_trip_cost=0.0625)
        self.assertEqual(result.high, (("A", 0.5), ("B", 0.5)))
        self.assertEqual(result.low, (("C", 0.5), ("D", 0.5)))
        self.assertEqual((result.month, result.high_return, result.low_return),
                         ("2016-01", 0.375, -0.625))
        self.assertEqual((result.gross, result.cost, result.net), (1.0, 0.125, 0.875))

    def test_middle_names_are_not_held(self):
        result = run()
        self.assertEqual((result.high, result.low), ((("A", 1.0),), (("D", 1.0),)))
        self.assertEqual(result.net, 1.25)

    def test_only_top_is_used(self):
        month = build("ABCDE", 4)
        self.assertEqual(len(month.eligible), 5)
        self.assertEqual(run(month), run())
        self.assertRejected("extra.*E", month=month, signals=SIGNALS | known(E=9))

    def test_edge_ties_share_the_remaining_slots(self):
        result = run(build("ABCDEF", 6), known(A=9, B=5, C=5, D=5, E=1, F=1),
                     dict(A=0, B=0.75, C=0, D=0, E=0.5, F=0), basket_size=2)
        self.assertEqual(result.high, (("A", 0.5), *((name, 1 / 6) for name in "BCD")))
        self.assertEqual((result.high_return, result.low_return), (0.125, 0.25))

    def test_all_tied_has_no_spread_but_still_costs(self):
        result = run(signals=known(A=0, B=0.0, C=Decimal(0), D=-0.0), round_trip_cost=0.125)
        self.assertEqual(result.high, result.low)
        self.assertEqual((result.gross, result.net), (0, -0.25))

    def test_input_order_does_not_matter(self):
        signals, returns = known(A=2, B=2, C=2, D=1), dict(A=0.1, B=0.2, C=0.3, D=0.7)
        reverse = [dict(reversed(values.items())) for values in (signals, returns)]
        self.assertEqual(run(signals=signals, returns=returns), run(MONTH, *reverse))

    def test_missing_or_extra_inputs_are_rejected(self):
        for label, values in (("signals", SIGNALS), ("returns", RETURNS)):
            short = {name: value for name, value in values.items() if name != "B"}
            self.assertRejected(f"{label}.*missing.*B", **{label: short})
            self.assertRejected(f"{label}.*extra.*Z", **{label: values | {"Z": values["A"]}})
            self.assertRejected(f"{label} must be a mapping", **{label: list(values.items())})

    def test_invalid_numbers_are_rejected_even_outside_the_baskets(self):
        for value in (None, True, "1", float("nan"), float("inf"), Decimal("NaN")):
            with self.subTest(value=value):
                self.assertRejected("B: signal", signals=SIGNALS | known(B=value))
                self.assertRejected("B: return", returns=RETURNS | {"B": value})
        self.assertRejected("B: signal", signals=SIGNALS | {"B": 3})
        self.assertRejected("B: return", returns=RETURNS | {"B": -1.01})

    def test_signal_must_be_known_strictly_before_cutoff(self):
        tick = timedelta(microseconds=1)
        same_instant = CUTOFF.astimezone(timezone.utc)
        for moment in (CUTOFF, same_instant, CUTOFF + tick, at(AS_OF, 17).replace(tzinfo=None),
                       AS_OF, None):
            with self.subTest(moment=moment):
                self.assertRejected("B: signal was not known",
                                    signals=SIGNALS | {"B": Signal(3, moment)})
        self.assertEqual(run(signals=SIGNALS | {"B": Signal(3, CUTOFF - tick)}), run())

    def test_holding_period_must_follow_the_cutoff(self):
        for changes in (dict(entry_at=CUTOFF), dict(entry_at=ENTRY + timedelta(days=1)),
                        dict(exit_at=ENTRY), dict(exit_at=CUTOFF),
                        dict(month=replace(MONTH, cutoff=ENTRY))):
            with self.subTest(changes=changes):
                self.assertRejected("Expected cutoff", **changes)
        for key in ("entry_at", "exit_at"):
            self.assertRejected("timezone-aware", **{key: datetime(2016, 2, 1, 9)})

    def test_unusable_month_is_rejected(self):
        blocked = build(top_n=5)
        self.assertEqual(blocked.status, "blocked")
        for month in (blocked, replace(MONTH, status="missing"), replace(MONTH, top=())):
            self.assertRejected("no selected universe", month=month)
        self.assertRejected("repeats", month=replace(MONTH, top=MONTH.top + MONTH.top[:1]))

    def test_basket_size_and_cost_are_checked(self):
        for size in (0, 3, 1.0, True, None):
            with self.subTest(size=size):
                self.assertRejected("basket_size", basket_size=size)
        for cost in (-0.01, 1, 10, float("nan"), None):
            with self.subTest(cost=cost):
                self.assertRejected("round_trip_cost", round_trip_cost=cost)
        with self.assertRaises(TypeError):
            probe(MONTH, SIGNALS, RETURNS, entry_at=ENTRY, exit_at=EXIT, basket_size=1)


if __name__ == "__main__":
    unittest.main()
