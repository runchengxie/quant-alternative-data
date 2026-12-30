"""Private inputs for the same forecast comparison in three separate markets."""
from collections import defaultdict
import csv
from dataclasses import dataclass
from hashlib import sha256
import io
import json
from math import isfinite
import re

from ..paths import CASH_FINGERPRINTS, PROFIT_RANKS, SEC_CASH_FINGERPRINTS

MARKETS = ("CN","US","KR")
YEARS = range(2016,2025)
HEADER = ("market","year","code","industry","profit","cash","gap","future")
DART = ["code","year","name","sector","assets","profit","cash","prior_assets","prior_profit","prior_cash"]


@dataclass(frozen=True, slots=True)
class Report:
    industry: str
    name: str
    assets: int
    profit: int
    cash: int | None


def frozen(path, expected):
    if path.absolute()!=path.resolve() or not path.is_file() or not 0<path.stat().st_size<=20_000_000:
        raise ValueError("Missing or unexpected research input")
    raw = path.read_bytes()
    if sha256(raw).hexdigest()!=expected:
        raise ValueError("Changed research input")
    return raw.decode("utf-8")


def csv_rows(text, header):
    stream = csv.DictReader(io.StringIO(text,newline=""), strict=True)
    if stream.fieldnames!=list(header):
        raise ValueError("Unexpected annual panel")
    for row in stream:
        if None in row or None in row.values():
            raise ValueError("Malformed annual row")
        yield row


def member(market, year, code, industry, profit, cash, gap, future):
    values = [profit,cash,gap] + ([] if future is None else [future])
    if (market not in MARKETS or year not in YEARS or not industry or not code
            or not all(type(x) in (int,float) and isfinite(x) for x in values)):
        raise ValueError("Invalid observation")
    def norm(v):
        return 0.0 if v==0 else v
    return dict(market=market,year=year,code=code,industry=industry,profit=norm(profit),
                cash=norm(cash),gap=norm(gap),future=norm(future))


def mainland(directory, proof, excluded):
    for year in YEARS:
        path = directory/f"cash-{year}.jsonl"
        seen = set()
        for line in frozen(path,proof[path.name]).splitlines():
            row = json.loads(line)
            code = row["symbol"]
            if (not re.fullmatch(r"(?:60|68|00|30)[0-9]{4}[.](?:SH|SZ)",code)
                    or code in seen or code[:6] in excluded):
                raise ValueError("Duplicate, excluded or unexpected mainland member")
            seen.add(code)
            profit, gap = row["roa"], row["quality"]
            # The original trial stored both ratios, not the underlying statements.
            yield member("CN", year, code, str(row["industry"]), profit, profit+gap, gap, row["roa_next"])


def sec(selection, panel, proof):
    from . import cash_inputs, sec_cash

    missing = set(json.loads(frozen(selection,proof["selection.json"]))["shared"])
    annual = defaultdict(dict)
    keys = set()
    for row in csv_rows(frozen(panel,proof["panel.csv"]),sec_cash.PANEL):
        code, year, sector = row["cik"], int(row["year"]), row["sic"][:2]
        if (row["audit"]!="verified" or not re.fullmatch(r"[0-9]{10}",code)
                or not re.fullmatch(r"[0-9]{4}",row["sic"]) or 60<=int(sector)<=69
                or (code,year) in keys or year not in range(2016,2026)):
            raise ValueError("Invalid US panel")
        keys.add((code,year))
        if code in missing or row["status"]!="original":
            continue
        assets, profit, cash = (cash_inputs.milliunits(row[k]) for k in ("assets","profit","ocf"))
        if profit is not None and assets and assets>0:
            annual[year][code] = Report(sector,code,assets,profit,cash)
    if len(keys)!=54310 or len(missing)!=144 or not missing.issubset({k for k,_ in keys}):
        raise ValueError("US study population changed")
    return annual


def korea(panel, proof):
    annual = defaultdict(dict)
    for r in csv_rows(frozen(panel,proof["korea"]), DART):
        code, year, sector = r["code"], int(r["year"]), r["sector"]
        if (not re.fullmatch("[A-Z0-9]{6}",code) or not re.fullmatch("[0-9a-f]{64}",r["name"])
                or not re.fullmatch("[0-9]{3}",sector) or sector[:2] in ("64","65","66")
                or year not in range(2016,2026) or code in annual[year] or int(r["assets"])<=0):
            raise ValueError("Invalid Korean panel")
        annual[year][code] = Report(sector,r["name"],int(r["assets"]),int(r["profit"]),
                                    int(r["cash"]) if r["cash"] else None)
    return annual


def paired(market, annual):
    for year in YEARS:
        future = annual.get(year+1,{})
        for code,r in sorted(annual.get(year,{}).items()):
            if r.cash is None:
                continue
            nxt = future.get(code)
            target = nxt.profit/nxt.assets if nxt and r.name==nxt.name else None
            yield member(market,year,code,r.industry,r.profit/r.assets,r.cash/r.assets,
                         (r.cash-r.profit)/r.assets,target)


def prepared(cn, selection, us, kr):
    from ..research.cn_rd.holdout import frozen_sample, load_protocol

    excluded = set(frozen_sample(load_protocol()))
    if len(excluded)!=10:
        raise ValueError("Exclusion protocol changed")
    return [
        *mainland(cn,json.loads(CASH_FINGERPRINTS.read_bytes()),excluded),
        *paired("US",sec(selection,us,json.loads(SEC_CASH_FINGERPRINTS.read_bytes()))),
        *paired("KR",korea(kr,json.loads(PROFIT_RANKS.read_bytes())))
    ]


def write(rows, output):
    writer = csv.DictWriter(output,HEADER,lineterminator="\n")
    writer.writeheader()
    writer.writerows(sorted(rows,key=lambda r:(r["market"],r["year"],r["code"])))
