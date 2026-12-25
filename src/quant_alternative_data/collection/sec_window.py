"""Audit existing `sec_collect` archives for a range of filing years, offline and read-only.

Run from the repository root, giving one directory per issuer:

  python -m src.quant_alternative_data sec-window --from-year 2016 --to-year 2025 \\
      "$OUT"/sec/CIK*

Each issuer is checked on its own, so one bad archive does not hide the others:

* every file in the manifest must exist with its recorded SHA-256, and no other may be present;
* every historical page overlapping the years must be archived and must match the count and
  dates in the main file;
* a counted filing may not differ between files (checked by `filings.ingest`, which also merges
  repeated records);
* the main file must have been received after the last year ended, or late filings are absent.

`forms` counts distinct filings whose filing date is in the years, inclusive, with amendments
apart. It is null when the issuer has any issue, because the counts could be incomplete. Forms
outside `sec_index.FORMS`, such as 10-KT, are not counted.

The JSON report goes to stdout. Exit status is 0 if every issuer is ok, 1 if any has issues and
2 for invalid arguments. Hashes detect changes since collection, not errors at the SEC, and the
counts say nothing about when a filing became tradable.
"""
import argparse
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import re
import sqlite3

from .archive import Source, check
from ..processing.filings import ingest
from .sec_collect import BASE, MANIFEST, Archive, check_page, history
from ..processing.sec_index import FORMS, normalize_cik

ERRORS = (OSError, ValueError, RecursionError)


def _received(name, entry):
    """Check one manifest entry's metadata and return its UTC receipt date."""
    if entry.get("url") != BASE + name:
        raise ValueError("manifest URL does not match the file name")
    text = entry.get("received_at")
    moment = datetime.fromisoformat(text) if isinstance(text, str) else None
    if moment is None or moment.utcoffset() != timedelta(0):
        raise ValueError("manifest has no valid UTC receipt time")
    return moment.date()


def _verified(folder, cik, files, issues):
    """Return {name: receipt date} for intact files, adding every problem to issues."""
    good = {}
    for name, entry in sorted(files.items()):
        try:
            if not re.fullmatch(rf"CIK{cik}(-submissions-[0-9]{{3,6}})?\.json", name):
                raise ValueError("unexpected name in the manifest")
            state = check(Source(folder / name, entry["sha256"]))
            if state != "ok":
                raise ValueError("file is missing" if state == "missing" else "SHA-256 mismatch")
            good[name] = _received(name, entry)
        except ERRORS as error:
            issues.append(f"{name}: {error}")
    # Hidden files include the temporary files of an interrupted collection.
    issues += [f"{path.name}: not in the manifest" for path in sorted(folder.iterdir())
               if path.name not in {MANIFEST, *files} and not path.name.startswith(".")]
    return good


def _records(folder, cik, names, issues):
    """Return the distinct filings in the named files."""
    with closing(sqlite3.connect(":memory:")) as db:
        for name in names:
            try:
                ingest(db, [folder / name], cik=cik)
            except ERRORS as error:
                issues.append(str(error))
        return [json.loads(text) for text, in db.execute("SELECT record FROM filings")]


def audit(folder, first_year, last_year):
    """Return the report for one issuer directory."""
    folder, issues = Path(folder).resolve(), []
    subject = folder.name
    report = {"directory": str(folder), "cik": None, "status": "issues", "issues": issues,
              "index_received_on": None, "historical_pages": None, "forms": None}
    try:
        if not re.fullmatch(r"CIK[0-9]{10}", folder.name) or not folder.is_dir():
            raise ValueError("expected an existing CIK########## directory")
        cik = report["cik"] = normalize_cik(folder.name[3:])
        subject = MANIFEST
        if not (folder / MANIFEST).is_file():
            raise ValueError("file is missing")
        files, main = Archive(folder.parent, cik).files, f"CIK{cik}.json"
        good = _verified(folder, cik, files, issues)
        subject = main
        if main not in good:
            raise ValueError("not verified, so historical pages cannot be checked")
        report["index_received_on"] = good[main].isoformat()
        if good[main] <= date(last_year, 12, 31):
            issues.append(f"{main}: received before {last_year} ended")
        pages = history((folder / main).read_bytes(), cik)
    except ERRORS as error:
        issues.append(f"{subject}: {error}")
        return report

    issues += [f"{name}: not listed in the main file"
               for name in sorted(set(files) - {main, *pages})]
    needed = sorted(name for name, (_, first, last) in pages.items()
                    if first.year <= last_year and last.year >= first_year)
    usable = [main]
    for name in needed:
        try:
            if name in good:
                check_page((folder / name).read_bytes(), cik, pages[name])
                usable.append(name)
            elif name not in files:
                raise ValueError("needed for these years but not archived")
        except ERRORS as error:
            issues.append(f"{name}: {error}")
    report["historical_pages"] = {"listed": len(pages), "needed": len(needed),
                                  "checked": len(usable) - 1}
    records = _records(folder, cik, usable, issues)
    if not issues:
        counts = Counter(record["form"] for record in records if first_year
                         <= date.fromisoformat(record["filing_date"]).year <= last_year)
        report |= {"status": "ok", "forms": {form: counts[form] for form in sorted(FORMS)}}
    return report


def audit_all(folders, first_year, last_year):
    if not 1993 <= first_year <= last_year <= 9999:
        raise ValueError("Years must run from 1993 onwards, first to last")
    issuers = [audit(folder, first_year, last_year) for folder in folders]
    if not issuers:
        raise ValueError("No issuer directories")
    repeated = Counter(issuer["cik"] for issuer in issuers if issuer["cik"])
    for issuer in issuers:
        if repeated[issuer["cik"]] > 1:
            issuer["issues"].append("CIK was given more than once")
            issuer |= {"status": "issues", "forms": None}
    failed = sum(issuer["status"] != "ok" for issuer in issuers)
    return {"from_year": first_year, "to_year": last_year, "ok": len(issuers) - failed,
            "with_issues": failed, "issuers": issuers}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from-year", type=int, required=True)
    parser.add_argument("--to-year", type=int, required=True)
    parser.add_argument("directories", type=Path, nargs="+")
    args = parser.parse_args(argv)
    try:
        report = audit_all(args.directories, args.from_year, args.to_year)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(report, indent=1))
    return int(report["with_issues"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
