"""Offline ten-year R&D study. Only reconstructed observations, never orders."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
from math import fsum, isfinite, sqrt
from pathlib import Path
from statistics import mean, median

from src.quant_alternative_data.research.cn_rd.holdout import frozen_sample, load_protocol
from src.quant_alternative_data.storage import git_marker

YEARS = range(2016, 2026)
CONTROLS = ("size", "sales_yield", "margin", "growth", "momentum", "intensity")


def ranks(values):
    """Average ranks for ties."""
    counts = Counter(values)
    mapping = {}
    n = 0
    for v in sorted(counts):
        mapping[v] = n + (counts[v] + 1) / 2
        n += counts[v]
    return [mapping[v] for v in values]


def dot(a, b):
    return fsum(x*y for x, y in zip(a, b, strict=True))


def correlation(a, b):
    if len(a) < 2:
        return None
    x, y = mean(a), mean(b)
    a, b = [v-x for v in a], [v-y for v in b]
    scale = sqrt(dot(a, a)*dot(b, b))
    return dot(a, b)/scale if scale > 1e-8 else None


def residuals(rows, field, controls=CONTROLS):
    """Industry fixed effects followed by orthogonal projection in rank space."""
    def centered(key):
        values = ranks([r[key] for r in rows])
        groups = defaultdict(list)
        for r, v in zip(rows, values):
            groups[r["industry"]].append(v)
        centers = {k: mean(v) for k, v in groups.items()}
        return [v-centers[r["industry"]] for v, r in zip(values, rows)]

    basis = []
    for name in (*controls, field):
        col = centered(name)
        for vector in basis:
            weight = dot(vector, col)
            col = [x-weight*y for x, y in zip(col, vector)]
        if name == field:
            return col
        norm = sqrt(dot(col, col))
        if norm > 1e-8:
            basis.append([x/norm for x in col])


def restrict(rows):
    counts = Counter(r["industry"] for r in rows)
    return [r for r in rows if counts[r["industry"]] >= 5]


def evaluate(rows, outcome):
    # Membership and portfolio ranks are fixed without looking at exits.
    scored = sorted(zip(residuals(rows, "stock"), rows), key=lambda item: (item[0], item[1]["symbol"]))
    n = len(rows)//5
    valid = restrict([r for r in rows if r[outcome] is not None])
    result = dict(observed=sum(r[outcome] is not None for r in rows), comparable=len(valid))
    if len(valid) >= 30:
        y = ranks([r[outcome] for r in valid])
        result.update(
            raw=correlation(ranks([r["stock"] for r in valid]), y),
            single=correlation(ranks([r["intensity"] for r in valid]), y),
            partial=correlation(residuals(valid, "stock"), residuals(valid, outcome)),
        )
    if n >= 6 and scored[-n][0] > scored[n-1][0]:
        low, high = ([r[outcome] for _, r in leg if r[outcome] is not None]
                     for leg in (scored[:n], scored[-n:]))
        result.update(leg=n, missing_low=n-len(low), missing_high=n-len(high))
        if high and low:
            result.update(high=mean(high), low=mean(low), spread=mean(high)-mean(low))
            if outcome != "sales_next":
                result["stress"] = result["spread"] - 4*0.0025
    return result


def describe(years):
    answer = {}
    for key in ("sales_next", "three_month", "twelve_month"):
        reports = [r[key] for r in years if r[key]]
        stats = {}
        for metric in ("single", "raw", "partial", "spread", "stress"):
            values = [r[metric] for r in reports if r.get(metric) is not None]
            if values:
                stats[metric] = dict(n=len(values), mean=mean(values), median=median(values),
                                     positive=sum(v > 0 for v in values))
        answer[key] = stats
    return answer


def accounts(records, excluded):
    """Suppress ambiguous versions. Missing R&D stays missing, including early years."""
    groups = defaultdict(list)
    for symbol, end, announced, actual, revenue, expense, profit in records:
        if symbol.split(".")[0] in excluded:
            continue
        y = int(end[:4])
        dates = [date.fromisoformat(d) for d in (announced, actual) if d and len(d) == 8]
        if len(dates) != 2 or min(dates) <= date(y, 12, 31) or max(dates) > date(y+1, 5, 31):
            continue
        groups[y, symbol].append((revenue, expense, profit))
    return {key: values[0] for key, values in groups.items()
            if len(values) == 1 and positive(values[0][0])}


def positive(v):
    return v is not None and isfinite(v) and v > 0


def build(year, book, market, industries, prices, dates):
    rows = []
    counts = Counter()
    entry, short, long = dates
    for symbol, (size, ps, close) in sorted(market.items()):
        latest = book.get((year, symbol))
        if not latest:
            continue
        counts["annual"] += 1
        rev, rd, profit = latest
        if rd is None or not isfinite(rd) or rd < 0:
            continue
        counts["rd"] += 1
        prev, older = (book.get((year-lag, symbol)) for lag in (1, 2))
        if not all(a and a[1] is not None and isfinite(a[1]) and a[1] >= 0 for a in (prev, older)):
            continue
        counts["history"] += 1
        lag = prices["lag"].get(symbol)
        if (symbol not in industries or profit is None or not isfinite(profit)
                or not all(map(positive, (size, ps, close, lag)))):
            continue
        counts["controls"] += 1
        start = prices[entry].get(symbol)
        if not positive(start):
            continue
        counts["entry"] += 1
        future = book.get((year+1, symbol))

        def change(day):
            value = prices.get(day, {}).get(symbol)
            return value/start - 1 if positive(value) else None

        rows.append(dict(symbol=symbol, industry=industries[symbol], size=size, sales_yield=1/ps,
                         margin=profit/rev, growth=rev/prev[0]-1, momentum=close/lag-1,
                         intensity=rd/rev, stock=(rd+0.8*prev[1]+0.64*older[1])/rev,
                         sales_next=future[0]/rev-1 if future else None,
                         three_month=change(short), twelve_month=change(long)))
    return counts, restrict(rows)


def digest(path):
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def unique(rows):
    out = {}
    for code, *values in rows:
        if code in out:
            raise ValueError("Duplicate market key")
        out[code] = tuple(values)
    return out


def run(contract, output, registries):
    import duckdb
    output = output.resolve()
    if any(git_marker(p) for p in (output, *output.parents)):
        raise ValueError("Keep private results outside Git")
    output.mkdir(mode=0o700)
    excluded = set(frozen_sample(load_protocol()))
    assets = json.loads(contract.read_bytes())["assets"]
    fingerprints = {}
    files = {}

    def source(key, suffix=""):
        path = (Path(assets[key]["resolved_path"])/suffix).resolve(strict=True)
        if path not in files:
            files[path] = (path.stat().st_size, path.stat().st_mtime_ns)
            fingerprints[key+"/"+suffix] = digest(path)
        return str(path)

    pdf = defaultdict(set)
    hashes = set()
    for registry in registries:
        with registry.open(newline="") as f:
            for r in csv.DictReader(f):
                if r["code"] in excluded or r["sha256"] in hashes:
                    raise ValueError("Blind or duplicated archive file")
                hashes.add(r["sha256"])
                pdf[int(r["year"])].add(r["code"])
    db = duckdb.connect(config={"threads": 2, "memory_limit": "2GB"})
    cal = db.execute("""select distinct cal_date from read_parquet(?, hive_partitioning=false)
                        where exchange='SSE' and is_open=1 order by 1""",
                     [source("trade_cal")]).fetchall()
    months = defaultdict(list)
    for d, in cal:
        months[d[:6]].append(d)
    inc = source("normalized_fundamentals", "components/income/data/part.parquet")
    records = db.execute("""select ts_code,end_date,ann_date,f_ann_date,revenue,rd_exp,n_income
        from read_parquet(?, hive_partitioning=false) where report_type='1' and comp_type='1'
        and end_date between '20141231' and '20251231' and right(end_date,4)='1231'
        and regexp_full_match(ts_code,'(60[0-9]{4}|68[0-9]{4}|00[0-9]{4}|30[0-9]{4})[.](SH|SZ)')""",
                         [inc]).fetchall()
    book = accounts(records, excluded)
    industry = source("industry_changes", "data/part.parquet")
    price_cache = {}

    def partition(key, d):
        return source(key, "data/trade_date="+d+"/part.parquet")

    def price(d):
        if d not in price_cache:
            values = []
            for asset, field in (("daily", "case when vol>0 then close end"), ("adj_factor", "adj_factor")):
                data = db.execute(f"select ts_code,{field},trade_date from read_parquet(?, hive_partitioning=false)",
                                  [partition(asset, d)]).fetchall()
                if not data or any(row[-1] != d for row in data):
                    raise ValueError("Market date mismatch")
                values.append(unique(data))
            quotes, factors = values
            price_cache[d] = {s: v[0]*factors[s][0] for s, v in quotes.items()
                              if s in factors and positive(v[0]) and positive(factors[s][0])
                              and s.split(".")[0] not in excluded}
        return price_cache[d]

    annual = []
    for year in YEARS:
        y = year+1
        cutoff = months[f"{y}05"][-1]
        lag = months[f"{year}05"][-1]
        entry, short = months[f"{y}06"][0], months[f"{y}09"][0]
        long = months[f"{y+1}06"][0] if year < YEARS.stop-1 else None
        industries = dict(db.execute("""select symbol,min(industry_code) from read_parquet(?, hive_partitioning=false)
            where industry_system='sw2021_l3' and effective_date between '19000101' and ?
            and (end_date='' or end_date>?) and industry_code!=''
            group by symbol having count(*)=1""", [industry, cutoff, cutoff]).fetchall())
        quotes = price(cutoff)
        basic = unique(db.execute("""select ts_code,total_mv,ps_ttm from read_parquet(?, hive_partitioning=false)
            where trade_date=?""", [partition("daily_basic", cutoff), cutoff]).fetchall())
        if not basic or not industries:
            raise ValueError("Missing market or sector data")
        market = {s: (*v, quotes[s]) for s, v in basic.items() if s in quotes}
        dates = (entry, short, long)
        prices = {d: price(d) for d in dates if d}
        prices["lag"] = price(lag)
        counts, rows = build(year, book, market, industries, prices, dates)
        for key in ("annual", "rd", "history", "controls", "entry"):
            counts.setdefault(key, 0)
        facts = dict(year=year, cutoff=cutoff, entry_date=entry, short_date=short, long_date=long,
                     archived=len(pdf[year]), **counts, cohort=len(rows))
        for field in ("sales_next", "three_month", "twelve_month"):
            facts[field] = evaluate(rows, field) if rows and any(r[field] is not None for r in rows) else None
        annual.append(facts)
        with (output/f"{year}.jsonl").open("x") as f:
            for row in rows:
                print(json.dumps(row, allow_nan=False, sort_keys=True), file=f)
    if any((f.stat().st_size, f.stat().st_mtime_ns) != stat for f, stat in files.items()):
        raise ValueError("Inputs changed during audit")
    payload = dict(protocol="083f537", source=digest(Path(__file__)), duckdb=duckdb.__version__,
                   contract=digest(contract), registries=[digest(f) for f in registries],
                   files=len(hashes), years=annual, summary=describe(annual),
                   historical_availability_verified=False)
    (output/"inputs.json").write_text(json.dumps(fingerprints, sort_keys=True))
    (output/"summary.json").write_text(json.dumps(payload, allow_nan=False, indent=2))
    print(json.dumps(payload, allow_nan=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("registries", type=Path, nargs="+")
    args = parser.parse_args()
    run(args.contract, args.output, args.registries)


if __name__ == "__main__":
    main()
