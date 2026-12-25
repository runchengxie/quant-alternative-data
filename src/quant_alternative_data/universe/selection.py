"""Build one market's monthly stock universe from explicit point-in-time snapshots.

Contract
* Supply one full-market Snapshot per month, including names that delisted later. Each month
  uses only its own snapshot: nothing is carried forward or read from a current list.
* `as_of` is a session. The cutoff falls after its close and before the next session opens;
  `execution_date` must be that next session. The caller supplies the complete calendar.
* `row_count` is the source's own full-market count, not len(rows).
* `available_at` is when the last field of a row became known, including any `delisted_on`.
  It must be strictly before the cutoff. Never put a later-learned delisting date in a row.
* `eligible` is the caller's point-in-time decision on security type and share line. Two
  eligible lines of one issuer block the month; this module does not choose between them.
* `listed_on` is the first listed day and `delisted_on` the first day no longer listed. An
  eligible name is listed on `as_of` and not known to be delisted by `execution_date`.
* `free_float_cap` is measured at the `as_of` close, in one currency for the whole market.
  Ranks run from the largest cap; equal caps are ordered by ascending `security_id`.

Every month in range is returned. "missing" has no snapshot and "blocked" failed a check; both
have `eligible` and `top` set to None. Fewer than `top_n` eligible names also blocks a month.
A malformed calendar, snapshot header or range raises ValueError. Source claims such as
`row_count`, `available_at` and calendar completeness cannot be verified here.
"""
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from math import isfinite


@dataclass(frozen=True)
class Session:
    day: date
    open_at: datetime
    close_at: datetime


@dataclass(frozen=True)
class Row:
    security_id: str
    issuer_id: str
    eligible: bool
    listed_on: date | None
    delisted_on: date | None
    free_float_cap: int | float | Decimal | None
    cap_date: date | None
    available_at: datetime | None


@dataclass(frozen=True)
class Snapshot:
    market: str
    as_of: date
    cutoff: datetime
    execution_date: date
    row_count: int
    rows: tuple[Row, ...]


@dataclass(frozen=True)
class Member:
    rank: int
    security_id: str
    issuer_id: str
    free_float_cap: int | float | Decimal


@dataclass(frozen=True)
class Month:
    month: str
    status: str  # ok, missing or blocked
    reasons: tuple[tuple[str, tuple[str, ...]], ...] = ()  # (reason, security IDs)
    as_of: date | None = None
    cutoff: datetime | None = None
    execution_date: date | None = None
    eligible: tuple[Member, ...] | None = None
    top: tuple[Member, ...] | None = None


def _aware(value):
    return isinstance(value, datetime) and value.utcoffset() is not None


def _text(value):
    return isinstance(value, str) and value == value.strip() != ""


def _rankable(cap):
    if isinstance(cap, Decimal):
        return cap.is_finite() and cap > 0
    return (type(cap) is int and cap > 0) or (type(cap) is float and isfinite(cap) and cap > 0)


def _calendar(sessions):
    sessions = tuple(sessions)
    for s in sessions:
        if type(s.day) is not date or not (_aware(s.open_at) and _aware(s.close_at)):
            raise ValueError("sessions need a date and timezone-aware times")
        if s.open_at.date() != s.day or s.close_at.date() != s.day:
            raise ValueError("Use exchange-local times for cash equity sessions")
        if s.open_at >= s.close_at:
            raise ValueError(f"session {s.day} closes before it opens")
    for a, b in zip(sessions, sessions[1:]):
        if a.day >= b.day or a.close_at > b.open_at:
            raise ValueError(f"sessions {a.day} and {b.day} overlap or are out of order")
    return {s.day: (s, after) for s, after in zip(sessions, sessions[1:] + (None,))}


def _row_error(row, snap, session):
    """Return why a row blocks the month, or None."""
    if not _text(row.security_id) or not _text(row.issuer_id):
        return "invalid_id"
    if type(row.eligible) is not bool:
        return "unknown_eligibility"
    if not _aware(row.available_at) or row.available_at >= snap.cutoff:
        return "not_available_at_cutoff"
    if not row.eligible:
        return None
    if type(row.listed_on) is not date or (row.delisted_on is not None and (
            type(row.delisted_on) is not date or row.delisted_on <= row.listed_on)):
        return "invalid_listing_dates"
    if not _listed(row, snap):
        return None
    if not _rankable(row.free_float_cap):
        return "missing_rank"
    if row.cap_date != snap.as_of:
        return "stale_or_future_cap"
    if row.available_at < session.close_at:
        return "cap_available_before_close"
    return None


def _listed(row, snap):
    return row.listed_on <= snap.as_of and (
        row.delisted_on is None or row.delisted_on > snap.execution_date)


def _repeated(values):
    seen, repeated = set(), set()
    for value in values:
        (repeated if value in seen else seen).add(value)
    return repeated


def _select(snap, calendar, top_n):
    """Return (reasons, ranked members) for one snapshot."""
    session, following = calendar.get(snap.as_of, (None, None))
    if session is None:
        return {"as_of_not_a_session": ()}, ()
    if following is None:
        return {"no_next_session": ()}, ()
    if not session.close_at < snap.cutoff < following.open_at:
        return {"cutoff_not_between_sessions": ()}, ()
    if snap.execution_date != following.day:
        return {"execution_not_next_session": ()}, ()

    rows, reasons = tuple(snap.rows), {}
    if type(snap.row_count) is not int or snap.row_count != len(rows):
        reasons["incomplete_snapshot"] = ()
    for row in rows:
        if error := _row_error(row, snap, session):
            reasons.setdefault(error, []).append(str(row.security_id))
    if reasons:
        return reasons, ()
    if repeated := _repeated(r.security_id for r in rows):
        return {"duplicate_security": repeated}, ()
    chosen = [r for r in rows if r.eligible and _listed(r, snap)]
    if repeated := _repeated(r.issuer_id for r in chosen):
        return {"duplicate_issuer": [r.security_id for r in chosen
                                     if r.issuer_id in repeated]}, ()
    if len(chosen) < top_n:
        return {"fewer_than_top_n": ()}, ()
    # Two stable sorts: negating a Decimal would round it to context precision.
    chosen.sort(key=lambda r: r.security_id)
    chosen.sort(key=lambda r: r.free_float_cap, reverse=True)
    return {}, tuple(Member(n, r.security_id, r.issuer_id, r.free_float_cap)
                     for n, r in enumerate(chosen, 1))


def build_universe(market, snapshots, sessions, first=(2016, 1), last=(2025, 12), top_n=800):
    """Return one Month per calendar month from `first` to `last`, both (year, month)."""
    if not _text(market):
        raise ValueError("market must be non-empty text")
    if type(top_n) is not int or top_n < 1:
        raise ValueError("top_n must be a positive integer")
    date(*first, 1), date(*last, 1)
    if first > last:
        raise ValueError("first month is after last month")
    calendar, by_month = _calendar(sessions), {}
    for snap in snapshots:
        if snap.market != market:
            raise ValueError(f"expected only {market!r} snapshots, got {snap.market!r}")
        if (type(snap.as_of) is not date or type(snap.execution_date) is not date
                or not _aware(snap.cutoff)):
            raise ValueError("snapshots need dates and a timezone-aware cutoff")
        key = (snap.as_of.year, snap.as_of.month)
        if not first <= key <= last:
            raise ValueError(f"snapshot {snap.as_of} is outside the requested range")
        if key in by_month:
            raise ValueError(f"two snapshots for {key[0]}-{key[1]:02d}")
        by_month[key] = snap

    result = []
    for index in range(first[0] * 12 + first[1] - 1, last[0] * 12 + last[1]):
        key = (index // 12, index % 12 + 1)
        name, snap = f"{key[0]}-{key[1]:02d}", by_month.get(key)
        if snap is None:
            result.append(Month(name, "missing", (("no_snapshot", ()),)))
            continue
        reasons, ranked = _select(snap, calendar, top_n)
        timing = (snap.as_of, snap.cutoff, snap.execution_date)
        if reasons:
            details = tuple((k, tuple(sorted(reasons[k]))) for k in sorted(reasons))
            result.append(Month(name, "blocked", details, *timing))
        else:
            result.append(Month(name, "ok", (), *timing, ranked, ranked[:top_n]))
    return tuple(result)
