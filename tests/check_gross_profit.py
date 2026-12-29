"""Independent SQL arithmetic on a private gross-profit output. No source files or issuer IDs printed."""
import json
import math
from pathlib import Path

SCOPE = {
    "total": ("true", "y"),
    "fixed": ("true", "steady"),
    "main": ("true", "main_y"),
    "positive": ("other_a > 0", "y"),
    "negative": ("other_a < 0", "y"),
    "strict": ("evidence", "y"),
    "unchanged": ("comparable", "y"),
}


def verify(result, row):
    n, total, main, gain, median, better, tied, worse = row
    if not n and result is None:
        return
    if not n or not result or n != result["n"] or [better, tied, worse] != result["counts"]:
        raise ValueError("Independent sample or sign counts differ")
    for k, v in zip(("total", "main", "gain", "median"), (total, main, gain, median), strict=True):
        if not math.isclose(v, result[k], rel_tol=0, abs_tol=5.001e-7):
            raise ValueError("Independent " + k + " differs")


def compare(db, source, outcome="y", condition="true"):
    return db.execute(f"""
        with errors as (
            select abs(t - {outcome}) as a, abs(m - {outcome}) as b from {source} where {condition}
        )
        select count(*), avg(a), avg(b), avg(a-b), median(a-b),
               countif(a>b), countif(a=b), countif(a<b) from errors
    """).fetchone()


def audit(db, records, summary, readings):
    db.execute("""
        create temp table facts(main_a bigint, other_a bigint, assets_a bigint,
            main_b bigint, other_b bigint, assets_b bigint, sector varchar,
            comparable boolean, evidence boolean)
    """)
    to_insert = []
    if len(records) != summary["n"] or len(readings) != 2 * len(records):
        raise ValueError("Wrong scope")
    for r in records:
        if r["status"] != "included":
            if "observation" in r:
                raise ValueError("Unexpected forecast for an excluded pair")
            continue
        observation = r["observation"]
        a, b = [readings[doc] for doc in r["documents"]]
        same = a["now"] == b["prior"]
        evidence = r["receipts"] and r["registration"] and all(r["external"])
        if same != observation["unchanged"] or evidence != observation["strict"]:
            raise ValueError("Sensitivity membership differs")
        values = []
        for read, year in ((a, "earlier"), (b, "later")):
            sales, cost, other, expense = read["now"]
            account = observation[year]
            if (not read["currency"] or read["status"] != "confirmed" or account["assets"] <= 0
                    or [sales - cost, other - expense] != [account["main"], account["other"]]):
                raise ValueError("Gross profit does not follow the printed cells")
            values.extend([sales - cost, other - expense, account["assets"]])
        to_insert.append(values + [observation["industry"], same, evidence])
    if to_insert:
        db.executemany("insert into facts values (?,?,?,?,?,?,?,?,?)", to_insert)
    db.execute("""
        create temp view levels as
        select *, (main_a+other_a)*100.0/assets_a as t, main_a*100.0/assets_a as m,
               (main_b+other_b)*100.0/assets_b as y, main_b*100.0/assets_b as main_y,
               (main_b+other_b)*100.0/assets_a as steady from facts
    """)
    estimates = summary["estimates"]
    for key, (condition, outcome) in SCOPE.items():
        verify(estimates[key], compare(db, "levels", outcome, condition))
    db.execute("""
        create temp view grouped as
        select *, count(*) over (partition by sector) as members
        from levels where sector is not null
    """)
    sector = estimates["industry"]
    coverage = db.execute("select count(distinct sector), count(*) from grouped where members>=3").fetchone()
    if coverage != (sector["groups"], sector["eligible"]):
        raise ValueError("Sector count differs")
    if coverage[0] >= 10 and coverage[1] >= 50:
        fields = [f"""100.0 * (rank() over (partition by sector order by {x})-1
                    + (count(*) over (partition by sector, {x})-1)/2)/(members-1) as {x}""" for x in ("t","m","y")]
        db.execute("create temp view ranked as select sector," + ",".join(fields) + " from grouped where members>=3")
        verify(sector["rank"], compare(db, "ranked"))
        equal = db.execute("""
            select avg(gain) from (select avg(abs(t-y)-abs(m-y)) as gain from ranked group by sector)
        """).fetchone()[0]
        if not math.isclose(equal, sector["equal_weight"], rel_tol=0, abs_tol=5.001e-7):
            raise ValueError("Sector weighting differs")
    elif sector["rank"] is not None or sector["equal_weight"] is not None:
        raise ValueError("Not enough groups for ranks")
    count, low, high = db.execute("""
        with excluded as (select distinct sector as omit from grouped),
        reduced as (select omit, avg(abs(t-y)-abs(m-y)) as gain from excluded
            join levels on sector is distinct from omit group by omit)
        select count(*), min(gain), max(gain) from reduced
    """).fetchone()
    limits = estimates["omit"]
    if count >= 2:
        if (count != limits["groups"] or abs(low-limits["low"]) > 5.001e-7
                or abs(high-limits["high"]) > 5.001e-7):
            raise ValueError("Leave-one-out result differs")
    elif limits is not None:
        raise ValueError("No second industry")
    return len(to_insert)


def check(folder):
    import duckdb
    with duckdb.connect(":memory:", config={"threads": 1}) as db:
        return audit(db, *(json.loads((folder / (name+".json")).read_bytes())
                           for name in ("pairs","summary","readings")))


if __name__ == "__main__":
    import sys

    print("Verified paired scores", check(Path(sys.argv[1])))
