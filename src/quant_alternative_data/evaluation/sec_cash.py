"""Revisit the working-capital forecast outside the original US pilot. No downloads."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from ..collection import sec_bulk, sec_collect
from ..processing.sec_index import normalize_cik
from . import cash_forecast, cash_inputs, edgar_check, sec_cohort

PILOT_SHA256 = "0cbb6c46a3aa2cb61bef6a3965173374c993975c0667c18f420f6c0c62ecc42d"
INDEX = (*sec_cohort.FIELDS, "audit")
METRICS = ("profit", "assets", "ocf", *cash_inputs.STEPS)
PANEL = (*cash_inputs.MATCH, *METRICS, "conflicts")


def pilot(path):
    raw = path.read_bytes()
    codes = raw.decode("ascii").splitlines()
    if hashlib.sha256(raw).hexdigest() != PILOT_SHA256 or len(set(codes)) != 191:
        raise ValueError("Expected the unmodified 191-issuer pilot")
    return set(codes)


def history(archive, name, cik):
    """Reject incomplete page lists and conflicting versions of the same accession."""
    if archive.getinfo(name).file_size > 64 * 1024**2:
        raise ValueError("Oversized submissions file")
    raw = archive.read(name)
    pages = sec_collect.history(raw, cik)
    company = json.loads(raw)
    blocks = [company["filings"]["recent"]]
    for filename, expected in pages.items():
        if expected[2] < date(2016, 1, 1):
            continue
        if archive.getinfo(filename).file_size > 64 * 1024**2:
            raise ValueError("Oversized history page")
        page = archive.read(filename)
        sec_collect.check_page(page, cik, expected)
        blocks.append(json.loads(page))
    found = {}
    sic = company.get("sic") or ""
    for block in blocks:
        for row in sec_cohort.annual(cik, sic, block):
            if row[4] < "2016-12-31":
                continue
            if row[7] not in {"0", "1"} or found.setdefault(row[2], row) != row:
                raise ValueError("Conflicting annual filing or XBRL indicator")
    return sic, list(found.values())


def select(submissions, facts, cik, previous, owners):
    name = f"CIK{cik}.json"
    if name not in submissions.NameToInfo:
        return "missing_index", []
    try:
        sic, rows = history(submissions, name, cik)
    except (KeyError, TypeError, ValueError, IndexError):
        return "history_review", []
    originals = [r[2] for r in rows if r[3] == "10-K"]
    for accession in originals:
        owners[accession].add(cik)
    if cik in previous:
        return "pilot", []
    if not originals:
        return "no_calendar_original", []
    if not isinstance(sic, str) or not re.fullmatch("[0-9]{4}", sic) or sic == "0000":
        return "missing_sic", []
    if 60 <= int(sic[:2]) <= 69:
        return "financial", []
    payload = sec_bulk.load(facts, name)
    try:
        if normalize_cik(payload.get("cik")) != cik:
            return "identity_review", []
    except ValueError:
        return "identity_review", []
    return "selected", rows


def index(folder, previous, out):
    inputs = {}
    for label, prefix in (("submissions", "bulkdata"), ("companyfacts", "xbrl")):
        sec_bulk.checked(folder, prefix, label)
        receipt = json.loads((folder / (label+".meta")).read_bytes())
        if datetime.fromisoformat(receipt["received_at"]) < datetime.fromisoformat("2026-06-01T04:00:00Z"):
            raise ValueError("Snapshot predates the last cutoff")
        inputs[label] = receipt
    out = cash_inputs.private_dir(out)
    counts, owners, selected = Counter(), defaultdict(set), set()
    with (ZipFile(folder/"submissions.zip") as sub, ZipFile(folder/"companyfacts.zip") as facts,
          (out/"index.csv").open("x", newline="") as stream,
          (out/"selection.csv").open("x", newline="") as reasons):
        if any(len(z.NameToInfo) != len(z.infolist()) for z in (sub, facts)):
            raise ValueError("Ambiguous ZIP members")
        writer, log = csv.writer(stream), csv.writer(reasons)
        writer.writerow(INDEX)
        log.writerow(("cik","status"))
        for name in sorted(facts.NameToInfo):
            if not re.fullmatch(r"CIK[0-9]{10}\.json", name):
                continue
            if (out/"STOP").exists():
                raise InterruptedError("Stopped by operator")
            cik = name[3:13]
            status, rows = select(sub, facts, cik, previous, owners)
            counts[status] += 1
            log.writerow((cik,status))
            if rows:
                selected.add(cik)
                writer.writerows((*r, "verified") for r in sorted(rows))
    if not selected:
        raise ValueError("No eligible issuers")
    joint = {cik for group in owners.values() if len(group)>1 for cik in group}
    result = dict(inputs=inputs, selection=dict(counts), shared=sorted(selected & joint),
                  index_sha256=cash_inputs.digest(out/"index.csv"))
    with (out/"selection.json").open("x") as stream:
        json.dump(result, stream, indent=2)
    return result


def records(path, fields):
    with path.open(newline="", encoding="utf-8") as source:
        rows = csv.DictReader(source, strict=True)
        if tuple(rows.fieldnames or ()) != fields:
            raise ValueError("Unexpected columns")
        for row in rows:
            if None in row or None in row.values():
                raise ValueError("Malformed record")
            yield row


def check_year(r, filings, sic, received):
    original = edgar_check.match_year(r, filings, int(r["year"]), sic, "verified", received)
    if not original and any(r[k] for k in (*METRICS, "conflicts")):
        raise ValueError("Unexpected values on an unavailable report")
    for name in r["conflicts"].split("|") if r["conflicts"] else ():
        if name.lower() not in METRICS or r[name.lower()]:
            raise ValueError("Invalid conflict marker")


def prepare(selection, panel, out):
    manifest = json.loads((selection/"selection.json").read_bytes())
    index_path = cash_inputs.checked(selection/"index.csv", manifest["index_sha256"])
    groups = defaultdict(list)
    sectors = {}
    for r in records(index_path, INDEX):
        groups[r["cik"], int(r["report"][:4])].append(r)
        if r["audit"] != "verified" or sectors.setdefault(r["cik"], r["sic"]) != r["sic"]:
            raise ValueError("Unverified or inconsistent issuer")
    expected = {(c, y) for c in sectors for y in sec_bulk.WINDOW}
    received = manifest["inputs"]["companyfacts"]["received_at"]
    statements = []
    for r in records(panel, PANEL):
        key = r["cik"], int(r["year"])
        if key not in expected:
            raise ValueError("Unexpected or repeated US issuer-year")
        expected.remove(key)
        check_year(r, groups[key], sectors[r["cik"]], received)
        statements.append(r)
    if expected:
        raise ValueError("Incomplete annual panel")
    rows = cash_inputs.us_rows(statements, statements, window=sec_bulk.WINDOW, joint=manifest["shared"])
    out = cash_inputs.private_dir(out)
    path = out/"accounts.csv"
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, cash_inputs.COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    result = dict(status=dict(Counter(r["status"] for r in statements)),
                  populated=sum(bool(r[k]) for r in statements for k in METRICS),
                  amendments=sum(int(r["amendments"]) for r in statements),
                  conflicts=dict(Counter(v for r in statements for v in r["conflicts"].split("|") if v)),
                  issuer_years=len(rows), panel_sha256=cash_inputs.digest(panel),
                  selection_sha256=cash_inputs.digest(selection/"selection.json"),
                  accounts_sha256=cash_inputs.digest(path))
    with (out/"summary.json").open("x") as stream:
        json.dump(result, stream, indent=2)
    return result


def verify_sources(folder, selection, panel):
    """Check every annual field with the independent offline EdgarTools parser."""
    manifest = json.loads((selection/"selection.json").read_bytes())
    index_path = cash_inputs.checked(selection/"index.csv", manifest["index_sha256"])
    archive = sec_bulk.checked(folder, "xbrl", "companyfacts")
    receipt = json.loads(archive.with_suffix(".meta").read_bytes())
    if receipt != manifest["inputs"]["companyfacts"]:
        raise ValueError("Different Companyfacts snapshot")
    tags = {k:v for k,v in edgar_check.BY_TAG.items() if v in METRICS} | edgar_check.CASH_TAGS

    def read(facts, cik, by_tag):
        if (selection/"STOP").exists():
            raise InterruptedError("Stopped by operator")
        name = f"CIK{cik}.json"
        if facts.getinfo(name).file_size > 64 * 1024**2:
            raise ValueError("Oversized Companyfacts member")
        parsed = edgar_check.parse_facts(facts.read(name), cik, by_tag, allow_no_gaap=True)
        return parsed, receipt["received_at"]

    with ZipFile(archive) as facts:
        result = edgar_check.check(index_path, facts, panel, tags, window=sec_bulk.WINDOW, read=read)
    return dict(result, selection_sha256=cash_inputs.digest(selection/"selection.json"))


def compare(folder, audit, reference, agreement, *, frozen=None):
    if audit.samefile(reference):
        raise ValueError("Supply different Java and numerical checks")
    receipt = json.loads((folder/"summary.json").read_bytes())
    match = json.loads(agreement.read_bytes())
    observations = sum(receipt["status"].values())
    expected = dict(panel_sha256=receipt["panel_sha256"], selection_sha256=receipt["selection_sha256"],
                    firms=observations // len(sec_bulk.WINDOW), observations=observations,
                    checks=observations * len(METRICS), populated=receipt["populated"])
    if (not match.get("edgartools") or any(match.get(k) != v for k, v in expected.items())
            or observations % len(sec_bulk.WINDOW) or receipt["issuer_years"] != expected["firms"] * len(cash_inputs.YEARS)):
        raise ValueError("Independent source agreement does not cover this panel")
    if frozen is not None:
        digests = {"selection.json":receipt["selection_sha256"], "panel.csv":receipt["panel_sha256"],
                   "accounts.csv":receipt["accounts_sha256"], "agreement.json":cash_inputs.digest(agreement)}
        if any(frozen.get(k) != v for k, v in digests.items()):
            raise ValueError("Different study fingerprint")
    path = cash_inputs.checked(folder/"accounts.csv", receipt["accounts_sha256"])
    with path.open(newline="") as stream:
        results, _ = cash_forecast.evaluate(cash_forecast.read(stream, us_only=True))
    for other in (audit, reference):
        with other.open(newline="") as stream:
            cash_forecast.verify(results, stream)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("index", help="Validate both SEC archives and exclude the original cohort")
    build.add_argument("folder", type=Path)
    build.add_argument("pilot", type=Path)
    build.add_argument("output", type=Path)
    source = commands.add_parser("verify", help="Check all six fields offline with EdgarTools")
    source.add_argument("folder", type=Path)
    source.add_argument("selection", type=Path)
    source.add_argument("panel", type=Path)
    convert = commands.add_parser("prepare", help="Check the Java panel against the original filing dates")
    convert.add_argument("selection", type=Path)
    convert.add_argument("panel", type=Path)
    convert.add_argument("output", type=Path)
    check = commands.add_parser("compare", help="Recompute and verify both independent error tables")
    check.add_argument("folder", type=Path)
    check.add_argument("audit", type=Path)
    check.add_argument("reference", type=Path)
    check.add_argument("agreement", type=Path)
    check.add_argument("--pages", action="store_true", help="Export only the frozen annual aggregates")
    args = parser.parse_args()
    if args.command == "index":
        result = index(args.folder, pilot(args.pilot), args.output)["selection"]
    elif args.command == "verify":
        result = verify_sources(args.folder, args.selection, args.panel)
    elif args.command == "prepare":
        result = prepare(args.selection, args.panel, args.output)
    else:
        from ..paths import SEC_CASH_FINGERPRINTS
        frozen = json.loads(SEC_CASH_FINGERPRINTS.read_bytes()) if args.pages else None
        result = compare(args.folder, args.audit, args.reference, args.agreement, frozen=frozen)
        if args.pages:
            print(cash_forecast.script(result, replay=True), end="")
            return
    print(json.dumps(result))


if __name__ == "__main__":
    main()
