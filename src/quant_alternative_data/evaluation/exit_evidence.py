"""Reconcile the fixed 12-month A-share exit diagnostics. Keep individual assignments private. Review chart counts and public notice links separately."""
import argparse
from collections import defaultdict
import csv
from datetime import datetime
import json
from math import isclose, isfinite
from pathlib import Path

from src.quant_alternative_data.evaluation import decade
from src.quant_alternative_data.storage import git_marker

PANELS = {"cash": ("cash_years", "quality", "roa"), "rd": ("years", "stock", "intensity")}
HORIZONS = (0, 1, 5, 20)
PART = "data/trade_date={}/part.parquet"
POSITION = ("study", "year", "symbol", "side", "entry", "target", "initial", "original", "listed", "delisted")
QUOTE = ("symbol", "target", "offset", "day", "present", "volume", "close", "high", "low", "factor", "up", "down")


def validate_output(folder):
    if any(git_marker(x) for x in (folder, *folder.parents)):
        raise ValueError("Keep private results outside Git")


def groups(rows, signal, baseline):
    if len(rows)//5 < 6 or len({r["symbol"] for r in rows}) != len(rows):
        raise ValueError("Too few members or duplicate symbol")
    ranked = decade.residuals(rows, signal, (*decade.CONTROLS[:-1], baseline))
    if not all(map(isfinite, ranked)):
        raise ValueError("Non-finite score")
    ordered = sorted(zip(ranked, rows, strict=True), key=lambda e: (e[0], e[1]["symbol"]))
    n = len(rows)//5
    if ordered[-n][0] <= ordered[n-1][0]:
        raise ValueError("Unseparated groups")
    for label, leg in (("low", ordered[:n]), ("high", ordered[-n:])):
        for _, row in leg:
            yield label, row


def positions(folder, history, excluded):
    for study, (name, signal, baseline) in PANELS.items():
        annual = history[name]
        if [item["year"] for item in annual] != list(decade.YEARS):
            raise ValueError("Incomplete formation history")
        for item in annual:
            year = item["year"]
            rows = [json.loads(line) for line in (folder/f"{study}-{year}.jsonl").read_bytes().splitlines()]
            if len(rows) != item["cohort"] or any(r["symbol"].split(".")[0] in excluded for r in rows):
                raise ValueError("Unexpected membership")
            target = item["long_date"]
            if year == decade.YEARS.stop-1:
                if target or item["twelve_month"] is not None or any(r["twelve_month"] is not None for r in rows):
                    raise ValueError("Immature window")
                continue
            if not rows and item["twelve_month"] is None:
                continue
            expected = item["twelve_month"]
            if not target or not expected or decade.evaluate(rows, "twelve_month", signal, baseline) != expected:
                raise ValueError("Cannot reproduce original window")
            for side, row in groups(rows, signal, baseline):
                yield (study, year, row["symbol"], side, item["entry_date"], target, row["twelve_month"])


class Sources:
    """Check the original contract, then fingerprint both reused and additional partitions."""
    def __init__(self, contract, folder):
        self.assets = json.loads(contract.read_bytes())["assets"]
        self.files, self.hashes = {}, {}
        self.history = json.loads((folder/"summary.json").read_bytes())
        old = json.loads((folder/"inputs.json").read_bytes())
        if (self.history["contract"] != decade.digest(contract)
                or self.history["source"] != decade.digest(Path(decade.__file__))
                or self.history["protocol"] != "083f537" or self.history["cash_protocol"] != "c93a476"
                or self.history["historical_availability_verified"] is not False):
            raise ValueError("Use the retained contract, implementation and protocols")
        for key, value in sorted(old.items()):
            asset, suffix = key.split("/", 1)
            if asset not in {"trade_cal", "daily", "daily_basic", "adj_factor",
                             "normalized_fundamentals", "industry_changes"}:
                raise ValueError("Unknown original asset")
            self.source(asset, suffix)
            if self.hashes[key] != value:
                raise ValueError("Changed original partition")
        self.original = set(old)
        if not self.original:
            raise ValueError("Empty original manifest")

    def source(self, key, suffix="", *, original=False):
        label = key+"/"+suffix
        if original and label not in self.original:
            raise ValueError("Missing original partition receipt")
        entry = self.assets[key]
        if entry["availability"] != "available":
            raise ValueError("Unavailable asset: "+key)
        root = Path(entry["resolved_path"]).resolve(strict=True)
        path = (root/suffix).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError("Invalid partition")
        if label not in self.hashes:
            self.files[path] = (path.stat().st_size, path.stat().st_mtime_ns)
            self.hashes[label] = decade.digest(path)
        return str(path)

    def verify(self):
        if any((f.stat().st_size, f.stat().st_mtime_ns) != s for f, s in self.files.items()):
            raise ValueError("Market inputs changed during read")


def read_days(db, source):
    days = [row[0] for row in db.execute("""select cal_date from read_parquet(?,hive_partitioning=false)
                  where exchange='SSE' and is_open=1 order by 1""", [source("trade_cal", original=True)]).fetchall()]
    if not days or len(set(days)) != len(days):
        raise ValueError("Bad calendar")
    for day in days:
        datetime.strptime(day, "%Y%m%d")
    return days


def window(days, year, entry, target):
    for y, day in ((year+1, entry), (year+2, target)):
        if next((d for d in days if d.startswith(str(y)+"06")), None) != day:
            raise ValueError("Incorrect June session")
    i = days.index(target)
    result = days[i:i+21]
    if len(result) != 21:
        raise ValueError("Incomplete follow-up")
    return result


def records_for(db, source, key, fields, day, required):
    path = source(key, PART.format(day), original=required)
    rows = db.execute(f"select ts_code,{fields},trade_date from read_parquet(?,hive_partitioning=false)",
                      [path]).fetchall()
    if not rows or any(row[-1] != day for row in rows):
        raise ValueError("Unexpected market date")
    return decade.unique(rows)


def observations(db, source, day, *, entry=False, original=False):
    bars = records_for(db, source, "daily", "vol,close,high,low", day, original)
    factors = records_for(db, source, "adj_factor", "adj_factor", day, original)
    limits = {} if entry else records_for(db, source, "limit_status", "up_limit,down_limit", day, False)

    def read(symbol):
        fields = (*bars.get(symbol, (None,)*4)[:4], factors.get(symbol, (None,))[0],
                  *limits.get(symbol, (None,)*2)[:2])
        return (int(symbol in bars), *(x if x is not None and isfinite(x) else None for x in fields))
    return read


def issue(observation):
    present, volume, close, _, _, factor, *_ = observation
    if not present:
        return "no_row"
    for k, x in (("volume", volume), ("close", close), ("factor", factor)):
        if not decade.positive(x):
            return k
    return "observed"


def same(x, y):
    return x is y if x is None or y is None else isclose(x, y, rel_tol=1e-12, abs_tol=1e-12)


def stage(contract, folder, output):
    import duckdb
    output = output.resolve()
    validate_output(output)
    src = Sources(contract, folder)
    before = {f.name: decade.digest(f) for f in (folder/"inputs.json", folder/"summary.json",
              *(folder/f"{s}-{y}.jsonl" for s in PANELS for y in decade.YEARS))}
    excluded = set(decade.frozen_sample(decade.load_protocol()))
    by_date = defaultdict(list)
    for position in positions(folder, src.history, excluded):
        by_date[position[5]].append(position)
    if not by_date:
        raise ValueError("Empty audit")
    output.mkdir(mode=0o700)
    with duckdb.connect(config={"threads": 2, "memory_limit": "2GB"}) as db:
        days = read_days(db, src.source)
        identity = decade.unique(db.execute("""select ts_code,list_date,delist_date from
                         read_parquet(?,hive_partitioning=false)""", [src.source("instruments")]).fetchall())
        with (output/"positions.csv").open("x", newline="") as a, (output/"quotes.csv").open("x", newline="") as b:
            enrolled, quotes = csv.writer(a), csv.writer(b)
            enrolled.writerow(POSITION)
            quotes.writerow(QUOTE)
            for target, items in sorted(by_date.items()):
                entry = items[0][4]
                calendar = window(days, items[0][1], entry, target)
                start = observations(db, src.source, entry, entry=True, original=True)
                end = observations(db, src.source, target, original=True)
                missing = set()
                for study, year, symbol, side, when, _, original in items:
                    if entry != when or year != items[0][1] or issue(start(symbol)) != "observed":
                        raise ValueError("Wrong cohort or entry quote")
                    now, after = start(symbol), end(symbol)
                    initial = now[2]*now[5]
                    observed = after[2]*after[5]/initial-1 if issue(after) == "observed" else None
                    if not same(original, observed):
                        raise ValueError("Original adjusted return changed")
                    if original is None:
                        missing.add(symbol)
                    listed, delisted = identity.get(symbol, (None, None))
                    enrolled.writerow((study, year, symbol, side, entry, target, initial, original, listed, delisted))
                for offset, day in enumerate(calendar):
                    names = missing if offset else {item[2] for item in items}
                    if not names:
                        continue
                    read = observations(db, src.source, day) if offset else end
                    for symbol in sorted(names):
                        quotes.writerow((symbol, target, offset, day, *read(symbol)))
    src.verify()
    if any(decade.digest(folder/name) != sha for name, sha in before.items()):
        raise ValueError("Cohort changed during audit")
    manifest = dict(market=src.hashes, contract=src.history["contract"], original_files=len(src.original),
                    retained=before,
                    versions={k: src.assets[k]["as_of"] for k in ("daily","limit_status","instruments","adj_factor")},
                    exports={f.name: decade.digest(f) for f in output.glob("*.csv")},
                    duckdb=duckdb.__version__, historical_availability_verified=False)
    (output/"manifest.json").write_text(json.dumps(manifest, sort_keys=True))
    print("Staged", sum(map(len, by_date.values())), "assignments across", len(by_date), "exit dates")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    build = sub.add_parser("stage", help="Replay the fixed original assignments and prepare a Java audit")
    build.add_argument("contract", type=Path)
    build.add_argument("study", type=Path)
    build.add_argument("output", type=Path)
    check = sub.add_parser("check", help="Compare the Java observations to an independent reference")
    check.add_argument("inputs", type=Path)
    check.add_argument("audit", type=Path)
    trace = sub.add_parser("trace", help="Classify missing dates and check subsequent price availability only")
    for name in ("inputs", "audit", "contract", "suspensions", "output"):
        trace.add_argument(name, type=Path)
    chart = sub.add_parser("chart", help="Print only checked event counts for public review")
    chart.add_argument("summary", type=Path)
    sub.add_parser("notices", help="Print a directory using the public notice register alone")
    args = cli.parse_args()
    if args.command == "notices":
        from src.quant_alternative_data.evaluation.exit_notices import public_notices
        print(public_notices())
        return
    if args.command == "chart":
        from src.quant_alternative_data.evaluation.exit_trace import public_counts
        print(public_counts(json.loads(args.summary.read_bytes())))
        return
    if args.command == "trace":
        from src.quant_alternative_data.evaluation.exit_trace import run
        return run(args.inputs, args.audit, args.contract, args.suspensions, args.output)
    if args.command == "stage":
        return stage(args.contract, args.study, args.output)
    from src.quant_alternative_data.evaluation.exit_check import verify
    print(json.dumps(verify(args.inputs, args.audit), allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
