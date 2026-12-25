"""Import archived SEC submissions or CNINFO pages, committing one page at a time."""
import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from . import cninfo_index, sec_index


def ingest(db, paths, *, cik=None):
    source = "cninfo" if cik is None else "sec:" + sec_index.normalize_cik(cik)
    db.execute("""CREATE TABLE IF NOT EXISTS pages (
        source TEXT, digest TEXT, n INTEGER NOT NULL, PRIMARY KEY(source,digest))""")
    db.execute("""CREATE TABLE IF NOT EXISTS filings (
        source TEXT, id TEXT, record TEXT NOT NULL, PRIMARY KEY(source,id))""")
    db.execute("""CREATE TABLE IF NOT EXISTS receipts (
        source TEXT, digest TEXT, id TEXT, security TEXT,
        PRIMARY KEY(source,digest,id,security))""")
    stats = dict(imported=0, skipped=0, inserted=0)
    for path in paths:
        raw = Path(path).read_bytes()
        digest = sha256(raw).hexdigest()
        try:
            with db:
                if not db.execute("INSERT OR IGNORE INTO pages VALUES (?,?,0)",
                                  (source, digest)).rowcount:
                    stats["skipped"] += 1
                    continue
                payload = json.loads(raw)
                if cik is None:
                    if isinstance(payload, dict) and "query" in payload and "items" in payload:
                        if "announcements" in payload or not isinstance(payload["items"], list):
                            raise ValueError("Invalid archive wrapper")
                        payload = {"announcements": payload["items"]}
                    rows = cninfo_index.parse(payload)
                else:
                    rows = sec_index.parse(payload, cik)
                for row in rows:
                    key = row["announcement_id" if cik is None else "accession_number"]
                    security = row.pop("security_code", source.removeprefix("sec:"))
                    record = json.dumps(row, sort_keys=True, ensure_ascii=False, allow_nan=False)
                    if db.execute("INSERT OR IGNORE INTO filings VALUES (?,?,?)",
                                  (source, key, record)).rowcount:
                        stats["inserted"] += 1
                    elif db.execute("SELECT record FROM filings WHERE source=? AND id=?",
                                    (source, key)).fetchone()[0] != record:
                        raise ValueError(f"Conflicting filing {key}")
                    db.execute("INSERT INTO receipts VALUES (?,?,?,?)",
                               (source, digest, key, security))
                db.execute("UPDATE pages SET n=? WHERE source=? AND digest=?",
                           (len(rows), source, digest))
                stats["imported"] += 1
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
    return stats


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("database", type=Path)
    cli.add_argument("pages", type=Path, nargs="+")
    cli.add_argument("--cik", help="SEC issuer CIK (omit for CNINFO)")
    args = cli.parse_args()
    with closing(sqlite3.connect(args.database)) as connection:
        print(json.dumps(ingest(connection, args.pages, cik=args.cik)))
