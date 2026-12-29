"""Read only pinned historical industry and statement observations for selected issuers."""
from collections import defaultdict
from pathlib import Path
import re

from .archive_growth import digest
from .benchmarks.score import matches
from .income_check import cents
from .revenue_continuations import locked
from .statement_recovery import published

CUTOFF = "20250531"
EMPTY = "b1bab8f2ed60327f0884dcb05bed301fcbd6bade93752a38f9c20fe239559642"


def files(root, manifest, expected):
    entries = locked(manifest, expected)
    if root.resolve() != root or set(entries) != {"income", "balancesheet", "sector"}:
        raise ValueError("Use the original sealed observations")
    result = defaultdict(list)
    used = set()
    for kind, paths in entries.items():
        for name, item in paths.items():
            p = root / name
            if (Path(name).is_absolute() or ".." in Path(name).parts or p.resolve() != p
                    or not p.is_file() or p.suffix != ".parquet" or p in used or digest(p) != item["sha256"]
                    or type(item["rows"]) is not int or item["rows"] < 0):
                raise ValueError("Invalid snapshot entry")
            used.add(p)
            if item["rows"]:
                result[kind].append(str(p))
            elif item["sha256"] != EMPTY:
                raise ValueError("Unknown empty file")
    if set(result) != set(entries):
        raise ValueError("Missing observation group")
    return {k: sorted(v) for k,v in result.items()}


def query(db, locations, allowed):
    if not allowed or any(not re.fullmatch(r"[0-9]{6}\.(?:SH|SZ|BJ)", code) for code in allowed):
        raise ValueError("Use full security identifiers")
    db.execute("create temp table allowed (id varchar primary key)")
    db.executemany("insert into allowed values (?)", [(code,) for code in sorted(allowed)])
    sectors = dict(db.execute("""
        select symbol, min(industry_code)
        from read_parquet(?, hive_partitioning=false) join allowed on symbol=id
        where industry_system='sw2021_l3' and effective_date between '19000101' and ?
          and (end_date='' or end_date>?) and industry_code!=''
        group by symbol having count(*)=1
        """, [locations["sector"], CUTOFF, CUTOFF]).fetchall())

    def index(kind, columns):
        observation = defaultdict(list)
        for code, end, day, *values in db.execute(f"""
                select ts_code, end_date, f_ann_date, {columns}
                from read_parquet(?, hive_partitioning=false, union_by_name=true) join allowed on ts_code=id
                where cast(report_type as varchar)='1' and cast(comp_type as varchar)='1'
                  and end_date in ('20241231','20251231')""", [locations[kind]]).fetchall():
            observation[code, str(end), str(day)].append(tuple(values))
        return observation

    return sectors, (index("income", "revenue, oper_cost"), index("balancesheet", "total_assets"))


def references(root, manifest, proof, allowed):
    import duckdb
    locations = files(root, manifest, proof["snapshots"])
    with duckdb.connect(":memory:", config={"threads": 2, "memory_limit": "500MB"}) as db:
        result = query(db, locations, allowed)
    if files(root, manifest, proof["snapshots"]) != locations:
        raise ValueError("Changed inputs")
    return result


def matched(code, doc, expected, indexes):
    """A unique cent value per field and actual announcement day is required."""
    key = code, doc["year"] + "1231", published(doc)
    for index, comparison in zip(indexes, (expected[:2], expected[2:]), strict=True):
        entries = index.get(key, [])
        if not entries or any(x is None or x == "" for row in entries for x in row):
            return False
        if len({tuple(cents(x) for x in row) for row in entries}) != 1:
            return False
        if not all(matches(value, *cell) for row in entries for value, cell in zip(row, comparison, strict=True)):
            return False
    return True
