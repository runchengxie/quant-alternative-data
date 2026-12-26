"""Freeze a FY2020 metadata-only US pilot from local submissions, before examining amounts."""
import csv
import hashlib
from itertools import zip_longest
import json
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
import sys

from src.quant_alternative_data.collection.sec_collect import BASE, history, check_page
from src.quant_alternative_data.collection.sec_window import audit
from src.quant_alternative_data.processing.sec_index import normalize_cik, parse

FIELDS = ("cik", "sic", "accession", "form", "report", "filed", "accepted", "xbrl")


def load_index(folder):
    """Validate on-disk bytes even for issuers that are not selected."""
    cik = normalize_cik(folder.name[3:])
    meta = json.loads((folder/"collection.manifest").read_bytes())
    if meta.get("cik") != cik:
        raise ValueError("Manifest CIK mismatch")
    files = meta["files"]
    main = f"CIK{cik}.json"
    source = (folder/main).read_bytes()
    pages = history(source, cik)
    if not set(files) <= {main, *pages} or main not in files:
        raise ValueError("Unexpected submissions page")
    company = json.loads(source)
    entries = {}
    for name, receipt in files.items():
        raw = source if name == main else (folder/name).read_bytes()
        if receipt.get("url") != BASE+name or hashlib.sha256(raw).hexdigest() != receipt.get("sha256"):
            raise ValueError(f"Bad receipt for {name}")
        if name == main:
            if datetime.fromisoformat(receipt["received_at"]).date() < date(2026, 6, 1):
                raise ValueError("Index predates the last cutoff")
            data = company["filings"]["recent"]
        else:
            check_page(raw, cik, pages[name])
            data = json.loads(raw)
        for record in annual(cik, company["sic"], data):
            if entries.setdefault(record[2], record) != record:
                raise ValueError("Conflicting filing")
    return entries, pages, set(files)


def annual(cik, sic, data):
    for i, form in enumerate(data["form"]):
        day = data["reportDate"][i]
        if form not in {"10-K", "10-K/A"} or not day.endswith("-12-31"):
            continue
        if not "2015-12-31" <= day <= "2025-12-31":
            continue
        yield (cik, sic, data["accessionNumber"][i], form, day, data["filingDate"][i],
               data["acceptanceDateTime"][i], str(int(data["isXBRL"][i])))


def choose(rows):
    """Five largest two-digit SIC groups by eligible CIKs. Selection uses a fixed digest order."""
    eligible = [(cik, sic[:2]) for cik, sic, _, form, day, filed, _, xbrl in rows
                if day == "2020-12-31" and form == "10-K" and xbrl == "1" and day < filed <= "2021-05-31"
                and len(sic) == 4 and sic.isdigit() and not 60 <= int(sic[:2]) <= 69]
    counts = Counter(cik for cik, _ in eligible)
    groups = defaultdict(set)
    for cik, industry in eligible:
        if counts[cik] == 1:
            groups[industry].add(cik)
    leaders = sorted(groups, key=lambda k: (-len(groups[k]), k))[:5]

    def order(cik):
        return hashlib.sha256(("sec-v1-fy2020-"+cik).encode()).digest()

    samples = [sorted(groups[k], key=order)[:40] for k in leaders]
    return [cik for row in zip_longest(*samples) for cik in row if cik]


def supplement(folder, cik, sic, name, expected):
    """A sensitivity check only. Do not change the archive's existing acceptance rules."""
    def verified(filename):
        source = folder/filename
        data = source.read_bytes()
        meta = json.loads(source.with_suffix(".meta").read_bytes())
        if hashlib.sha256(data).hexdigest() != meta["sha256"] or meta["url"] != BASE+filename:
            raise ValueError("Review receipt mismatch")
        return data

    main = verified(f"CIK{cik}.json")
    if history(main, cik).get(name) != expected:
        raise ValueError("Review directory changed")
    raw = verified(name)
    parse(raw, cik)
    data = json.loads(raw)
    count, first, last = expected
    if len(data["filingDate"]) != count:
        raise ValueError("Inconsistent history length")
    for day, form in zip(data["filingDate"], data["form"]):
        d = date.fromisoformat(day)
        if first <= d <= last:
            continue
        if d != last + timedelta(days=1) or form in {"10-K", "10-K/A"}:
            raise ValueError("Unresolved annual filing or date outside review limits")
    return list(annual(cik, sic, data))


def build(archive: Path, review: Path | None = None):
    issuers = {p.name[3:]: load_index(p) for p in sorted(archive.glob("CIK??????????")) if p.is_dir()}
    selected = choose(row for entries, _, _ in issuers.values() for row in entries.values())
    if not selected:
        raise ValueError("No cohort")
    output = []
    for cik in selected:
        entries, pages, files = issuers[cik]
        outcome = audit(archive/("CIK"+cik), 2016, 2025)
        missing = [name for name, (_, first, last) in pages.items()
                   if name not in files and first.year <= 2026 and last.year >= 2016]
        if set(outcome["issues"]) != {name+": needed for these years but not archived" for name in missing
                                      if pages[name][1].year <= 2025}:
            raise ValueError(f"Unexpected archive issue for {cik}")
        if missing and review:
            for name in missing:
                for row in supplement(review, cik, next(iter(entries.values()))[1], name, pages[name]):
                    if entries.setdefault(row[2], row) != row:
                        raise ValueError("Conflicting review accession")
        # Missing pages remain flagged even when the sensitivity input is available.
        output.extend([*row, "review" if missing else "verified"] for row in sorted(entries.values()))
    return output


def write_index(archive, review):
    rows = build(archive, review)
    writer = csv.writer(sys.stdout)
    writer.writerow((*FIELDS, "audit"))
    writer.writerows(rows)
