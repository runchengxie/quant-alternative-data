"""Score one period of a high-minus-low factor on the names in `universe.Month.top`.

Contract
* `signals` and `returns` must each cover exactly the names in `month.top`. Anything missing,
  extra, non-finite or mistimed raises ValueError. Nothing is dropped, filled or clipped.
* `Signal.known_at` is when the value became known. It must be strictly before `month.cutoff`.
  A signal's age is not checked.
* `returns` are simple total returns (0.05 is 5%) from `entry_at` to `exit_at`, in one currency,
  including dividends and any delisting loss. The entry falls on `month.execution_date` in
  exchange-local time, after the cutoff.
* Each basket holds `basket_size` slots of equal weight. Names tied at a basket's edge share its
  remaining slots equally, so neither input order nor security ID decides who is held. A wide
  tie can put the same name in both baskets.
* `round_trip_cost` is the cost of opening and closing one basket, as a fraction of its entry
  value. It is charged on both baskets, even where they overlap. Borrow fees, taxes, capacity
  and price limits are not modelled unless the caller includes them.

One period is an arithmetic check, not evidence that a factor works. The source of the
timestamps and returns cannot be verified here.
"""
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from fractions import Fraction
from math import isfinite

from ..universe.selection import _aware


@dataclass(frozen=True)
class Signal:
    value: int | float | Decimal
    known_at: datetime


@dataclass(frozen=True)
class Result:
    month: str
    high: tuple[tuple[str, float], ...]  # (security ID, weight), sorted by ID
    low: tuple[tuple[str, float], ...]
    high_return: float
    low_return: float
    gross: float  # high_return - low_return
    cost: float  # both baskets
    net: float


def _finite(value):
    return type(value) in (int, float, Decimal) and isfinite(value)


def _check_names(label, values, names):
    if not isinstance(values, Mapping):
        raise ValueError(f"{label} must be a mapping keyed by security ID")
    if values.keys() != names:
        raise ValueError(f"{label} do not match month.top: missing "
                         f"{sorted(names - values.keys())}, extra "
                         f"{sorted(map(str, values.keys() - names))}")


def _basket(values, size, highest):
    """Return exact weights for the `size` highest or lowest values, sharing the edge tie."""
    edge = sorted(values.values(), reverse=highest)[size - 1]
    tied = [name for name, value in values.items() if value == edge]
    inside = [name for name, value in values.items()
              if (value > edge if highest else value < edge)]
    weights = dict.fromkeys(inside, Fraction(1, size))
    weights.update(dict.fromkeys(tied, Fraction(size - len(inside), size * len(tied))))
    return weights


def probe(month, signals, returns, *, entry_at, exit_at, basket_size, round_trip_cost):
    """Return the Result for one `ok` Month, or raise ValueError."""
    if month.status != "ok" or not month.top:
        raise ValueError(f"month {month.month} has no selected universe")
    names = {member.security_id for member in month.top}
    if len(names) != len(month.top):
        raise ValueError("month.top repeats a security")
    if type(basket_size) is not int or not 1 <= basket_size <= len(names) // 2:
        raise ValueError("basket_size must be from 1 to half of month.top")
    if not _finite(round_trip_cost) or not 0 <= round_trip_cost < 1:
        raise ValueError("round_trip_cost must be a fraction from 0 to below 1")
    if not all(map(_aware, (month.cutoff, entry_at, exit_at))):
        raise ValueError("cutoff, entry_at and exit_at must be timezone-aware")
    if entry_at.date() != month.execution_date or not month.cutoff < entry_at < exit_at:
        raise ValueError("Expected cutoff < entry_at < exit_at with entry on execution_date")

    _check_names("signals", signals, names)
    _check_names("returns", returns, names)
    for name in sorted(names):
        signal = signals[name]
        if not isinstance(signal, Signal) or not _finite(signal.value):
            raise ValueError(f"{name}: signal needs a finite value")
        if not _aware(signal.known_at) or signal.known_at >= month.cutoff:
            raise ValueError(f"{name}: signal was not known before the cutoff")
        if not _finite(returns[name]) or returns[name] < -1:
            raise ValueError(f"{name}: return must be finite and at least -1")

    values = {name: signals[name].value for name in sorted(names)}
    high, low = (_basket(values, basket_size, highest) for highest in (True, False))
    high_return, low_return = (
        sum(weight * Fraction(returns[name]) for name, weight in basket.items())
        for basket in (high, low))
    gross, cost = high_return - low_return, 2 * Fraction(round_trip_cost)
    return Result(month.month,
                  *(tuple((name, float(basket[name])) for name in sorted(basket))
                    for basket in (high, low)),
                  *map(float, (high_return, low_return, gross, cost, gross - cost)))
