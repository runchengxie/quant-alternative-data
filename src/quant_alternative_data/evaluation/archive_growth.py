"""Compare two approved annual-report inventories offline. Never discover new files."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re

from src.quant_alternative_data.storage import git_marker

SOURCE = re.compile(
    r"https://static\.cninfo\.com\.cn/finalpage/([0-9]{4}-[0-9]{2}-[0-9]{2})/([0-9]+)\.(?:pdf|PDF)"
)
HEADER = ("code", "year", "url", "sha256", "path")


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        records = csv.DictReader(stream, strict=True)
        if not records.fieldnames or len(records.fieldnames) != len(set(records.fieldnames)):
            raise ValueError("Missing or repeated headers")
        rows = list(records)
    if not rows or any(None in r or None in r.values() for r in rows):
        raise ValueError("Empty or malformed input")
    return rows


def registry(root, base, supplement):
    ids, hashes, names, pairs = set(), set(), set(), set()
    for group, rows in (("base", base), ("supplement", supplement)):
        for item in rows:
            if not set(HEADER).issubset(item):
                raise ValueError("Incomplete registry")
            year, code = item["year"], item["code"]
            src = SOURCE.fullmatch(item["url"])
            if (
                not src
                or not re.fullmatch("[0-9]{6}", code)
                or not re.fullmatch("20[0-9]{2}", year)
                or int(year) > 2025
                or date.fromisoformat(src[1]).year != int(year) + 1
                or not re.fullmatch("[0-9a-f]{64}", item["sha256"])
            ):
                raise ValueError("Invalid filing identity")
            path = Path(item["path"])
            if group == "supplement":
                if (
                    year != "2025"
                    or (code, year) in pairs
                    or path.stem != src[2]
                    or not path.is_absolute()
                    or not path.is_relative_to(root)
                ):
                    raise ValueError("Invalid or overlapping FY2025 supplement")
                path = path.relative_to(root)
            if (
                path.is_absolute()
                or ".." in path.parts
                or path.suffix not in (".pdf", ".PDF")
                or any(not re.fullmatch("[0-9A-Za-z_-][0-9A-Za-z_.-]*", p) for p in path.parts)
            ):
                raise ValueError("Untrusted registry path")
            if src[2] in ids or item["sha256"] in hashes or path in names:
                raise ValueError("Repeated announcement, file or digest")
            ids.add(src[2])
            hashes.add(item["sha256"])
            names.add(path)
            pairs.add((code, year))
            yield {key: item[key] for key in HEADER} | dict(path=path.as_posix(), batch=group)


def prepare(root, base, supplement, output, base_hash, supplement_hash):
    """Require digests from the approved inventory before reading rows. Java verifies the PDFs."""
    if (
        not root.is_dir()
        or root.resolve() != root
        or not output.is_absolute()
        or output.resolve() != output
        or any(git_marker(q) for q in (output, *output.parents))
    ):
        raise ValueError("Use canonical paths outside Git")
    if (digest(base), digest(supplement)) != (base_hash, supplement_hash):
        raise ValueError("Unapproved inventory digest")
    rows = list(registry(root, read(base), read(supplement)))
    if (digest(base), digest(supplement)) != (base_hash, supplement_hash):
        raise ValueError("Inventory changed")
    output.mkdir(mode=0o700)
    with (output / "registry.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=(*HEADER, "batch"))
        writer.writeheader()
        writer.writerows(rows)
    manifest = dict(
        base=base_hash,
        supplement=supplement_hash,
        registry=digest(output / "registry.csv"),
        rows=Counter(r["batch"] for r in rows),
    )
    (output / "inputs.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest["rows"]))


def spans(rows):
    """Count distinct consecutive years with DuckDB. Separate missing windows from zero."""
    import duckdb

    with duckdb.connect(config={"threads": 2, "enable_external_access": False}) as db:
        db.execute("create table archive(code varchar, fy integer, size bigint)")
        db.executemany(
            "insert into archive values(?,?,?)", [(r["code"], r["year"], r["size"]) for r in rows]
        )
        records = db.execute("""
            with keys as (
                select code, fy, count(*) as files, sum(size) as nbytes from archive group by code,fy
            ), islands as (
                select *, fy-row_number() over(partition by code order by fy) as island from keys
            ), runs as (
                select *, row_number() over(partition by code,island order by fy) as n from islands
            )
            select fy, sum(files), sum(nbytes), count(*), countif(n>=2), countif(n>=5), countif(n>=10)
            from runs group by fy order by fy""").fetchall()
    return {
        y: dict(year=y, files=files, bytes=size, codes=cnt, pairs=two, five=five, ten=ten)
        for y, files, size, cnt, two, five, ten in records
    }


def snapshot(rows):
    from .filing_counts import coverage

    check = coverage(rows)
    results = spans(rows)
    first = min(results)
    keys = {(r["code"], r["year"]) for r in rows}
    for counts in check["years"]:
        end = counts["year"]
        counts["ten"] = sum(
            all((code, y) in keys for y in range(end - 9, end + 1)) for code, year in keys if year == end
        )
        got = results[counts["year"]]
        if any(got[k] != v for k, v in counts.items()):
            raise ValueError("Code-year counts differ")
    years = []
    for y in range(first, 2026):
        row = results.get(y, dict(year=y, files=0, bytes=0, codes=0, pairs=0, five=0, ten=0))
        for key, width in (("pairs", 2), ("five", 5), ("ten", 10)):
            if y - first + 1 < width:
                row[key] = None
        years.append(row)
    if (
        sum(x["codes"] for x in years) != check["code_years"]
        or check["hashes"] != len(rows)
        or sum(x["files"] for x in years) != len(rows)
        or sum(x["bytes"] for x in years) != sum(r["size"] for r in rows)
    ):
        raise ValueError("Incomplete or repeated coverage")
    return dict(
        files=len(rows),
        codes=check["codes"],
        code_years=check["code_years"],
        multi=check["multiple_versions"],
        bytes=sum(r["size"] for r in rows),
        years=years,
    )


def listing_dates(path, fingerprint, codes):
    """Limit the local parquet projection to the fixed five-year cohort."""
    import duckdb

    if (
        not path.is_file()
        or not path.is_absolute()
        or path.resolve() != path
        or digest(path) != fingerprint
    ):
        raise ValueError("Use a verified local instrument snapshot")
    with duckdb.connect(config={"threads": 2}) as db:
        matched = db.execute(
            """
            select ts_code, list_date, delist_date from read_parquet(?,hive_partitioning=false)
            where left(ts_code,6) in (select unnest(?::varchar[]))""",
            [str(path), sorted(codes)],
        ).fetchall()
    if digest(path) != fingerprint:
        raise ValueError("Instrument snapshot changed")
    return matched


def cohort(keys, codes, listings):
    """A retrospective year-end listing screen. Never infer a mandatory filing."""
    dates = defaultdict(list)
    for symbol, first, last in listings:
        if symbol[:6] in codes:
            dates[symbol[:6]].append((symbol, first, last))

    def parse(raw):
        if not raw or not re.fullmatch("[0-9]{8}", raw):
            raise ValueError("No valid listing date")
        return date.fromisoformat(raw)

    early = set()
    later = unknown = 0
    for code in codes:
        if len(dates[code]) != 1:
            unknown += 1
            continue
        ((symbol, first, last),) = dates[code]
        try:
            start, end = parse(first), parse(last) if last else date.max
        except ValueError:
            unknown += 1
            continue
        if (
            not re.fullmatch(r"[0-9]{6}\.(?:SH|SZ|BJ)", symbol)
            or start > date(2025, 12, 31)
            or end <= date(2025, 12, 31)
        ):
            unknown += 1
        elif start > date(2016, 12, 31):
            later += 1
        else:
            early.add(code)
    missing = [sum((c, y) not in keys for c in early) for y in range(2016, 2021)]
    gaps = Counter(sum((c, y) not in keys for y in range(2016, 2021)) for c in early)
    distribution = [gaps[i] for i in range(6)]
    if sum(missing) != sum(i * n for i, n in enumerate(distribution)):
        raise ValueError("Missing years do not reconcile")
    return dict(early=len(early), later=later, unknown=unknown, missing=missing, distribution=distribution)


def compare(folder, audit, instruments=None, fingerprint=None):
    from .filing_counts import join_audit

    manifest = json.loads((folder / "inputs.json").read_bytes())
    path = folder / "registry.csv"
    if digest(path) != manifest["registry"]:
        raise ValueError("Changed registry")
    records = read(path)
    groups = Counter(r["batch"] for r in records)
    if groups != manifest["rows"] or set(groups) != {"base", "supplement"}:
        raise ValueError("Unexpected batches")
    # The input here is the pinned, already screened development registry from prepare.
    checked = join_audit(records, audit)
    if any(r["status"] != "ok" for r in checked):
        raise ValueError("Incomplete PDF verification")
    base = [r for r, s in zip(checked, records, strict=True) if s["batch"] == "base"]
    extra = [r for r, s in zip(checked, records, strict=True) if s["batch"] == "supplement"]
    baseline, current = snapshot(base), snapshot(checked)
    old = {(r["code"], r["year"]) for r in base}
    seen = {c for c, _ in old}
    added = dict(first=0, interrupted=0, short=0, long=0)
    for r in extra:
        code = r["code"]
        if code not in seen:
            added["first"] += 1
        elif (code, 2024) not in old:
            added["interrupted"] += 1
        elif all((code, y) in old for y in range(2021, 2025)):
            added["long"] += 1
        else:
            added["short"] += 1
    before = baseline["years"][-1]
    after = current["years"][-1]
    if (
        current["codes"] - baseline["codes"] != added["first"]
        or current["code_years"] - baseline["code_years"] != sum(added.values())
        or after["codes"] - before["codes"] != len(extra)
        or (after["pairs"] or 0) - (before["pairs"] or 0) != added["long"] + added["short"]
        or (after["five"] or 0) - (before["five"] or 0) != added["long"]
    ):
        raise ValueError("Growth totals differ")
    report = dict(base=baseline, updated=current, added=added)
    if (instruments is None) != (fingerprint is None):
        raise ValueError("Specify both the instrument file and its digest")
    if instruments is not None:
        keys = {(r["code"], r["year"]) for r in checked}
        five = {c for c, y in keys if y == 2025 and all((c, t) in keys for t in range(2021, 2025))}
        if len(five) != (after["five"] or 0):
            raise ValueError("Five-year cohort differs")
        report["cohort"] = cohort(keys, five, listing_dates(instruments, fingerprint, five))
    return report


def backfill(folder, previous, proof, excluded):
    """Reconcile an append-only historical extension against the reviewed 2025 baseline."""
    from .filing_counts import join_audit

    def pinned(path, name):
        if path.is_symlink() or digest(path) != proof[name]:
            raise ValueError("Unapproved inventory digest")
        rows = read(path)
        if digest(path) != proof[name]:
            raise ValueError("Inventory changed during read")
        return rows

    before = pinned(previous, "previous")
    records = pinned(folder / "registry.csv", "registry")
    # All paths have already been normalized to archive-relative names.
    list(registry(folder, records, ()))
    if len(records) <= len(before) or any(
        any(r[field] != old[field] for field in HEADER)
        for old, r in zip(before, records[:len(before)], strict=True)
    ):
        raise ValueError("Different baseline")
    if any(r["code"] in excluded for r in records):
        raise ValueError("Excluded issuer")
    checked = join_audit(records, pinned(folder / "audit.csv", "audit"))
    if any(r["status"] != "ok" for r in checked):
        raise ValueError("Incomplete PDF verification")
    counts = Counter((r["code"], r["year"]) for r in checked)
    five = {c for c, y in counts if y == 2025 and all((c, t) in counts for t in range(2021, 2025))}
    extra = checked[len(before):]
    if any(r["year"] not in range(2016, 2020) or r["code"] not in five
           or counts[r["code"], r["year"]] != 1 for r in extra):
        raise ValueError("Not a gap in an existing five-year series")
    return snapshot(checked)["years"]


def _check_counts(fields, required, nullable=()):
    if type(fields) is not dict or set(fields) != set(required):
        raise ValueError("Unexpected public fields")
    for field, n in fields.items():
        if field in nullable and n is None:
            continue
        if type(n) is not int or not 0 <= n < 2**53:
            raise ValueError("Expected safe integer counts")


def _check_years(years):
    if type(years) is not list or not years:
        raise ValueError("Expected annual counts")
    for row in years:
        _check_counts(
            row, ("year", "files", "bytes", "codes", "pairs", "five", "ten"), ("pairs", "five", "ten")
        )


def yearly_export(years):
    """Only annual counts and byte totals may leave this inventory."""
    _check_years(years)
    return "const annualCounts = " + json.dumps(years, separators=(",", ":")) + ";"


def export(report):
    """Serialize only the computed counts and byte totals."""
    if set(report) - {"base", "updated", "added", "cohort"}:
        raise ValueError("Unexpected public fields")
    for name in ("base", "updated"):
        summary = dict(report[name])
        years = summary.pop("years")
        _check_counts(summary, ("files", "codes", "code_years", "multi", "bytes"))
        _check_years(years)
    _check_counts(report["added"], ("first", "interrupted", "short", "long"))
    if "cohort" in report:
        group = dict(report["cohort"])
        for key, width in (("missing", 5), ("distribution", 6)):
            data = group.pop(key)
            if type(data) is not list:
                raise ValueError("Invalid distribution")
            _check_counts(dict(enumerate(data)), range(width))
        _check_counts(group, ("early", "later", "unknown"))
        if sum(group.values()) != (report["updated"]["years"][-1]["five"] or 0):
            raise ValueError("Listing counts differ")
    return "const archiveGrowth = " + json.dumps(report, separators=(",", ":")) + ";"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    stage = sub.add_parser("prepare", help="Normalize already approved inventories for the Java audit")
    for key in ("root", "base", "supplement", "output"):
        stage.add_argument(key, type=Path)
    stage.add_argument("--base-sha256", required=True)
    stage.add_argument("--supplement-sha256", required=True)
    check = sub.add_parser("compare", help="Check the Java audit and print public aggregate counts")
    check.add_argument("folder", type=Path)
    check.add_argument("--instruments", type=Path, help="Local Parquet listing snapshot")
    check.add_argument("--instrument-sha256")
    history = sub.add_parser("backfill", help="Check the frozen FY2016–19 additions and emit counts")
    for key in ("folder", "previous"):
        history.add_argument(key, type=Path)
    args = cli.parse_args()
    if args.action == "backfill":
        from ..paths import ANNUAL_BACKFILL
        from ..research.cn_rd.holdout import frozen_sample, load_protocol

        years = backfill(args.folder, args.previous, json.loads(ANNUAL_BACKFILL.read_bytes()),
                         set(frozen_sample(load_protocol())))
        print(yearly_export(years))
        return
    if args.action == "compare":
        print(
            export(
                compare(
                    args.folder, read(args.folder / "audit.csv"), args.instruments, args.instrument_sha256
                )
            )
        )
        return
    prepare(args.root, args.base, args.supplement, args.output, args.base_sha256, args.supplement_sha256)


if __name__ == "__main__":
    main()
