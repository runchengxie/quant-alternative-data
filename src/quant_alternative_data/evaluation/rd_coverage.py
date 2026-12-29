"""Describe coverage of the dated archive. No inference from header absence to R&D activity."""

from collections import Counter, defaultdict
from pathlib import Path

from .archive_growth import digest
from .rd_inventory import ERRORS
from .revenue_continuations import locked

BOARDS = ("00", "30", "60", "68")
UNKNOWN = "unmatched"


def industry_locations(root, manifest, proof):
    entries = locked(manifest, proof["snapshots"])["sector"]
    if root.resolve(strict=True) != root or not entries:
        raise ValueError("Use the pinned archive of industry changes")
    files = []
    for name, row in entries.items():
        path = root / name
        if (
            Path(name).is_absolute()
            or ".." in Path(name).parts
            or path.resolve(strict=True) != path
            or path.suffix != ".parquet"
            or digest(path) != row["sha256"]
        ):
            raise ValueError("Changed sector snapshot")
        if row["rows"] > 0:
            files.append(str(path))
    if not files:
        raise ValueError("Missing industry history")
    return sorted(files)


def sector_map(db, docs, files):
    db.execute("create temp table eligible_rd (symbol varchar, cutoff varchar, primary key(symbol,cutoff))")
    db.executemany(
        "insert into eligible_rd values (?,?)",
        [(d["code"] + "." + d["exchange"], d["year"] + "1231") for d in docs],
    )
    return {
        (symbol[:6], cutoff[:4]): sector
        for symbol, cutoff, sector in db.execute(
            """
        select a.symbol, a.cutoff, min(s.industry_code)
        from eligible_rd a join read_parquet(?,hive_partitioning=false) s on a.symbol=s.symbol
        where s.industry_system='sw2021_l3' and s.effective_date between '19000101' and a.cutoff
          and (s.end_date='' or s.end_date>a.cutoff) and s.industry_code!=''
        group by a.symbol,a.cutoff having count(*)=1
        """,
            [files],
        ).fetchall()
    }


def assign(docs, root, manifest, proof):
    import duckdb

    files = industry_locations(root, manifest, proof)
    with duckdb.connect(config={"threads": 2, "memory_limit": "1GB"}) as db:
        sectors = sector_map(db, docs, files)
    if files != industry_locations(root, manifest, proof):
        raise ValueError("Industry snapshot changed during read")
    for d in docs:
        d["sector"] = sectors.get((d["code"], d["year"]), UNKNOWN)


def grouped(rows, key):
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    return groups


def hit(r):
    return bool(r["heading_page"] or r["nearby_page"])


def extended(r):
    return hit(r) or bool(r["outlook_page"])


def count(rows):
    read = [r for r in rows if r["status"] == "ok"]
    errors = Counter(r["status"] for r in rows if r["status"] != "ok")
    if errors.keys() - set(ERRORS) - {"blank"}:
        raise ValueError("Unknown reading state")
    return {
        "files": len(rows),
        "codes": len({r["code"] for r in rows}),
        "read": len(read),
        "failures": dict(sorted(errors.items())),
        "thin": sum(r["characters"] < 1000 for r in read),
        "registered": sum(bool(r["registration"]) for r in read),
        "investment": sum(r["investment"] for r in read),
        "expense": sum(r["expense"] for r in read),
        "progress": sum(r["progress"] for r in read),
        "heading": sum(bool(r["heading_page"]) for r in read),
        "nearby": sum(bool(r["nearby_page"]) for r in read),
        "hit": sum(map(hit, read)),
        "outlook": sum(bool(r["outlook_page"]) for r in read),
        "extended": sum(map(extended, read)),
        "expense_no_hit": sum(r["expense"] and not hit(r) for r in read),
        "expense_no_either": sum(r["expense"] and not extended(r) for r in read),
    }


def table(rows, key):
    return {k: count(group) for k, group in sorted(grouped(rows, key).items())}


def same_entities(rows, years, require_registration):
    for group in grouped(rows, lambda r: r["code"]).values():
        by_year = {r["year"]: r for r in group if r["status"] == "ok"}
        if not set(years) <= by_year.keys():
            continue
        sample = [by_year[y] for y in years]
        numbers = {r["registration"] for r in sample}
        if not require_registration or (len(numbers) == 1 and None not in numbers):
            yield sample


def fixed(rows, years, registered):
    sample = list(same_entities(rows, years, registered))
    return {
        "codes": len(sample),
        "years": {y: count([s[i] for s in sample]) for i, y in enumerate(years)},
        "always": sum(all(map(hit, s)) for s in sample),
        "always_extended": sum(all(map(extended, s)) for s in sample),
        "gain": sum(not hit(s[0]) and hit(s[-1]) for s in sample),
        "loss": sum(hit(s[0]) and not hit(s[-1]) for s in sample),
    }


def matched(rows):
    from fractions import Fraction

    cells = []
    pool = [r for r in rows if r["status"] == "ok" and r["sector"] != UNKNOWN]
    for _, cell in sorted(grouped(pool, lambda r: (r["year"], r["sector"])).items()):
        parts = grouped(cell, lambda r: r["exchange"])
        if len(parts["SH"]) >= 5 and len(parts["SZ"]) >= 5:
            cells.append(parts)
    stats = {"cells": len(cells)}
    for exchange in ("SH", "SZ"):
        records = [c[exchange] for c in cells]
        stats[exchange] = {"read": sum(map(len, records))}
        for key, fn in (("hit", hit), ("extended", extended)):
            shares = [Fraction(sum(map(fn, group)), len(group)) for group in records]
            stats[exchange][key] = round(float(sum(shares) / len(shares)), 8) if shares else None
    return stats


def summarize(rows):
    by_group = grouped(rows, lambda r: r["group"])
    expansion = by_group["expansion"]
    later = [d for d in expansion if d["year"] >= "2021"]
    series = {}
    for venue in ("SZ", "SH"):
        sub = [r for r in expansion if r["exchange"] == venue]
        series[venue] = {
            "annual": table(sub, lambda d: d["year"]),
            "recent": count([r for r in sub if r["year"] >= "2021"]),
            "panels": {
                span + suffix: fixed(sub, years, registered)
                for span, years in (("change", ["2020", "2021"]), ("five", list(map(str, range(2021, 2026)))))
                for registered, suffix in ((False, ""), (True, "_registration"))
            },
        }
    return {
        "all": count(rows),
        "assignment": table(rows, lambda r: r["group"]),
        "exchanges": series,
        "recent": count(later),
        "recent_boards": table(later, lambda r: r["code"][:2]),
        "without_example": count([r for r in expansion if r["code"] != "688271"]),
        "recent_sectors": matched(later),
        "industries": len({d["sector"] for d in rows} - {UNKNOWN}),
        "unknown": count([d for d in rows if d["sector"] == UNKNOWN]),
        "outcomes": table(rows, lambda r: r["status"]),
    }


def confidential_cells(rows):
    return table(rows, lambda r: "/".join([r["group"], r["exchange"], r["sector"], r["year"]]))
