"""Prepare a local Research Desk catalog from reviewed CNINFO index receipts."""

import argparse
from contextlib import closing
from datetime import date, datetime
import json
from pathlib import Path
import sqlite3

from ..collection.cn_pdf import reference
from .cninfo_index import CODE, ID
from .desk import SHA, STAMP, read_json


ENTITY = {"market", "issuer", "code", "from", "to", "aliases", "parent", "seen"}
REVIEW = {"id", "index_sha256", "market", "issuer", "day", "form", "published", "seen"}


def _time(value):
    if not isinstance(value, str) or not STAMP.fullmatch(value):
        raise ValueError("expected an offset timestamp")
    return datetime.fromisoformat(value)


def catalog(db, review):
    if (not isinstance(review, dict) or review.keys() != {"schema", "entities", "filings"}
            or review["schema"] != "cninfo-review.v1"
            or not isinstance(review["entities"], list)
            or not all(isinstance(e, dict) and e.keys() == ENTITY for e in review["entities"])
            or not isinstance(review["filings"], list) or not review["filings"]):
        raise ValueError("expected reviewed filings and dated entity mappings")
    selected, filings = set(), []
    for item in review["filings"]:
        if (not isinstance(item, dict) or item.keys() != REVIEW
                or not all(isinstance(item[k], str) and item[k].strip() for k in REVIEW - {"published"})
                or not ID.fullmatch(item["id"]) or item["id"] in selected
                or not SHA.fullmatch(item["index_sha256"])
                or item["market"] not in ("SSE", "SZSE", "BSE")
                or date.fromisoformat(item["day"]).isoformat() != item["day"]):
            raise ValueError("invalid or duplicate review")
        selected.add(item["id"])
        seen = _time(item["seen"])
        if item["published"] is not None and _time(item["published"]) > seen:
            raise ValueError("observation before publication")
        # Use only this reviewed page. A later page can add a security
        # and must never supply a link at this page's observation time.
        links = db.execute("""
            SELECT f.record, r.security FROM receipts r
            JOIN filings f USING (source, id)
            JOIN pages p USING (source, digest)
            WHERE r.source='cninfo' AND r.digest=? AND r.id=?
            ORDER BY r.security
        """, (item["index_sha256"], item["id"])).fetchall()
        if not links:
            raise ValueError("missing index receipt")
        record = json.loads(links[0][0])
        number, url, _ = reference(record)
        if number != item["id"]:
            raise ValueError("mismatched announcement")
        for _, code in links:
            if not CODE.fullmatch(code):
                raise ValueError("invalid security")
            filings.append(dict(item, code=code, title=record["title"], url=url,
                                body_sha256=None, amends=None, attachments=[], claims=[], subject=None))
    return dict(schema="disclosures.v1", entities=review["entities"], filings=filings)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("database", type=Path, help="existing filings index, read only")
    cli.add_argument("review", type=Path, help="cninfo-review.v1 JSON")
    args = cli.parse_args()
    try:
        uri = args.database.resolve(strict=True).as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.execute("BEGIN")
            result = catalog(db, read_json(args.review))
        data = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        if len(data.encode("utf-8")) + 1 > 2 * 1024 * 1024:
            raise ValueError("catalog exceeds Research Desk input limit")
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error):
        cli.error("Check the index, review, receipts and 2 MiB limit in docs/filings.md")
    print(data)
