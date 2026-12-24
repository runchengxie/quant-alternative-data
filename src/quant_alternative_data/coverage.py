"""Historical coverage diagnostic. No point-in-time availability or return claims."""
from collections import defaultdict
from pathlib import Path
import argparse
import csv
import hashlib
import json
import math


def rank(values, size):
    return sorted(values, key=lambda code: (-values[code], code))[:size]


def positive(value):
    return value is not None and math.isfinite(value) and value > 0


def month_ends(days, start, end):
    if days != sorted(set(days)):
        raise ValueError("Calendar must be strictly increasing")
    pairs = [(a, b) for a, b in zip(days, days[1:])
             if start <= int(a[:4]) <= end and a[:6] != b[:6]]
    expected = [f"{year}{m:02d}" for year in range(start, end + 1) for m in range(1, 13)]
    if not expected or [a[:6] for a, _ in pairs] != expected:
        raise ValueError("Incomplete monthly calendar or missing next session")
    return pairs


def run(contract, output, start=2016, end=2025, size=800):
    import duckdb

    if size < 1:
        raise ValueError("Invalid selection size")
    contents = contract.read_bytes()
    assets = json.loads(contents)["assets"]
    def source(key):
        return Path(assets[key]["resolved_path"]).resolve(strict=True)

    def part(key, day):
        return source(key) / "data" / ("trade_date=" + day) / "part.parquet"

    con = duckdb.connect(config={"threads": 2, "memory_limit": "1GB"})
    def read(path, cols, condition=""):
        return con.execute("SELECT " + cols + " FROM read_parquet(?, hive_partitioning=false) " + condition,
                           [str(path)]).fetchall()

    days = [str(d) for d, in read(source("trade_cal"), "cal_date",
                                   "WHERE exchange='SSE' AND is_open=1 ORDER BY cal_date")]
    ends = month_ends(days, start, end)
    window = [day for day in days if start <= int(day[:4]) <= end]
    gaps = {key: [day for day in window if not part(key, day).is_file()]
            for key in ("daily", "adj_factor", "daily_basic")}
    instruments = read(source("instruments"), "ts_code,list_date,delist_date")
    master = {s: (str(l), str(d) if d else None) for s, l, d in instruments}
    if len(master) != len(instruments):
        raise ValueError("Duplicate security in master")
    liquidity = defaultdict(dict)
    with source("universe_by_date").open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["selected"] == "1" and start <= int(r["trade_date"][:4]) <= end:
                bucket = liquidity[r["trade_date"]]
                if r["symbol"] in bucket:
                    raise ValueError("Duplicate liquidity member")
                metric = float(r["liq_metric"])
                if not math.isfinite(metric):
                    raise ValueError(f"Nonfinite liquidity on {r['trade_date']}")
                bucket[r["symbol"]] = metric
    output.mkdir(parents=True, exist_ok=False)
    counts, unique, ever, exited = [], set(), set(), set()
    digest = hashlib.sha256()
    with (output / "diagnostic.csv").open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["as_of", "next_session", "security", "cap_rank", "liquidity_rank"])
        for day, following in ends:
            file = part("daily_basic", day)
            digest.update(hashlib.sha256(file.read_bytes()).digest())
            records = read(file, "ts_code,trade_date,close,free_share,circ_mv")
            caps, missing, symbols = {}, {}, set()
            for code, stamp, close, shares, tradable in records:
                if str(stamp) != day or not code or code in symbols:
                    raise ValueError(f"Unexpected date or duplicate at {day}")
                symbols.add(code)
                if positive(close) and positive(shares):
                    caps[code] = close * shares
                else:
                    missing[code] = tradable
            if len(caps) < size or len(liquidity[day]) < size:
                raise ValueError(f"Insufficient observations at {day}")
            selected, liquid = rank(caps, size), rank(liquidity[day], size)
            cutoff = caps[selected[-1]]
            possible = sum(not positive(v) or v >= cutoff for v in missing.values())
            listed = {s for s, (l, d) in master.items() if l <= day and (not d or d > day)}
            # Current master used only for diagnostic counts, never for historical selection.
            unique.update(symbols)
            ever.update(selected)
            exited.update(s for s in selected if s in master and master[s][1] and master[s][1] > day)
            liq_rank = {s: i for i, s in enumerate(liquid, 1)}
            for i, code in enumerate(selected, 1):
                writer.writerow([day, following, code, i, liq_rank.get(code, "")])
            counts.append(dict(day=day, observed=len(symbols), listed=len(listed),
                               listed_without_row=len(listed-symbols), outside_master=len(symbols-listed),
                               missing_cap=len(missing), possible_rank_change=possible,
                               overlap=len(set(selected) & set(liquid))))
    with (output / "months.csv").open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(counts[0]))
        w.writeheader()
        w.writerows(counts)
    summary = dict(start=start, end=end, size=size, months=len(counts), sessions=len(window),
                   missing_partitions=gaps, distinct_observed=len(unique), distinct_selected=len(ever),
                   subsequently_delisted=len(exited),
                   months_with_missing_cap=sum(bool(r["missing_cap"]) for r in counts),
                   months_at_risk=sum(bool(r["possible_rank_change"]) for r in counts),
                   mean_overlap=sum(r["overlap"] for r in counts)/len(counts),
                   first=counts[0], last=counts[-1], duckdb=duckdb.__version__,
                   contract_sha256=hashlib.sha256(contents).hexdigest(),
                   month_end_files_sha256=digest.hexdigest(),
                   status="retrospective_diagnostic_only")
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("contract", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", type=int, default=2016)
    parser.add_argument("--end", type=int, default=2025)
    parser.add_argument("--size", type=int, default=800)
    args = parser.parse_args()
    print(json.dumps(run(args.contract, args.output, args.start, args.end, args.size)))
