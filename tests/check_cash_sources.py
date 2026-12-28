"""Recreate the private mainland input grid with an independent DuckDB join. Print counts only."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import duckdb

from src.quant_alternative_data.research.cn_rd.holdout import frozen_sample, load_protocol


def verify(contract, archive, accounts, fingerprints):
    def checked(path, expected):
        with path.open("rb") as f:
            h = sha256()
            for chunk in iter(lambda:f.read(1<<20), b""):
                h.update(chunk)
        if h.hexdigest()!=expected:
            raise ValueError("Unexpected input version")
        return str(path)

    pinned = json.loads(fingerprints.read_bytes())
    checked(accounts, pinned["accounts.csv"])
    checked(archive/"inputs.json", pinned["inputs.json"])
    statements = json.loads((archive/"inputs.json").read_bytes())
    directory = Path(json.loads(contract.read_bytes())["assets"]["normalized_fundamentals"]["resolved_path"])
    excluded = sorted(frozen_sample(load_protocol()))
    with duckdb.connect(config={"threads":2,"memory_limit":"1GB"}) as db:
        db.execute("""create table members(yr integer, symbol varchar, industry varchar,
                   three_month double, twelve_month double, primary key(yr,symbol))""")
        for year in range(2016,2025):
            filename = f"cash-{year}.jsonl"
            source = checked(archive/filename,pinned[filename])
            db.execute("""insert into members select ?,symbol,industry,three_month,twelve_month
                           from read_json_auto(?)""",[year,source])
        if db.execute("select count(*) from members where left(symbol,6) in (select unnest(?))",
                      [excluded]).fetchone()[0]:
            raise ValueError("Unusable membership")
        db.execute("""create table relevant as select symbol,yr from members union
                      select symbol,yr+1 from members""")
        columns = {
            "income":"n_income as net",
            "balancesheet":"total_assets as assets",
            "cashflow":"""n_cashflow_act as cash, im_net_cashflow_oper_act as indirect,
                 decr_inventories as inventory, decr_oper_payable as receivables, incr_oper_payable as payables"""
        }
        for name, fields in columns.items():
            suffix = f"components/{name}/data/part.parquet"
            source = checked(directory/suffix,statements["normalized_fundamentals/"+suffix])
            db.execute(f"""
                create table {name} as
                select r.symbol,r.yr,f_ann_date as filed, {fields}
                from read_parquet(?,hive_partitioning=false) source
                join relevant r on r.symbol=source.ts_code and source.end_date=concat(r.yr,'1231')
                where source.report_type='1' and source.comp_type='1'
                  and try_strptime(ann_date,'%Y%m%d') between make_date(yr+1,1,1) and make_date(yr+1,5,31)
                  and try_strptime(f_ann_date,'%Y%m%d') between make_date(yr+1,1,1) and make_date(yr+1,5,31)
                qualify count(*) over(partition by r.symbol, r.yr)=1""",[source])
        db.execute("""create table observed as
          select c.symbol, c.yr, b.filed, c.cash, b.assets
          from cashflow c join balancesheet b using(symbol,yr,filed)
          where b.assets>0 and c.cash is not null""")
        db.execute("""create table expected as with form as (
          select m.*, b.filed, i.net, b.assets, c.cash, c.inventory, c.receivables, c.payables,
           case when b.filed is null or c.filed is null or i.filed is null
                   or b.filed!=c.filed or c.filed!=i.filed then 'undated'
                when b.assets is null or b.assets<=0 or i.net is null or c.cash is null then 'incomplete'
                when c.cash is distinct from c.indirect then 'unbalanced'
                else 'reported' end as stage
          from members m left join balancesheet b using(symbol, yr)
          left join income i using(symbol,yr) left join cashflow c using(symbol,yr)
        )
        select m.yr,m.symbol,m.industry,stage,
          case when stage in ('unbalanced','reported') then m.filed end as published,
          case when stage in ('unbalanced','reported') then m.cash end as ocf,
          case when stage in ('unbalanced','reported') then m.net end as profit,
          case when stage in ('unbalanced','reported') then m.assets end as assets,
          case when stage='reported' then m.inventory end as inventory,
          case when stage='reported' then m.receivables end as receivables,
          case when stage='reported' then m.payables end as payables,
          o.filed as next_date, o.cash as next_ocf,o.assets as next_assets,m.three_month,m.twelve_month
          from form m left join observed o on m.symbol=o.symbol and o.yr=m.yr+1""")
        db.execute("""create table actual as select * from read_csv(?,header=true,all_varchar=true)
                      where market='CN'""",[str(accounts)])
        keys = ("industry","stage","published","next_date")
        amount = ("ocf","profit","assets","inventory","receivables","payables","next_ocf","next_assets")
        checks = [f"e.{k} is distinct from a.{k}" for k in keys]
        checks.extend(f"(e.{k}::decimal(29,3)*1000)::bigint is distinct from a.{k}::bigint" for k in amount)
        checks.extend(f"e.{k} is distinct from a.{k}::double" for k in ("three_month","twelve_month"))
        errors = ",".join("count(*) filter(where "+test+")" for test in checks)
        count,*differences = db.execute(f"""select count(*),count(*) filter(where a.symbol is null or e.symbol is null),
          {errors} from expected e full join actual a on e.symbol=a.symbol and e.yr=a.year::int""").fetchone()
        if any(differences) or count!=db.execute("select count(*) from members").fetchone()[0]:
            raise ValueError(f"Independent membership or account mismatch {differences}")
        return {"rows":count,"fields":len(checks),"different":sum(differences)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("contract","archive","accounts","fingerprints"):
        parser.add_argument(key,type=Path)
    print(json.dumps(verify(**vars(parser.parse_args()))))
