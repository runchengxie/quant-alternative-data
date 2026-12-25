"""Build the US monthly universe offline from supplied sessions and snapshots.

Run from the repository root. OUTPUT must be a new directory outside any Git checkout:

  python -m src.quant_alternative_data us-universe sessions.csv snapshots.jsonl OUTPUT \\
      [--from-year 2016] [--to-year 2025] [--top 800]

sessions.csv has the columns day,open_at,close_at: every US cash session in the range plus the
next one. Times are ISO 8601 with an offset and must fall at 09:30 and 16:00 or 13:00 in New
York. A gap of more than 5 days is rejected; a shorter omission cannot be detected.

snapshots.jsonl has one object per month with exactly the `universe.Snapshot` fields. `market`
is "US" and `rows` holds objects with exactly the `universe.Row` fields. Dates and times are
ISO text. Unknown Row values are null and block the month. See `universe` for each field.

`as_of` must be the last session of its month and `execution_date` the next session, whose
open follows the cutoff. IDs come only from that month's own rows: nothing is mapped to later
tickers or issuers, and no month is filled from another. The source must supply IDs as known
then; this cannot be verified here.

summary.json lists every month with its status, reasons and input hashes. members.csv holds the
full ranked universe of "ok" months only, with in_top marking the largest names. Exit status is
0 if all months are ok, 1 if any is missing or blocked, and 2 for malformed input.
"""
import argparse
from collections import Counter
import csv
from dataclasses import fields, replace
from datetime import date, datetime, time
from decimal import Decimal
from functools import lru_cache
from hashlib import sha256
import io
import json
from pathlib import Path
from ..storage import git_marker
import shutil
import tempfile
from zoneinfo import ZoneInfo

from .coverage import month_ends
from .selection import Row, Session, Snapshot, build_universe

NEW_YORK = ZoneInfo("America/New_York")
MAX_GAP_DAYS = 5
MEMBER_COLUMNS = ("month", "as_of", "execution_date", "rank", "in_top", "security_id",
                  "issuer_id", "free_float_cap")


@lru_cache(maxsize=65536)
def _parse(kind, text):
    value = kind.fromisoformat(text)
    if kind is date and value.isoformat() != text:
        raise ValueError(f"expected YYYY-MM-DD, got {text!r}")
    return value


def _record(cls, item, **kinds):
    """Build cls from an object with exactly its fields, parsing non-null dates and times."""
    names = {f.name for f in fields(cls)}
    if not isinstance(item, dict) or set(item) != names:
        raise ValueError(f"expected exactly these {cls.__name__} fields: "
                         + ", ".join(sorted(names)))
    values = dict(item)
    for name, kind in kinds.items():
        if values[name] is not None:
            if not isinstance(values[name], str):
                raise ValueError(f"{name} must be ISO text or null")
            values[name] = _parse(kind, values[name])
    return cls(**values)


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("repeated JSON key")
    return result


def _constant(text):
    raise ValueError(f"{text} is not valid JSON")


def read_sessions(raw):
    """Return validated US sessions from CSV bytes."""
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != ["day", "open_at", "close_at"]:
        raise ValueError("sessions need the columns day,open_at,close_at")
    sessions = []
    for item in reader:
        try:
            session = _record(Session, item, day=date, open_at=datetime, close_at=datetime)
            if None in (session.open_at.utcoffset(), session.close_at.utcoffset()):
                raise ValueError("times need an offset")
            session = replace(session, open_at=session.open_at.astimezone(NEW_YORK),
                              close_at=session.close_at.astimezone(NEW_YORK))
            if (session.day.weekday() > 4 or session.open_at.time() != time(9, 30)
                    or session.close_at.time() not in (time(13), time(16))):
                raise ValueError("not a regular US session in New York time")
            if sessions and not 0 < (session.day - sessions[-1].day).days <= MAX_GAP_DAYS:
                raise ValueError("sessions are out of order or have a gap")
        except (AttributeError, ValueError) as error:
            raise ValueError(f"sessions line {reader.line_num}: {error}") from error
        sessions.append(session)
    return sessions


def read_snapshots(lines, digest):
    """Yield one Snapshot per JSON line, adding the bytes read to digest."""
    for number, line in enumerate(lines, 1):
        digest.update(line)
        try:
            item = json.loads(line, object_pairs_hook=_unique, parse_float=Decimal,
                              parse_constant=_constant)
            snapshot = _record(Snapshot, item, as_of=date, cutoff=datetime, execution_date=date)
            if not isinstance(snapshot.rows, list):
                raise ValueError("rows must be a list")
            snapshot = replace(snapshot, rows=tuple(
                _record(Row, row, listed_on=date, delisted_on=date, cap_date=date,
                        available_at=datetime) for row in snapshot.rows))
        except ValueError as error:
            raise ValueError(f"snapshots line {number}: {error}") from error
        yield snapshot


def build(sessions, snapshots, from_year=2016, to_year=2025, top_n=800):
    """Return build_universe months, also blocking any not taken at the month's last session."""
    ends = month_ends([f"{s.day:%Y%m%d}" for s in sessions], from_year, to_year)
    months = build_universe("US", snapshots, sessions, (from_year, 1), (to_year, 12), top_n)
    result = []
    for month, (last, _) in zip(months, ends, strict=True):
        if month.as_of and f"{month.as_of:%Y%m%d}" != last:
            reasons = month.reasons + (("as_of_not_last_session", ()),)
            month = replace(month, status="blocked", reasons=tuple(sorted(reasons)),
                            eligible=None, top=None)
        result.append(month)
    return result


def _describe(month, opens):
    ready = month.status == "ok"
    return {"month": month.month, "status": month.status,
            "reasons": {reason: list(names) for reason, names in month.reasons},
            "as_of": month.as_of and month.as_of.isoformat(),
            "cutoff": month.cutoff and month.cutoff.isoformat(),
            "execution_date": month.execution_date and month.execution_date.isoformat(),
            "execution_open_at": opens[month.execution_date].isoformat() if ready else None,
            "eligible": len(month.eligible) if ready else None,
            "top": len(month.top) if ready else None}


def run(sessions_path, snapshots_path, output, from_year=2016, to_year=2025, top_n=800):
    """Write summary.json and members.csv to a new directory and return the summary."""
    output = Path(output).resolve()
    if output.exists():
        raise ValueError("OUTPUT already exists")
    if any(git_marker(parent) for parent in output.parents):
        raise ValueError("OUTPUT must be outside any Git checkout")
    raw, digest = Path(sessions_path).read_bytes(), sha256()
    sessions = read_sessions(raw)
    with Path(snapshots_path).open("rb") as lines:
        months = build(sessions, read_snapshots(lines, digest), from_year, to_year, top_n)
    opens = {s.day: s.open_at for s in sessions}
    counts = Counter(month.status for month in months)
    summary = {"market": "US", "from_year": from_year, "to_year": to_year, "top_n": top_n,
               "sessions_sha256": sha256(raw).hexdigest(), "snapshots_sha256": digest.hexdigest(),
               "counts": {status: counts[status] for status in ("ok", "missing", "blocked")},
               "months": [_describe(month, opens) for month in months]}
    output.parent.mkdir(parents=True, exist_ok=True)
    draft = Path(tempfile.mkdtemp(dir=output.parent, prefix=".us_universe-"))
    try:
        with (draft / "members.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(MEMBER_COLUMNS)
            for month in months:
                for m in month.eligible or ():
                    writer.writerow((month.month, month.as_of, month.execution_date, m.rank,
                                     int(m.rank <= top_n), m.security_id, m.issuer_id,
                                     m.free_float_cap))
        (draft / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
        draft.rename(output)
    except BaseException:
        shutil.rmtree(draft, ignore_errors=True)
        raise
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sessions", type=Path)
    parser.add_argument("snapshots", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--from-year", type=int, default=2016)
    parser.add_argument("--to-year", type=int, default=2025)
    parser.add_argument("--top", type=int, default=800)
    args = parser.parse_args(argv)
    try:
        summary = run(args.sessions, args.snapshots, args.output, args.from_year, args.to_year,
                      args.top)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(summary["counts"]))
    for month in summary["months"]:
        if month["status"] != "ok":
            print(month["month"], month["status"], ", ".join(
                f"{reason} ({len(names)})" if names else reason
                for reason, names in month["reasons"].items()))
    return int(summary["counts"]["ok"] != len(summary["months"]))


if __name__ == "__main__":
    raise SystemExit(main())
