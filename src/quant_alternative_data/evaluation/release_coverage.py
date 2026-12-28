"""Verify the frozen US1 release index against offline, individually receipted HTML."""

import argparse
from bisect import bisect_right
import csv
from datetime import time
from hashlib import file_digest
import json
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

from .event_study import instant, session_calendar
from .replay_lock import check_inputs, digest, lock_options, read_lock
from ..processing.desk import read_json
from ..research.us_earnings.announcements import INDEX, audit


def release_id(row):
    return f"ir.{row['ticker']}.{row['fiscal_label'].replace(' ', '')}"


def verified_files(rows, archive):
    """Only verify versions pinned by the reviewed index. Ignore other pages."""
    if not archive.is_dir():
        raise ValueError("expected local receipt directory")
    target = {row["url"]: row for row in rows if row["sha256"]}
    verified = set()
    for path in archive.glob("*.html.meta"):
        if path.is_symlink() or not path.is_file():
            raise ValueError("expected a regular receipt file")
        meta = read_json(path)
        row = target.get(meta["url"])
        if not row:
            continue
        if meta["sha256"] != row["sha256"] or instant(meta["first_seen"]) != instant(
            row["first_seen_at"]
        ):
            raise ValueError("receipt differs from reviewed version")
        raw = path.with_suffix("")
        if raw.is_symlink():
            raise ValueError("expected a regular HTML file")
        if not raw.is_file():
            continue
        with raw.open("rb") as f:
            if file_digest(f, "sha256").hexdigest() != row["sha256"]:
                raise ValueError("saved HTML differs from receipt")
        verified.add(release_id(row))
    return verified


def coverage(rows, panel, archive, as_of, *, lock=None):
    """Diagnose release timing. No original or feature content leaves the archive."""
    rows = list(rows)
    audit(rows, as_of)
    expected, start, opens = session_calendar(panel)
    cutoff = instant(as_of)
    if len(expected) != len(rows) or expected != {release_id(row) for row in rows}:
        raise ValueError("calendar must cover the complete frozen release list")
    ny = ZoneInfo("America/New_York")
    local = [op.astimezone(ny) for op in opens]
    if (
        panel["market"] != "NASDAQ"
        or any(op.time() != time(9, 30) or op.weekday() >= 5 for op in local)
        or not start < cutoff <= opens[-1]
    ):
        raise ValueError(
            "use Nasdaq regular opens through the first open at or after cutoff"
        )
    verified = verified_files(rows, archive)
    inputs = check_inputs(
        panel["market"], expected, start, opens, lock,
        index_sha256=digest(sorted(rows, key=release_id)),
        verified_sha256=digest(sorted(verified)),
    )
    missing_public, missing_receipt, unverified = [], [], []
    results = []
    for row in rows:
        key = release_id(row)
        if not row["published_at"]:
            missing_public.append(key)
        if not row["first_seen_at"]:
            missing_receipt.append(key)
        elif key not in verified:
            unverified.append(key)
        if key not in verified or not row["published_at"]:
            continue
        public, seen = instant(row["published_at"]), instant(row["first_seen_at"])
        if public < start:
            raise ValueError("calendar starts after a release")
        if seen >= cutoff:
            continue
        # The IR index checks that observation cannot predate publication.
        # Bisect strictly to the right on both clocks, including an exact open.
        i, j = bisect_right(opens, public), bisect_right(opens, seen)
        results.append(
            dict(
                id=key,
                sha256=row["sha256"],
                released=public.isoformat(),
                observed=seen.isoformat(),
                release_open=opens[i].isoformat(),
                first_open=opens[j].isoformat(),
                missed_opens=j - i,
                elapsed=opens[j] < cutoff,
                receipt_seconds=(seen - public).total_seconds(),
            )
        )
    elapsed = [r for r in results if r["elapsed"]]
    hours = [r["receipt_seconds"] / 3600 for r in results]
    return dict(
        schema="release-coverage.v1",
        market=panel["market"],
        as_of=as_of,
        expected=len(expected),
        verified=len(verified),
        missing_publication=sorted(missing_public),
        missing_receipt=sorted(missing_receipt),
        unverified=sorted(unverified),
        ready=len(results),
        pending=len(results) - len(elapsed),
        opened=len(elapsed),
        coverage=len(elapsed) / len(expected),
        timely=sum(r["missed_opens"] == 0 for r in elapsed),
        receipt_hours=dict(min=min(hours), median=median(hours), max=max(hours))
        if hours
        else None,
        rows=results,
        **inputs,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("calendar", type=Path)
    lock_options(p)
    p.add_argument(
        "--archive",
        required=True,
        type=Path,
        help="local directory of .html and .html.meta pairs",
    )
    p.add_argument(
        "--as-of",
        required=True,
        help="exclusive observation and regular-session cutoff",
    )
    args = p.parse_args()
    try:
        with INDEX.open(encoding="utf-8", newline="") as f:
            report = coverage(
                csv.DictReader(f), read_json(args.calendar), args.archive,
                args.as_of, lock=read_lock(args.lock),
            )
        data = json.dumps(report["input_lock"] if args.freeze else report, allow_nan=False)
    except (ValueError, TypeError, KeyError, OSError, OverflowError, csv.Error):
        p.error("Check the release index, receipts, calendar, input lock and cutoff. "
                "See docs/event-study.md")
    print(data)
