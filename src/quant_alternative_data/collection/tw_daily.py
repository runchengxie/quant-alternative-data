"""Archive TWSE listed-company daily material information. No historical backfill."""
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
from contextlib import closing
import urllib.request

from .archive import NoRedirect
from .cn_collect import save
from ..storage import git_marker

URL = "https://openapi.twse.com.tw/v1/opendata/t187ap04_L"
TAIPEI = timezone(timedelta(hours=8))
LIMIT = 16 * 1024 * 1024


def day(value):
    if not re.fullmatch(r"[0-9]{7}", value):
        raise ValueError("Expected ROC year and MMDD")
    return date(int(value[:3]) + 1911, int(value[3:5]), int(value[5:]))


def normalize(raw):
    rows = json.loads(raw)
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty or invalid snapshot")
    dates, result = set(), {}
    for row in rows:
        if not isinstance(row, dict) or not all(isinstance(v, str) for v in row.values()):
            raise ValueError("Unexpected row")
        item = {k.strip(): v.strip() for k, v in row.items()}
        if len(item) != len(row) or not item.get("公司代號") or not item.get("主旨"):
            raise ValueError("Invalid event fields")
        issued = day(item.pop("出表日期", ""))
        dates.add(issued)
        clock = item.get("發言時間", "")
        if not re.fullmatch("[0-9]{1,6}", clock):
            raise ValueError("Invalid local clock")
        hms = item["發言時間"] = clock.zfill(6)
        stamp = datetime.combine(day(item.get("發言日期", "")),
                                 datetime.strptime(hms, "%H%M%S").time(), TAIPEI)
        if stamp.date() > issued:
            raise ValueError("Future disclosure")
        key = hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()
        result[key] = (item["公司代號"], stamp.isoformat(), item["主旨"])
    if len(dates) != 1:
        raise ValueError("Mixed reporting dates")
    return dates.pop(), result


def store(root, raw, received):
    root = root.resolve()
    if any(git_marker(p) for p in (root, *root.parents)):
        raise ValueError("Keep snapshots outside Git")
    issued, records = normalize(raw)
    if received.utcoffset() is None or issued > received.astimezone(TAIPEI).date():
        raise ValueError("Invalid receipt date")
    root.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(raw).hexdigest()
    path = root / (digest + ".json")
    if path.exists():
        if path.read_bytes() != raw:
            raise ValueError("Archive changed")
    else:
        save(path, raw)
    with closing(sqlite3.connect(root / "daily.sqlite")) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,code,announced,title,first_seen,source)")
        db.execute("CREATE TABLE IF NOT EXISTS pulls(received,issued,digest,records,added)")
        db.execute("CREATE TABLE IF NOT EXISTS members(digest,id,PRIMARY KEY(digest,id))")
        for key, fields in records.items():
            db.execute("INSERT OR IGNORE INTO events VALUES (?,?,?,?,?,?)",
                       (key, *fields, received.isoformat(), digest))
        added = db.total_changes
        db.executemany("INSERT OR IGNORE INTO members VALUES (?,?)", ((digest, k) for k in records))
        db.execute("INSERT INTO pulls VALUES (?,?,?,?,?)",
                   (received.isoformat(), issued.isoformat(), digest, len(records), added))
    return dict(issued=issued.isoformat(), distinct=len(records), added=added, sha256=digest,
                stale=(received.astimezone(TAIPEI).date()-issued).days > 4)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with urllib.request.build_opener(NoRedirect).open(URL, timeout=45) as response:
        body = response.read(LIMIT + 1)
        if response.status != 200 or len(body) > LIMIT:
            raise ValueError("Unexpected TWSE response")
    report = store(args.directory, body, datetime.now(timezone.utc))
    print(json.dumps(report))
    raise SystemExit(int(report["stale"]))
