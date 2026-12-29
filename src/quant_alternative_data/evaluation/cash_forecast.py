"""Forecast the rank of next year's operating cash yield. Only aggregate errors leave the study."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
import json
from math import isclose, isfinite
from pathlib import Path
import re
from statistics import mean

from src.quant_alternative_data.evaluation import decade
from . import cash_inputs as sources
from .cash_inputs import COLUMNS, PRICES, STEPS, YEARS

MARKETS = ("CN", "US", "US_distinct")
BASE = ("ocf", "profit")
MODELS = {"base":BASE, "total":(*BASE,"sum"), "split":(*BASE,*STEPS)}
HEADER = ("market","year","universe","dated","reported",*STEPS,"all_three","complete","formed","observed",
          "paired","train_end","train_years","train_n",*MODELS)


def window(raw, year, market):
    if not raw:
        return False
    day = date.fromisoformat(raw)
    if (raw != (day.strftime("%Y%m%d") if market=="CN" else day.isoformat())
            or not date(year,12,31) < day <= date(year+1,5,31)):
        raise ValueError("Filing outside annual window")
    return True


def amount(raw):
    if raw == "":
        return None
    if not re.fullmatch(r"-?(0|[1-9][0-9]{0,18})",raw) or not -2**63 <= int(raw) < 2**63:
        raise ValueError("Amounts must be integer thousandths")
    return int(raw)


def decode(row):
    market, year, stage = row["market"], int(row["year"]), row["stage"]
    symbol = row["symbol"]
    if market=="US":
        valid = (re.fullmatch("[0-9]{10}",symbol) and int(symbol) and re.fullmatch("[0-9]{2}",row["industry"])
                 and stage != "unbalanced" and row["shared"] in ("0","1"))
    elif market=="CN":
        valid = re.fullmatch("(?:60|68|00|30)[0-9]{4}[.](?:SH|SZ)",symbol) and row["shared"]=="0"
    else:
        raise ValueError("Unknown market")
    if not valid or year not in YEARS or not row["industry"].strip():
        raise ValueError("Unexpected issuer or year")
    if stage not in ("undated","incomplete","unbalanced","reported"):
        raise ValueError("Unexpected stage")
    r = dict(symbol=symbol,industry=row["industry"],stage=stage)
    for k in PRICES:
        r[k] = float(row[k]) if row[k] else None
        if r[k] is not None and (market!="CN" or not isfinite(r[k]) or r[k]<-1):
            raise ValueError("Invalid price change")

    cash, profit, assets = (amount(row[k]) for k in (*BASE,"assets"))
    has_base = stage in ("unbalanced","reported")
    if window(row["published"],year,market) != has_base:
        raise ValueError("Unexpected formation date")
    if has_base:
        if None in (assets,profit,cash) or assets<=0:
            raise ValueError("Incomplete profit, assets or cash")
        r.update(ocf=cash/assets, profit=profit/assets)
    elif (assets,profit,cash) != (None,None,None):
        raise ValueError("Unexpected base amounts")
    adjustments = [amount(row[k]) for k in STEPS]
    if not (stage=="reported" or (market=="US" and stage=="incomplete")) and any(
            v is not None for v in adjustments):
        raise ValueError("Unverified amounts")
    r.update(zip(STEPS,adjustments,strict=True))
    if stage=="reported" and None not in adjustments:
        r["sum"] = sum(adjustments)/assets
        for k in STEPS:
            r[k] /= assets

    flow, size = (amount(row[k]) for k in ("next_ocf","next_assets"))
    if window(row["next_date"],year+1,market):
        if flow is None or size is None or size<=0:
            raise ValueError("Incomplete operating result")
        r["target"] = flow/size
    elif flow is not None or size is not None:
        raise ValueError("Undated result")
    return r


def read(stream, *, us_only=False):
    markets = ("US", "US_distinct") if us_only else MARKETS
    panels = {m:{y:[] for y in YEARS} for m in markets}
    seen, flags = set(), {}
    rows = csv.DictReader(stream,strict=True)
    if tuple(rows.fieldnames or ()) != COLUMNS:
        raise ValueError("Bad columns")
    for row in rows:
        if None in row or None in row.values():
            raise ValueError("Bad record")
        item = decode(row)
        market, year, symbol = row["market"], int(row["year"]), row["symbol"]
        if market not in panels:
            raise ValueError("Expected US inputs only")
        key = (market,year,symbol)
        if key in seen or flags.setdefault(symbol,row["shared"]) != row["shared"]:
            raise ValueError("Duplicate or inconsistent issuer")
        seen.add(key)
        panels[market][year].append(item)
        if market=="US" and row["shared"]=="0":
            panels["US_distinct"][year].append(item)
    if any(not cohort for years in panels.values() for cohort in years.values()):
        raise ValueError("Missing annual input")
    return panels


def screened(rows):
    counts = Counter(r["industry"] for r in rows)
    return [r for r in rows if counts[r["industry"]]>=5]


def cohort(records):
    valid = [r for r in records if "sum" in r]
    formed = screened(valid)
    observed = [r for r in formed if "target" in r]
    paired = screened(observed)
    counts = dict(universe=len(records), dated=sum(r["stage"]!="undated" for r in records),
                  reported=sum(r["stage"]=="reported" for r in records),
                  **{k:sum(r[k] is not None for r in records) for k in STEPS},
                  all_three=sum(all(r[k] is not None for k in STEPS) for r in records),
                  complete=len(valid), formed=len(formed), observed=len(observed), paired=len(paired))
    # Require a full test sample only for training and scoring. Keep the shortfalls in the output.
    if len(paired)<30:
        return counts, formed, {}, []
    columns = {k:decade.transform(formed,k) for k in (*BASE,"sum",*STEPS)}
    features = {r["symbol"]:{k:v[i] for k,v in columns.items()} for i,r in enumerate(formed)}
    target = decade.transform(paired,"target")
    batch = [(features[r["symbol"]],v) for r,v in zip(paired,target,strict=True)]
    return counts, formed, features, batch


def price_check(formed, scores):
    """Private cost and missing-exit diagnostic. Apply both price horizons to the same legs."""
    ranking = sorted(zip(scores,formed,strict=True), key=lambda p:(p[0],p[1]["symbol"]))
    n = len(ranking)//5
    if n<6 or ranking[-n][0]-ranking[n-1][0]<=1e-8:
        return None
    result = dict(width=n)
    for key in PRICES:
        low, high = ([r[key] for _,r in rows if r[key] is not None] for rows in (ranking[:n],ranking[-n:]))
        ml, mh = n-len(low), n-len(high)
        cost = 4*.0025
        result[key] = dict(missing_low=ml,missing_high=mh,
                           after_cost=mean(high)-mean(low)-cost if low and high else None,
                           adverse=(sum(high)-mh-sum(low)-ml)/n-cost)
    return result


def predict(weights, row):
    return decade.dot(weights.values(),(row[k] for k in weights))


def evaluate(panels):
    results, stress = {market:[] for market in panels}, []
    for market in panels:
        completed = {}
        for year in YEARS:
            counts, formed, features, test = cohort(panels[market][year])
            eligible = [y for y in completed if y<=year-2]
            train = [pair for y in eligible for pair in completed[y]]
            record = dict(year=year, **counts, train_end=max(eligible,default=None),
                          train_years=len(eligible), train_n=len(train), **dict.fromkeys(MODELS))
            if len(eligible)>=2 and test:
                fits = {k:decade.fit(train,fields) for k,fields in MODELS.items()}
                for k,w in fits.items():
                    record[k] = mean(abs(y-predict(w,x)) for x,y in test)
                if market=="CN":
                    def delta(x):
                        return predict(fits["split"],x)-predict(fits["base"],x)
                    stress.append(dict(year=year,check=price_check(formed,[delta(features[r["symbol"]]) for r in formed])))
            results[market].append(record)
            if test:
                completed[year] = test
    return results, stress


def verify(results, stream):
    expected = {(m,r["year"]):r for m,records in results.items() for r in records}
    audit = csv.DictReader(stream,strict=True)
    if tuple(audit.fieldnames or ()) != HEADER:
        raise ValueError("Unexpected independent audit columns")
    for row in audit:
        if None in row or None in row.values():
            raise ValueError("Bad audit record")
        key = row["market"],int(row["year"])
        if key not in expected:
            raise ValueError("Unexpected or repeated comparison")
        original = expected.pop(key)
        for k in HEADER[2:]:
            value = original[k]
            if value is None:
                same = row[k]==""
            elif k in MODELS:
                same = isclose(value,float(row[k]),abs_tol=1e-10,rel_tol=0)
            else:
                same = row[k]==str(value)
            if not same:
                raise ValueError(f"Independent result differs at {key} {k}")
    if expected:
        raise ValueError("Missing independent results")


def script(results, *, replay=False):
    # Explicit projection. Never pass private company or price fields to the public application.
    markets = ("US", "US_distinct") if replay else MARKETS
    name = "cashReplay" if replay else "cashForecast"
    output = {m:[{k:r[k] for k in HEADER[1:]} for r in results[m]] for m in markets}
    return f"export const {name} = "+json.dumps(output,allow_nan=False,separators=(",",":"))+";\n"


def compare(path, audit, reference, frozen, private=None):
    with sources.checked(path, frozen["accounts.csv"]).open(newline="",encoding="utf-8") as f:
        results, stress = evaluate(read(f))
    if audit.samefile(reference):
        raise ValueError("Supply different Java and numerical checks")
    for evidence in (audit, reference):
        with evidence.open(newline="",encoding="utf-8") as f:
            verify(results,f)
    if private is not None:
        dest = sources.private_dir(private)
        with (dest/"price-check.json").open("x") as f:
            json.dump(stress,f,allow_nan=False,indent=2)
    return script(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command",required=True)
    sec = sub.add_parser("sec-check",help="Match SEC changes to the original annual filings with EdgarTools")
    for field in ("index","facts","tags"):
        sec.add_argument(field,type=Path)
    data = sub.add_parser("prepare",help="Build a new private account table from local statements")
    for field in ("contract","archive","sec","tags","receipt","output"):
        data.add_argument(field,type=Path)
    run = sub.add_parser("compare",help="Verify aggregate errors before writing a Pages data module")
    for field in ("accounts","audit","reference"):
        run.add_argument(field,type=Path)
    run.add_argument("--private",type=Path,help="New outside-Git directory for the price stress check")
    args = parser.parse_args()
    from ..paths import CASH_ACCOUNTS, CASH_FINGERPRINTS
    if args.command=="sec-check":
        from . import edgar_check
        print(json.dumps(edgar_check.check(args.index,args.facts,args.tags,edgar_check.CASH_TAGS),indent=2))
    elif args.command=="prepare":
        result = sources.prepare(args.contract,args.archive,args.sec,args.tags,args.receipt,args.output,
                                 fingerprints=CASH_FINGERPRINTS,accounts=CASH_ACCOUNTS)
        print(json.dumps(result,indent=2))
    else:
        print(compare(args.accounts,args.audit,args.reference,json.loads(CASH_FINGERPRINTS.read_bytes()),
                      args.private),end="")


if __name__ == "__main__":
    main()
