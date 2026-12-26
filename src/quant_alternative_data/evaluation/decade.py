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


def evaluate(rows, outcome, signal="stock", baseline="intensity"):
    controls = (*CONTROLS[:-1], baseline)
    # Membership and portfolio ranks are fixed without looking at exits.
    scored = sorted(zip(residuals(rows, signal, controls), rows), key=lambda item: (item[0], item[1]["symbol"]))
    n = len(rows)//5
    valid = restrict([r for r in rows if r[outcome] is not None])
    result = dict(observed=sum(r[outcome] is not None for r in rows), comparable=len(valid))
    if len(valid) >= 30:
        y = ranks([r[outcome] for r in valid])
        result.update(
            raw=correlation(ranks([r[signal] for r in valid]), y),
            single=correlation(ranks([r[baseline] for r in valid]), y),
            partial=correlation(residuals(valid, signal, controls), residuals(valid, outcome, controls)),
        )
    if n >= 6 and scored[-n][0] > scored[n-1][0]:
        low, high = ([r[outcome] for _, r in leg if r[outcome] is not None]
                     for leg in (scored[:n], scored[-n:]))
        result.update(leg=n, missing_low=n-len(low), missing_high=n-len(high))
        if high and low:
            result.update(high=mean(high), low=mean(low), spread=mean(high)-mean(low))
            if outcome in ("three_month", "twelve_month"):
                result["stress"] = result["spread"] - 4*0.0025
                # Deliberately adverse missing-price scenario. Not a bound on short losses.
                result["adverse"] = ((sum(high) - (n-len(high))) -
                                     (sum(low) + (n-len(low))))/n - 4*0.0025
    return result


def transform(rows, field):
    """Fractional rank less industry mean computed in this cohort only."""
    grades = ranks([r[field] for r in rows])
    groups = defaultdict(list)
    for row, grade in zip(rows, grades):
        groups[row["industry"]].append(grade)
    centers = {k: mean(v) for k, v in groups.items()}
    return [(g-centers[r["industry"]])/len(rows) for g, r in zip(grades, rows)]


def fit(history, fields):
    """Pooled ridge with a fixed penalty on mean squared rank error."""
    # Solve a small positive definite normal system by elimination.
    columns = [[x[k] for x, _ in history] for k in fields]
    target = [y for _, y in history]
    matrix = [[dot(a, b)+(0.001*len(history) if i == j else 0)
               for j, b in enumerate(columns)] + [dot(a, target)]
              for i, a in enumerate(columns)]
    for i, row in enumerate(matrix):
        pivot = row[i]
        row[:] = [x/pivot for x in row]
        for j, other in enumerate(matrix):
            if i != j:
                other[:] = [x-other[i]*v for x, v in zip(other, row)]
    return {k: row[-1] for k, row in zip(fields, matrix)}


def forward(history, rows, target, signal, baseline):
    """Form scores using current inputs and prior labels. Add current labels last."""
    fields = (*CONTROLS[:-1], baseline, signal)
    weights = None
    if len(history) >= 3:
        past = [pair for batch in history for pair in batch]
        weights = [fit(past, fields[:-1]), fit(past, fields)]
    if not rows:
        return None
    cols = {k: transform(rows, k) for k in fields}
    observed = [i for i, row in enumerate(rows) if row[target] is not None]
    if len(observed) < 30:
        return None
    labels = transform([rows[i] for i in observed], target)
    batch = [({k: cols[k][i] for k in fields}, label) for i, label in zip(observed, labels)]
    history.append(batch)
    if weights is None:
        return None
    errors = [mean(abs(y-dot(w.values(), (x[k] for k in w))) for x, y in batch) for w in weights]
    return dict(years_trained=len(history)-1, n=len(batch), base=errors[0], augmented=errors[1],
                improvement=errors[0]-errors[1])


def describe(years, target="sales_next"):
    answer = {}
    for key in (target, "three_month", "twelve_month"):
        reports = [r[key] for r in years if r[key]]
        stats = {}
        for metric in ("single", "raw", "partial", "spread", "stress", "adverse"):
            values = [r[metric] for r in reports if r.get(metric) is not None]
            if values:
                stats[metric] = dict(n=len(values), mean=mean(values), median=median(values),
                                     positive=sum(v > 0 for v in values))
        answer[key] = stats
    gains = [row["forward"]["improvement"] for row in years if row["forward"]]
    if gains:
        answer["forward"] = dict(n=len(gains), mean=mean(gains), positive=sum(x > 0 for x in gains))
    return answer


def asof(records, excluded):
    """Require unique on-time rows for each statement, never select by future results."""
    groups = defaultdict(list)
    for symbol, end, announced, actual, *values in records:
        if symbol.split(".")[0] in excluded:
            continue
        y = int(end[:4])
        dates = [date.fromisoformat(d) for d in (announced, actual) if d and len(d) == 8]
        if len(dates) == 2 and min(dates) > date(y, 12, 31) and max(dates) <= date(y+1, 5, 31):
            groups[y, symbol].append(tuple(values))
    return {key: items[0] for key, items in groups.items() if len(items) == 1}


def accounts(records, excluded):
    return {key: row for key, row in asof(records, excluded).items() if positive(row[0])}


def positive(v):
    return v is not None and isfinite(v) and v > 0


def build(year, book, market, industries, prices, dates, cash=None):
    rows = []
    counts = Counter()
    entry, short, long = dates
    for symbol, (size, ps, close) in sorted(market.items()):
        latest = book.get((year, symbol))
        if not latest:
            continue
        counts["annual"] += 1
        rev, rd, profit = latest
        prev = book.get((year-1, symbol))
        future = book.get((year+1, symbol))
        if cash is None:
            if rd is None or not isfinite(rd) or rd < 0:
                continue
            counts["rd"] += 1
            older = book.get((year-2, symbol))
            if not all(a and a[1] is not None and isfinite(a[1]) and a[1] >= 0 for a in (prev, older)):
                continue
            counts["history"] += 1
            features = dict(intensity=rd/rev, stock=(rd+0.8*prev[1]+0.64*older[1])/rev,
                            sales_next=future[0]/rev-1 if future else None)
        else:
            flows, assets = cash
            asset = assets.get((year, symbol), (None,))[0]
            flow = flows.get((year, symbol), (None,))[0]
            if not positive(asset) or flow is None or not isfinite(flow):
                continue
            counts["statements"] += 1
            if not prev or profit is None or not isfinite(profit):
                continue
            next_asset = assets.get((year+1, symbol), (None,))[0]
            available = future and future[2] is not None and isfinite(future[2]) and positive(next_asset)
            features = dict(roa=profit/asset, quality=(flow-profit)/asset,
                            roa_next=future[2]/next_asset if available else None)
        lag = prices["lag"].get(symbol)
        if (symbol not in industries or profit is None or not isfinite(profit)
                or not all(map(positive, (size, ps, close, lag)))):
            continue
        counts["controls"] += 1
        start = prices[entry].get(symbol)
        if not positive(start):
            continue
        counts["entry"] += 1

        def change(day):
            value = prices.get(day, {}).get(symbol)
            return value/start - 1 if positive(value) else None

        rows.append(dict(symbol=symbol, industry=industries[symbol], size=size, sales_yield=1/ps,
                         margin=profit/rev, growth=rev/prev[0]-1, momentum=close/lag-1,
                         **features,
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
    def statement(name, fields):
        path = source("normalized_fundamentals", f"components/{name}/data/part.parquet")
        return db.execute(f"""select ts_code,end_date,ann_date,f_ann_date,{fields}
            from read_parquet(?, hive_partitioning=false) where report_type='1' and comp_type='1'
            and end_date between '20141231' and '20251231' and right(end_date,4)='1231'
            and regexp_full_match(ts_code,'(60[0-9]{{4}}|68[0-9]{{4}}|00[0-9]{{4}}|30[0-9]{{4}})[.](SH|SZ)')""",
                          [path]).fetchall()

    book = accounts(statement("income", "revenue,rd_exp,n_income"), excluded)
    cash = (asof(statement("cashflow", "n_cashflow_act"), excluded),
            asof(statement("balancesheet", "total_assets"), excluded))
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

    annual, quality = [], []
    histories = defaultdict(list)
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
        for panel, prefix, inputs, target, signal, baseline in (
            (annual, "rd", None, "sales_next", "stock", "intensity"),
            (quality, "cash", cash, "roa_next", "quality", "roa"),
        ):
            counts, rows = build(year, book, market, industries, prices, dates, inputs)
            for key in ("annual", "controls", "entry", *(("rd", "history") if inputs is None else ("statements",))):
                counts.setdefault(key, 0)
            facts = dict(year=year, cutoff=cutoff, entry_date=entry, short_date=short, long_date=long,
                         archived=len(pdf[year]), **counts, cohort=len(rows))
            for field in (target, "three_month", "twelve_month"):
                facts[field] = (evaluate(rows, field, signal, baseline)
                                if any(r[field] is not None for r in rows) else None)
            facts["forward"] = forward(histories[prefix], rows, target, signal, baseline)
            panel.append(facts)
            with (output/f"{prefix}-{year}.jsonl").open("x") as f:
                for row in rows:
                    print(json.dumps(row, allow_nan=False, sort_keys=True), file=f)
    if any((f.stat().st_size, f.stat().st_mtime_ns) != stat for f, stat in files.items()):
        raise ValueError("Inputs changed during audit")
    payload = dict(protocol="083f537", source=digest(Path(__file__)), duckdb=duckdb.__version__,
                   contract=digest(contract), registries=[digest(f) for f in registries],
                   files=len(hashes), years=annual, summary=describe(annual),
                   cash_protocol="c93a476", cash_years=quality, cash_summary=describe(quality, "roa_next"),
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
