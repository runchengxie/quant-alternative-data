"""Independently account for the same companies in the full sample and largest tenth."""
import json
from math import isclose
from pathlib import Path

from tests.check_gross_profit import audit
from src.quant_alternative_data.evaluation import business_pages, gross_impact


def verify(db, value):
    n, top, share, first, rest = db.execute("""
        with changes as (
            select abs(t-y)-abs(m-y) as g from levels
        ), sizes as (
            select g, rank() over (order by abs(g) desc) <= ceil(count(*) over ()/10.0) as large
            from changes
        )
        select count(*), countif(large),
               100*sum(if(large,abs(g),0))/nullif(sum(abs(g)),0),
               avg(if(large,g,0)), avg(if(large,0,g))
        from sizes
    """).fetchone()
    same = None
    count, groups = db.execute(
        "select count(*), count(distinct sector) from grouped where members>=3").fetchone()
    if count>=50 and groups>=10:
        same = db.execute("select countif(t=m) from ranked").fetchone()[0]
    if (n,top,same)!=(value["n"],value["large"],value["same_rank"]):
        raise ValueError("Different contribution membership or rank count")
    for k,v in (("share",share),("first",first),("rest",rest)):
        if v is None and value[k] is None:
            continue
        if v is None or value[k] is None or not isclose(v,value[k],rel_tol=0,abs_tol=5.001e-7):
            raise ValueError("Different contribution to full-sample error")


def check(folder, part, proof):
    import duckdb
    result = gross_impact.inspect(folder/"pairs.json",part,proof)
    with duckdb.connect(":memory:",config={"threads":1}) as db:
        audit(db,*(json.loads((folder/(name+".json")).read_bytes()) for name in ("pairs","summary","readings")))
        verify(db,result)
    return result


if __name__=="__main__":
    import sys

    print(check(Path(sys.argv[1]),sys.argv[2],business_pages.hashes()["influence"]))
