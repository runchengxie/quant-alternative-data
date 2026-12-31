"""Archive the CNINFO annual report index for one stock and one closed date interval.

Run from the repository root. Read the orgId from the stock's CNINFO page:

    python3 -B -m src.quant_alternative_data cn-collect --code 000001 --org-id ORG_ID \\
        --start 2016-01-01 --end 2025-12-31 --output /absolute/new/directory

The output directory must be outside any Git checkout. It receives request.json, the untouched
response pages as page-NNNN.json, and complete.json once every page agrees. The pages can be
passed to `filings.py`. Repeat the same command to resume: saved pages are checked again and only
missing ones are requested. A completed archive makes no requests.

* Only server and connection errors are retried, at most three attempts per page. A refusal
  (such as 403 or 429), redirect, non-JSON reply or inconsistent page stops the run.
* The category is CNINFO's own: it also holds summaries, revisions and notices. PDFs are not
  downloaded. A page with a non-PDF attachment is rejected by `cninfo_index.parse`.
* A total of 0 can also mean a wrong code or orgId. Check it on the CNINFO site.
* `completed_at` is when this archive was finished, not when a filing became available.
"""
import argparse
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import tempfile
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
import urllib.request

from ..paths import ROOT
from ..storage import git_marker
from .archive import NoRedirect
from ..processing.cninfo_index import parse

URL = "https://www.cninfo.com.cn/new/hisAnnouncement/query"
PAGE_SIZE = 30
MAX_PAGES = 100
MAX_BYTES = 16 * 1024 * 1024
PAGE_DELAY = 2
RETRY_DELAYS = (5, 20)
CHINA = timezone(timedelta(hours=8))


def build_form(code, org_id, start, end):
    if not re.fullmatch(r"[0-9]{6}", code) or not re.fullmatch(r"[A-Za-z0-9]{1,32}", org_id):
        raise ValueError("Expected a six-digit stock code and an alphanumeric orgId")
    if start > end or end >= datetime.now(CHINA).date():
        raise ValueError("Dates must be in order and end before today in China")
    return dict(pageSize=PAGE_SIZE, column="szse", tabName="fulltext", plate="",
                stock=f"{code},{org_id}", searchkey="", secid="", category="category_ndbg_szsh",
                trade="", seDate=f"{start}~{end}", sortName="", sortType="", isHLtitle="false")


def fetch(opener, form, page, sleep):
    request = urllib.request.Request(
        URL, data=urlencode({**form, "pageNum": page}).encode(),
        headers={"Accept": "application/json", "User-Agent": "quant-fundamental-research/0.1"})
    for delay in (*RETRY_DELAYS, None):
        try:
            with opener.open(request, timeout=45) as response:
                if response.status != 200:
                    raise ValueError(f"Page {page}: unexpected status {response.status}")
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError(f"Page {page}: response is too large")
            return raw
        except (OSError, HTTPException) as error:
            if isinstance(error, HTTPError):
                error.close()
                if error.headers and error.headers.get("Retry-After") is not None:
                    raise ValueError(f"Page {page}: HTTP {error.code}, stopped on Retry-After") from error
                if error.code < 500:
                    raise ValueError(f"Page {page}: stopped on HTTP {error.code}") from error
            if delay is None:
                raise ValueError(f"Page {page}: gave up after retries: {error}") from error
        sleep(delay)


def check_page(raw, page, form, total, seen):
    """Return (total, new IDs, security codes), or raise ValueError."""
    try:
        payload = json.loads(raw)
        rows = parse(payload)
        found = payload.get("totalAnnouncement")
        if found is None:
            found = payload.get("totalRecordNum")
        if found is None or found > PAGE_SIZE * MAX_PAGES:
            raise ValueError("missing or excessive total")
        if total not in (None, found):
            raise ValueError(f"total changed from {total} to {found}, use a new directory")
        records = payload["announcements"] or []
        ids = {row["announcement_id"] for row in rows}
        if len(ids) != len(records) or ids & seen:
            raise ValueError("duplicate announcement ID")
        if len(records) != min(PAGE_SIZE, found - PAGE_SIZE * (page - 1)):
            raise ValueError("record count does not match total")
        if payload.get("hasMore") is not (page * PAGE_SIZE < found):
            raise ValueError("hasMore does not match total")
        code, org_id = form["stock"].split(",")
        for record in records:
            # One issuer can have several codes, so orgId decides whenever it is supplied.
            owner = record.get("orgId")
            if (code not in record["secCode"].split(",") if owner is None
                    else not isinstance(owner, str) or org_id not in owner.split(",")):
                raise ValueError(f"announcement {record['announcementId']} is for another issuer")
        start, end = form["seDate"].split("~")
        for row in rows:
            day = datetime.fromtimestamp(row["announcement_time_ms"] / 1000, CHINA).date()
            if not start <= day.isoformat() <= end:
                raise ValueError(f"announcement {row['announcement_id']} is outside the dates")
    except ValueError as error:
        raise ValueError(f"Page {page}: {error}") from error
    return found, ids, {row["security_code"] for row in rows}


def read(path):
    """Return a saved file's bytes, or None if it does not exist."""
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Not a regular file: {path}")
    return path.read_bytes() if path.exists() else None


def save(path, raw):
    """Publish a complete file atomically and never replace an existing one."""
    handle, name = tempfile.mkstemp(prefix=".partial-", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.link(name, path)
    finally:
        os.unlink(name)


def encode(value):
    return json.dumps(value, indent=2, sort_keys=True).encode()


def prepare(output, form):
    if not output.is_absolute():
        raise ValueError("Output must be an absolute path")
    output = output.resolve()
    for folder in (output, *output.parents):
        if folder == ROOT or git_marker(folder):
            raise ValueError("Output must be outside any Git checkout")
    output.mkdir(parents=True, exist_ok=True)
    identity = encode(dict(url=URL, form=form))
    saved = read(output / "request.json")
    if saved is None:
        if any(not path.name.startswith(".partial-") for path in output.iterdir()):
            raise ValueError("Output is not empty and has no request.json")
        save(output / "request.json", identity)
    elif saved != identity:
        raise ValueError("Output belongs to a different request")
    return output


def collect(form, output, opener=None, sleep=time.sleep):
    """Fetch the missing pages, check them all and return the completion record."""
    output = prepare(output, form)
    opener = opener or urllib.request.build_opener(NoRedirect)
    complete = read(output / "complete.json")
    total, seen, codes, pages, requested = None, set(), set(), {}, False
    while total is None or len(pages) * PAGE_SIZE < total:
        page = len(pages) + 1
        path = output / f"page-{page:04d}.json"
        raw = read(path)
        new = raw is None
        if new:
            if complete is not None:
                raise ValueError(f"Completed archive is missing {path.name}")
            if requested:
                sleep(PAGE_DELAY)
            raw, requested = fetch(opener, form, page, sleep), True
        total, ids, found = check_page(raw, page, form, total, seen)
        if new:
            save(path, raw)
        seen |= ids
        codes |= found
        pages[path.name] = sha256(raw).hexdigest()
    if {path.name for path in output.glob("page-*")} != set(pages):
        raise ValueError("Output has unexpected pages")
    result = dict(total=total, security_codes=sorted(codes), pages=pages)
    if complete is not None:
        saved = json.loads(complete)
        if not isinstance(saved, dict) or saved != {
                **result, "completed_at": saved.get("completed_at")}:
            raise ValueError("Saved pages do not match complete.json")
        return saved
    result["completed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    save(output / "complete.json", encode(result))
    return result


def batch(lines, start, end, output, run=collect, sleep=time.sleep):
    forms = {}
    for line in lines:
        code, org = line.split()
        if code in forms:
            raise ValueError("Duplicate stock code")
        forms[code] = build_form(code, org, start, end)
    if not forms:
        raise ValueError("No issuers")
    results = {}
    for code, form in forms.items():
        if results:
            sleep(PAGE_DELAY)
        results[code] = run(form, output / code)["total"]
    return results


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__,
                                  formatter_class=argparse.RawDescriptionHelpFormatter)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--code", help="six-digit stock code")
    group.add_argument("--issuers", type=Path, help="one code and orgId per line")
    cli.add_argument("--org-id", help="CNINFO orgId of the issuer")
    cli.add_argument("--start", required=True, type=date.fromisoformat, help="YYYY-MM-DD")
    cli.add_argument("--end", required=True, type=date.fromisoformat, help="YYYY-MM-DD, inclusive")
    cli.add_argument("--output", required=True, type=Path, help="absolute path outside Git")
    args = cli.parse_args(argv)
    if (args.code is None) != (args.org_id is None):
        cli.error("Use --org-id only with --code")
    try:
        if args.issuers:
            lines = args.issuers.read_text(encoding="utf-8-sig").splitlines()
            print(json.dumps(batch(lines, args.start, args.end, args.output)))
            return
        form = build_form(args.code, args.org_id, args.start, args.end)
        print(json.dumps(collect(form, args.output)))
    except (ValueError, OSError) as error:
        cli.error(str(error))


if __name__ == "__main__":
    main()
