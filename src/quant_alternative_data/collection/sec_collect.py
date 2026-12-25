"""Archive one issuer's SEC submissions index: the main file and its historical pages.

Run from the repository root, with one writer per archive. The archive must be an absolute
path outside any Git checkout:

  # Set SEC_IDENTITY privately to your actual name and contact email first.
  python -m src.quant_alternative_data sec-collect --cik 2488 \\
      --from-year 2016 --to-year 2025 --archive "$OUT/sec"

SEC_IDENTITY is required on every run and has no default. It is sent to data.sec.gov as the
User-Agent and is never printed or stored. Years are calendar years of filing, inclusive;
historical pages that overlap them are kept whole. The main file is always kept.

Files go to ARCHIVE/CIK##########/ under their SEC names. `collection.manifest` (JSON) holds
each URL, SHA-256 and UTC receipt time. Pass the *.json files to the `filings` module with
the same --cik.

Rerun the same command to resume: verified files are not requested again, so an archive
stays one snapshot. Use a new archive to pick up newer filings. A changed or unlisted file
stops the run and is left untouched. Only a missing file is downloaded again.

Requests start at least 1 second apart. Timeouts, connection errors, short responses and HTTP
429, 500, 502, 503 and 504 get up to 4 attempts, honouring Retry-After up to 60 seconds. Any
other status, including 403, a longer wait or a redirect stops the run at once.
This collects indexes, not filing documents, and does not establish when they were tradable.
"""
import argparse
from contextlib import closing
from datetime import date, datetime, timezone
from hashlib import sha256
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import time
import urllib.error
import urllib.request

from ..paths import ROOT as REPO
from ..storage import git_marker
from .archive import NoRedirect, Source, check
from ..processing.filings import ingest
from ..processing.sec_index import DAY, normalize_cik, parse

BASE = "https://data.sec.gov/submissions/"
MANIFEST = "collection.manifest"
# Printable ASCII words, then an email address.
IDENTITY = re.compile(r"[!-~]+( [!-~]+)* [!-?A-~]+@[!-?A-~]+\.[!-?A-~]+")
INTERVAL, TIMEOUT, ATTEMPTS, MAX_DELAY = 1.0, 45, 4, 60
MAX_BYTES = 64 * 1024 * 1024
RETRY = {429, 500, 502, 503, 504}


class Client:
    def __init__(self, identity):
        if not isinstance(identity, str) or len(identity) > 200 or not IDENTITY.fullmatch(identity):
            raise ValueError("Set SEC_IDENTITY to a name and contact email")
        self.headers = {"User-Agent": identity}
        self.opener = urllib.request.build_opener(NoRedirect)
        self.ready = 0.0

    def attempt(self, name):
        """Return (body, None, 0), or (None, problem, server delay) if a retry may help."""
        time.sleep(max(0.0, self.ready - time.monotonic()))
        self.ready = time.monotonic() + INTERVAL
        try:
            request = urllib.request.Request(BASE + name, headers=self.headers)
            with self.opener.open(request, timeout=TIMEOUT) as response:
                if response.status != 200:
                    raise ValueError(f"{name}: unexpected HTTP {response.status}")
                body = response.read(MAX_BYTES + 1)
                length = response.headers.get("Content-Length")
        except urllib.error.HTTPError as error:
            error.close()
            if error.code not in RETRY:
                raise ValueError(f"{name}: HTTP {error.code}, not retried") from None
            wait = error.headers.get("Retry-After", "0")
            if not re.fullmatch(r"[0-9]{1,9}", wait) or int(wait) > MAX_DELAY:
                raise ValueError(f"{name}: HTTP {error.code}, unsupported Retry-After") from None
            return None, f"HTTP {error.code}", int(wait)
        except (OSError, HTTPException) as error:
            return None, type(error).__name__, 0
        if len(body) > MAX_BYTES:
            raise ValueError(f"{name}: response is too large")
        if length is not None and length != str(len(body)):
            return None, "truncated response", 0
        return body, None, 0

    def get(self, name):
        for number in range(1, ATTEMPTS + 1):
            body, problem, wait = self.attempt(name)
            if problem is None:
                return body
            if number < ATTEMPTS:
                time.sleep(max(wait, 2 ** number))
        raise ValueError(f"{name}: {problem} after {ATTEMPTS} attempts")


def _day(value):
    if not isinstance(value, str) or not DAY.fullmatch(value):
        raise ValueError(f"invalid date {value!r}")
    return date.fromisoformat(value)


def history(raw, cik):
    """Validate a main file and return {page name: (count, first day, last day)}."""
    payload = json.loads(raw)
    parse(payload, cik)
    listed = payload["filings"].get("files") if "filings" in payload else None
    if not isinstance(listed, list):
        raise ValueError("main file has no list of historical pages")
    pages = {}
    for item in listed:
        if not isinstance(item, dict):
            raise ValueError("invalid historical page entry")
        name, count = item.get("name"), item.get("filingCount")
        if (not isinstance(name, str) or name in pages
                or not re.fullmatch(rf"CIK{cik}-submissions-[0-9]{{3,6}}\.json", name)):
            raise ValueError(f"invalid or repeated historical page name {name!r}")
        first, last = _day(item.get("filingFrom")), _day(item.get("filingTo"))
        if type(count) is not int or count < 1 or first > last:
            raise ValueError(f"invalid count or dates for {name}")
        pages[name] = count, first, last
    return pages


def check_page(raw, cik, expected):
    """Check a historical page against its entry in the main file."""
    count, first, last = expected
    payload = json.loads(raw)
    parse(payload, cik)
    if "filings" in payload:
        raise ValueError("expected a historical page")
    days = [_day(value) for value in payload["filingDate"]]
    if len(days) != count:
        raise ValueError(f"expected {count} filings, found {len(days)}")
    if min(days) < first or max(days) > last:
        raise ValueError("filing dates fall outside the listed range")


def write(path, raw):
    """Replace path in one step, so an interrupted write never leaves a partial file."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=".", suffix=".part")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, path)
    except BaseException:
        os.unlink(temporary)
        raise


class Archive:
    def __init__(self, root, cik):
        if not root.is_absolute():
            raise ValueError("Archive must be an absolute path")
        self.folder = (root / f"CIK{cik}").resolve()
        if self.folder.is_relative_to(REPO) or any(
                git_marker(parent) for parent in (self.folder, *self.folder.parents)):
            raise ValueError("Archive must be outside any Git checkout")
        self.folder.mkdir(parents=True, exist_ok=True)
        self.manifest, self.files = self.folder / MANIFEST, {}
        self.cik = cik
        if self.manifest.exists():
            saved = json.loads(self.manifest.read_bytes())
            files = saved.get("files") if isinstance(saved, dict) else None
            if not isinstance(files, dict) or saved.get("cik") != cik or not all(
                    isinstance(item, dict) and isinstance(item.get("sha256"), str)
                    for item in files.values()):
                raise ValueError(f"Invalid {MANIFEST}")
            self.files = files

    def load(self, client, name, validate):
        """Return (validated result, whether it was downloaded)."""
        path, entry = self.folder / name, self.files.get(name)
        if entry:
            state = check(Source(path, entry["sha256"]))
        else:
            state = "unlisted" if os.path.lexists(path) else "missing"
        if state not in ("ok", "missing"):
            raise ValueError(f"Refusing {state} file: {path}")
        raw = path.read_bytes() if state == "ok" else client.get(name)
        try:
            result = validate(raw)
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error
        if state == "missing":
            self.files[name] = {
                "url": BASE + name, "sha256": sha256(raw).hexdigest(),
                "received_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            # Manifest first: a crash in between leaves a missing file, which can be resumed.
            write(self.manifest, json.dumps({"cik": self.cik, "files": self.files}, indent=1,
                                            sort_keys=True).encode())
            write(path, raw)
        return result, state == "missing"


def collect(cik, first_year, last_year, root, identity):
    cik = normalize_cik(cik)
    if not 1993 <= first_year <= last_year <= 9999:
        raise ValueError("Years must run from 1993 onwards, first to last")
    client, archive = Client(identity), Archive(Path(root), cik)
    main_name = f"CIK{cik}.json"
    pages, fetched = archive.load(client, main_name, lambda raw: history(raw, cik))
    names, downloads = [main_name], int(fetched)
    for name, expected in sorted(pages.items()):
        if expected[1].year <= last_year and expected[2].year >= first_year:
            _, fetched = archive.load(client, name, lambda raw: check_page(raw, cik, expected))
            names.append(name)
            downloads += fetched
    # The importer also rejects one accession number that differs between files.
    with closing(sqlite3.connect(":memory:")) as db:
        found = ingest(db, [archive.folder / name for name in names], cik=cik)["inserted"]
    return {"cik": cik, "folder": str(archive.folder), "files": names, "downloaded": downloads,
            "historical_pages_outside_years": len(pages) + 1 - len(names),
            "indexed_filings_all_years": found}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cik", required=True)
    parser.add_argument("--from-year", type=int, required=True)
    parser.add_argument("--to-year", type=int, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(collect(args.cik, args.from_year, args.to_year, args.archive,
                                 os.environ.get("SEC_IDENTITY"))))
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
