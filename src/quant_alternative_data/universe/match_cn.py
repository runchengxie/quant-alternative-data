"""Retrospective CNINFO coverage only. Never derive an execution date from these matches."""
import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
import sqlite3
from contextlib import closing

CHINA = timezone(timedelta(hours=8))
FULL = re.compile(r"(?:19|20)[0-9]{2}年年度报告(?:[（(].*?[）)])?")


def match(members, announcements, size=800):
    """Match to the first month end strictly after the source date, within one month."""
    months = {}
    for row in members:
        day = datetime.strptime(row["as_of"], "%Y%m%d").date()
        code, exchange = row["security"].split(".")
        if exchange not in ("SZ", "SH", "BJ") or not re.fullmatch("[0-9]{6}", code):
            raise ValueError("Unexpected A-share identifier")
        bucket = months.setdefault(day, set())
        if code in bucket:
            raise ValueError("Duplicate or ambiguous local code")
        bucket.add(code)
    calendar = sorted(months)
    keys = [d.year * 12 + d.month for d in calendar]
    if not keys or keys != list(range(keys[0], keys[-1]+1)) or any(
            len(group) != size for group in months.values()):
        raise ValueError("Incomplete or duplicate monthly cohort")
    for code, record in announcements:
        if not FULL.fullmatch(record["title"]) or "摘要" in record["title"]:
            continue
        day = datetime.fromtimestamp(record["announcement_time_ms"] / 1000, CHINA).date()
        period = day.year * 12 + day.month
        end = next((d for d in calendar if d > day), None)
        if period < keys[0] or end is None:
            status, end = "outside", None
        else:
            status = "selected" if code in months[end] else "absent"
        yield dict(code=code, announcement_id=record["announcement_id"], date=day.isoformat(),
                   month_end=end.isoformat() if end else "", status=status,
                   revision_hint=record["revision_hint"])


def events(db):
    query = """SELECT DISTINCT security,record FROM receipts JOIN filings USING(source,id)
               WHERE source='cninfo' ORDER BY security,record"""
    for security, raw in db.execute(query):
        yield security, json.loads(raw)


if __name__ == "__main__":
    import argparse
    from collections import Counter
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("database", "diagnostic", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.database.resolve().as_uri()+"?mode=ro", uri=True)) as db:
        with args.diagnostic.open(encoding="utf-8", newline="") as f:
            rows = list(match(csv.DictReader(f), events(db)))
    with args.output.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=("code", "announcement_id", "date", "month_end",
                                               "status", "revision_hint"))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(Counter(row["status"] for row in rows)))
