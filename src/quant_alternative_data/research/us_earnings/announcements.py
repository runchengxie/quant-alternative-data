"""Audit the IR index separately from the SEC exhibit pilot."""
import csv
from collections import Counter
from datetime import date, datetime, time
from zoneinfo import ZoneInfo
import re
from statistics import median
from urllib.parse import urlsplit

from ...paths import ARTIFACTS
from .pilot import available_at, timestamp

INDEX = ARTIFACTS / "us1/announcements.csv"


def audit(rows, as_of):
    cutoff = timestamp(as_of)
    counts = Counter()
    seen, urls = set(), set()
    for row in rows:
        key = (row["ticker"], row["fiscal_label"])
        url = urlsplit(row["url"])
        if (not all(key) or key in seen or row["url"] in urls
                or url.scheme != "https" or not url.hostname):
            raise ValueError("Invalid or duplicate announcement")
        seen.add(key)
        urls.add(row["url"])
        day = date.fromisoformat(row["release_date"])
        released = timestamp(row["published_at"] or None)
        received = timestamp(row["first_seen_at"] or None)
        if released and released.date() != day:
            raise ValueError("Release timestamp conflicts with local date")
        if (received is None and row["sha256"]) or (
            received and not re.fullmatch("[a-f0-9]{64}", row["sha256"])
        ):
            raise ValueError("Receipt requires a matching hash field")
        lower_bound = released or datetime.combine(day, time.min, ZoneInfo("America/New_York"))
        if received and received < lower_bound:
            raise ValueError("Receipt precedes publication")
        ready = available_at(dict(published_at=released, first_seen_at=received))
        counts["announcements"] += 1
        counts["timed"] += int(released is not None)
        counts["archived"] += int(received is not None)
        counts["visible"] += int(ready is not None and ready < cutoff)
    return dict(counts)


def delays(rows, as_of):
    """Calendar time from a stated release to a verified receipt, before cutoff."""
    rows = list(rows)
    result = audit(rows, as_of)
    cutoff = timestamp(as_of)
    hours = sorted((seen - public).total_seconds() / 3600 for r in rows
                   if (public := timestamp(r["published_at"] or None))
                   and (seen := timestamp(r["first_seen_at"] or None)) and seen < cutoff)
    result["receipt_hours"] = (dict(min=round(hours[0], 2), median=round(median(hours), 2),
                                    max=round(hours[-1], 2)) if hours else None)
    return result


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--delays", action="store_true")
    args = parser.parse_args()
    with INDEX.open(encoding="utf-8", newline="") as source:
        print(json.dumps((delays if args.delays else audit)(csv.DictReader(source), args.as_of)))
