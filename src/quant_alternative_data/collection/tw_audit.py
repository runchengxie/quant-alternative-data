"""Check existing TWSE files and index. Historical matches never create receipts."""

import argparse
import hashlib
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date, datetime, time, timedelta
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

from .tw_daily import TAIPEI, day, normalize


def _snapshot(root, digest):
    if not re.fullmatch("[0-9a-f]{64}", digest):
        raise ValueError("Invalid snapshot digest")
    raw = (root / (digest + ".json")).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Snapshot digest mismatch")
    return normalize(raw)


def _verify_pull(db, root, pull, events):
    received, issued, digest, count, added = pull
    receipt = datetime.fromisoformat(received)
    issue, records = _snapshot(root, digest)
    if (
        receipt.utcoffset() is None
        or issue.isoformat() != issued
        or issue > receipt.astimezone(TAIPEI).date()
    ):
        raise ValueError("Inconsistent issue or receipt time")
    members = {key for (key,) in db.execute("SELECT id FROM members WHERE digest=?", (digest,))}
    if count != len(records) or members != records.keys():
        raise ValueError("Snapshot membership mismatch")
    before = len(events)
    announced = Counter()
    for key, fields in records.items():
        at = datetime.fromisoformat(fields[1])
        announced[at.date().isoformat()] += 1
        first = events.setdefault(key, (*fields, received, digest))
        if at > receipt or datetime.fromisoformat(first[3]) > receipt:
            raise ValueError("Invalid announcement or first receipt time")
    if added != len(events) - before:
        raise ValueError("Inconsistent first-seen count")
    return {
        "sha256": digest,
        "issued": issued,
        "received_taipei": receipt.astimezone(TAIPEI).isoformat(),
        "distinct": count,
        "added": added,
        "announced": dict(announced),
    }


def audit(root):
    """Replay ingestion in insertion order against one read-only database view."""
    uri = (root / "daily.sqlite").resolve(strict=True).as_uri() + "?mode=ro"
    events = {}
    with closing(sqlite3.connect(uri, uri=True)) as db:
        db.execute("BEGIN")
        pulls = [
            _verify_pull(db, root, pull, events)
            for pull in db.execute(
                "SELECT received,issued,digest,records,added FROM pulls ORDER BY rowid"
            )
        ]
        if not pulls:
            raise ValueError("Empty archive")
        indexed = {digest for (digest,) in db.execute("SELECT DISTINCT digest FROM members")}
        if indexed != {pull["sha256"] for pull in pulls}:
            raise ValueError("Orphaned snapshot membership")
        sql = "SELECT id,code,announced,title,first_seen,source FROM events"
        if {key: tuple(fields) for key, *fields in db.execute(sql)} != events:
            raise ValueError("Archived events or first receipts disagree")
    issued = {date.fromisoformat(p["issued"]) for p in pulls}
    first, last = min(issued), max(issued)
    absent = [first + timedelta(days=i) for i in range((last - first).days + 1)]
    return {
        "pulls": pulls,
        "distinct_events": len(events),
        "unobserved_issue_dates": [d.isoformat() for d in absent if d not in issued],
    }, events


class _ListedRows(HTMLParser):
    """Read the visible cells of MOPS t05st02 rows carrying a listed-company form."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self.cells = []
        self.in_cell = False
        self.listed = False

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            if self.listed:
                raise ValueError("Unclosed listed row")
            self.cells = []
            self.in_cell = False
        elif tag == "td":
            self.in_cell = True
            self.cells.append("")
        elif tag == "form" and re.fullmatch(r"sii_fm[0-9]+", dict(attrs).get("name") or ""):
            if self.listed or len(self.cells) != 6 or not self.in_cell:
                raise ValueError("Unexpected listed form layout")
            self.listed = True

    def handle_data(self, data):
        if self.in_cell:
            self.cells[-1] += data

    def handle_endtag(self, tag):
        if tag == "td":
            self.in_cell = False
        if tag == "tr" and self.listed:
            if len(self.cells) != 6 or self.in_cell:
                raise ValueError("Incomplete listed row")
            self.rows.append([s.strip() for s in self.cells])
            self.listed = False


def _key(code, at, title):
    text = "".join(title.split())
    if not code or not text:
        raise ValueError("Missing listed code or title")
    return code, at, text


def compare_history(events, requested, raw):
    """Compare distinct visible keys only. Body revisions can share a visible key."""
    page = _ListedRows()
    page.feed(raw.decode("utf-8"))
    page.close()
    if page.listed:
        raise ValueError("Truncated listed row")
    historical = []
    for stamp, clock, code, _, title, _ in page.rows:
        if not re.fullmatch(r"[0-9]{3}/[0-9]{2}/[0-9]{2}", stamp):
            raise ValueError("Invalid listed date")
        announced_on = day(stamp.replace("/", ""))
        if not re.fullmatch(r"[0-9]{2}:[0-9]{2}:[0-9]{2}", clock):
            raise ValueError("Invalid listed clock")
        at = datetime.combine(announced_on, time.fromisoformat(clock), TAIPEI)
        if announced_on == requested:
            historical.append(_key(code, at.isoformat(), title))
    if not historical:
        raise ValueError("No listed rows on requested date. Coverage unknown")
    # HTMLParser decodes visible MOPS cells once. Some JSON titles still contain
    # character references. Keep the original comparison as well as the decoded one.
    source = [
        (code, at, title)
        for code, at, title, _, _ in events.values()
        if datetime.fromisoformat(at).date() == requested
    ]
    original = {_key(*item) for item in source}
    daily = [_key(code, at, unescape(title)) for code, at, title in source]
    a, b = set(historical), set(daily)
    return {
        "announced": requested.isoformat(),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "other_dates": len(page.rows) - len(historical),
        "history_distinct": len(a),
        "daily_distinct": len(b),
        "history_collisions": len(historical) - len(a),
        "daily_collisions": len(daily) - len(b),
        "matched_before_daily_decode": len(a & original),
        "matched": len(a & b),
        "history_only": len(a - b),
        "daily_only": len(b - a),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--history",
        nargs=2,
        metavar=("YYYY-MM-DD", "SII_HTML"),
        action="append",
        default=[],
        help="compare a saved MOPS response",
    )
    args = parser.parse_args()
    report, events = audit(args.directory)
    report["history"] = [
        compare_history(events, date.fromisoformat(d), Path(path).read_bytes())
        for d, path in args.history
    ]
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
