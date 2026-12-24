"""Audit the IR index separately from the SEC exhibit pilot."""
import csv
from collections import Counter
from datetime import date, datetime, time
from zoneinfo import ZoneInfo
from pathlib import Path
import re
from urllib.parse import urlsplit

from .us1.pilot import available_at, timestamp

INDEX = Path(__file__).resolve().parents[2] / "us1/announcements.csv"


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


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", required=True)
    with INDEX.open(encoding="utf-8", newline="") as source:
        print(json.dumps(audit(csv.DictReader(source), parser.parse_args().as_of)))
