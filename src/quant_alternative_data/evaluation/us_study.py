"""Build and check a US calendar-year operating study from local files. No network or price data."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from tempfile import TemporaryDirectory
from pathlib import Path

from src.quant_alternative_data.evaluation import edgar_check, sec_cohort
from src.quant_alternative_data.evaluation.international import TABLES, decompress, load_table, members, us_panel, number
from src.quant_alternative_data.evaluation.decade import digest
from src.quant_alternative_data.processing.sec_index import normalize_cik


def stage(path, sha256, folder):
    """Only expose the four allowlisted tables after validating the whole stream."""
    if folder.exists() or folder.is_symlink():
        raise FileExistsError(folder)
    with TemporaryDirectory(dir=folder.parent) as temp:
        source = Path(temp)/"tables"
        source.mkdir(mode=0o700)
        with decompress(path, sha256) as stream:
            for name, raw in members(stream):
                with (source/name).open("xb") as out:
                    out.write(raw)
        folder.mkdir(mode=0o700)
        for name in TABLES:
            (source/name).rename(folder/name)


def records(path, delimiter=","):
    with path.open(encoding="utf-8-sig", newline="") as source:
        yield from csv.DictReader(source, delimiter=delimiter)


def from_sec(rows, include_review=False):
    income, assets, flows, codes = {}, {}, {}, {}
    seen = set()
    for row in rows:
        if row["audit"] not in {"verified", "review"}:
            raise ValueError("Unknown index status")
        if row["audit"] == "review" and not include_review:
            continue
        cik, year = row["cik"], int(row["year"])
        key = cik, year
        if key in seen or codes.setdefault(cik, row["sic"][:2]) != row["sic"][:2]:
            raise ValueError("Repeated key or inconsistent issuer")
        seen.add(key)
        if row["status"] != "original":
            continue
        expense = number(row["rd"])
        # us_panel expects the SimFin expense sign. A negative SEC expense is not reinterpreted.
        income[key] = number(row["revenue"]), number(row["profit"]), -expense if expense is not None else None
        assets[key] = (number(row["assets"]),)
        flows[key] = (number(row["ocf"]),)
    if not codes or seen != {(c, y) for c in codes for y in edgar_check.WINDOW}:
        raise ValueError("Expected one row per issuer and fiscal year, including missing years")
    return dict(zip(TABLES, (income, assets, flows, codes)))


def published(rows):
    for r in rows:
        end = r["Report Date"]
        if end.endswith("-12-31") and end < r["Publish Date"] <= str(int(end[:4])+1)+"-05-31":
            yield r


def snapshot(folder):
    tables = {"LATEST": {}, "PUBLISHED": {}, "BOUNDED": {}}
    for name in TABLES:
        for mode, group in tables.items():
            source = records(folder/name, ";")
            if mode == "PUBLISHED" and name != "us-companies.csv":
                source = published(source)
            group[name] = load_table(name, source, mode == "BOUNDED")
    return tables


def unique_ids(rows):
    links, reverse = defaultdict(set), defaultdict(set)
    for r in rows:
        if not r["CIK"].strip("0") or not r["SimFinId"]:
            continue
        cik, sid = normalize_cik(r["CIK"]), r["SimFinId"]
        links[cik].add(sid)
        reverse[sid].add(cik)
    return {c: sid for c, ids in links.items() if len(ids) == 1 for sid in ids if len(reverse[sid]) == 1}


def subset(tables, industries, keys):
    # Keep the same CIKs and same static two-digit SIC for every source.
    reverse = {keys[c]: c for c in industries if c in keys}
    output = {}
    for name in TABLES:
        if name == "us-companies.csv":
            output[name] = {c: industries[c] for c in reverse.values()}
        else:
            output[name] = {(reverse[k], y): v for (k, y), v in tables[name].items() if k in reverse}
    return output


def steps(tables, y):
    income, assets, cash, industry = (tables[n] for n in TABLES)
    sample = {c for (c, year), (rev, _, _) in income.items() if year == y and rev and rev > 0}
    result = {"revenue": len(sample)}
    for label, keep in (
        ("profit_industry", lambda c: industry.get(c) and income[c, y][1] is not None),
        ("assets", lambda c: (assets.get((c, y), (None,))[0] or 0) > 0),
        ("cash_features", lambda c: cash.get((c, y), (None,))[0] is not None),
        ("next_profit", lambda c: income.get((c, y+1), (None, None))[1] is not None),
        ("pairs", lambda c: (assets.get((c, y+1), (None,))[0] or 0) > 0),
    ):
        sample = {c for c in sample if keep(c)}
        result[label] = len(sample)
    counts = Counter(industry[c] for c in sample)
    result["comparable"] = sum(n for n in counts.values() if n >= 5)
    return result


def check_snapshot(books, waterfall):
    rows = list(records(waterfall))
    expected = {(mode, y) for mode in books for y in range(2015, 2025)}
    if len(rows) != len(expected) or {(r["mode"], int(r["year"])) for r in rows} != expected:
        raise ValueError("Wrong waterfall coverage")
    for r in rows:
        computed = steps(books[r["mode"]], int(r["year"]))
        if (any(str(v) != r[k] for k, v in computed.items())
                or r["meets_count"] != str(computed["comparable"] >= 30).lower()):
            raise ValueError("Java and Python counts disagree for "+r["mode"]+" "+r["year"])


def summary(panel, agreement, simfin, waterfall):
    check = json.loads(agreement.read_bytes())
    if check["panel_sha256"] != digest(panel):
        raise ValueError("Check report does not match panel")
    rows = list(records(panel))
    if (not rows or check["observations"] != len(rows)
            or check["firms"] != len({r["cik"] for r in rows})
            or check["checks"] != len(rows)*len(edgar_check.CONCEPTS)
            or check["populated"] != sum(bool(r[k]) for r in rows for k in edgar_check.CONCEPTS)
            or check["edgartools"] != "6.7.0"):
        raise ValueError("Missing verification rows")
    books = snapshot(simfin)
    check_snapshot(books, waterfall)
    sec = from_sec(rows)
    codes = sec["us-companies.csv"]
    mapping = unique_ids(records(simfin/"us-companies.csv", ";"))
    aligned = {c: c for c in codes if c in mapping}
    common = subset(sec, codes, aligned)
    versions = {mode: subset(book, codes, mapping) for mode, book in books.items()}
    all_rows = from_sec(rows, include_review=True)
    # Use only shared outcome years in the source comparison. FY2025 is SEC-only.
    comparison = {}
    for year in range(2015, 2024):
        comparison[year] = {k: steps(v, year)["comparable"] for k, v in {**versions, "SEC": common}.items()}
    comparison[2024] = dict.fromkeys(versions) | {"SEC": steps(common, 2024)["comparable"]}
    primary = [r for r in rows if r["audit"] == "verified"]
    filings = Counter(r["accession"] for r in primary if r["accession"])
    shared = {r["cik"] for r in primary if filings[r["accession"]] > 1}
    # A joint filing may expose a parent and its subsidiaries. Drop all such issuers for this check.
    separate = from_sec([r for r in primary if r["cik"] not in shared])
    result = dict(verification=check, issuers=len(codes), one_to_one=len(aligned),
                  as_filed=us_panel(sec), with_review=us_panel(all_rows), comparable=comparison,
                  joint_issuers=len(shared), without_joint=us_panel(separate),
                  status=dict(Counter(r["status"] for r in primary)),
                  amendments=sum(int(r["amendments"]) for r in primary),
                  conflicts=dict(Counter(r["conflicts"] for r in primary if r["conflicts"])),
                  annual={y: steps(sec, y) for y in edgar_check.WINDOW},
                  availability_at_trade_time_verified=False)
    return result


def public_rows(result):
    """Allowlist the aggregates displayed on Pages. No holdings or issuer-level details."""
    rows = []
    for study in result["as_filed"]["years"]:
        y = str(study["year"])
        compare = result["comparable"][y]
        values = [study["year"], *(compare[k] for k in ("LATEST", "PUBLISHED", "BOUNDED", "SEC")),
                  result["annual"][y]["cash_features"]]
        for key in ("cash", "rd"):
            fields = study[key]
            values.extend((fields["comparable"], fields.get("raw"), fields.get("partial")))
        if not all(v is None or type(v) in (int, float) for v in values):
            raise ValueError("Only numeric aggregates can appear on Pages")
        rows.append(values)
    return "export const years = [\n" + ",\n".join(
        "  "+json.dumps(row, allow_nan=False) for row in rows) + "\n];"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    extract = sub.add_parser("stage", help="Verify USA.tar.zst and stage four CSVs in a new directory")
    extract.add_argument("archive", type=Path)
    extract.add_argument("folder", type=Path)
    extract.add_argument("--sha256", required=True, help="Expected SHA-256 from the trusted snapshot manifest")
    index = sub.add_parser("index", help="Create a deterministic, metadata-only index")
    index.add_argument("archive", type=Path)
    index.add_argument("--review", type=Path, help="Optional quarantined histories for sensitivity checks")
    check = sub.add_parser("check", help="Verify the Java panel with EdgarTools 6.7.0")
    compare = sub.add_parser("compare", help="Compare the verified panel to three SimFin screens")
    for name in ("index", "facts", "panel"):
        check.add_argument(name, type=Path)
    for name in ("panel", "agreement", "simfin", "waterfall"):
        compare.add_argument(name, type=Path)
    export = sub.add_parser("chart", help="Print the numeric public comparison for review")
    export.add_argument("summary", type=Path)
    args = cli.parse_args()
    if args.command == "stage":
        return stage(args.archive, args.sha256, args.folder)
    if args.command == "chart":
        print(public_rows(json.loads(args.summary.read_bytes())))
        return
    if args.command == "index":
        return sec_cohort.write_index(args.archive, args.review)
    if args.command == "check":
        result = edgar_check.check(args.index, args.facts, args.panel)
    else:
        result = summary(args.panel, args.agreement, args.simfin, args.waterfall)
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
