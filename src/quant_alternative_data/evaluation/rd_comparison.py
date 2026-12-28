"""Reproduce a fixed, historical R&D comparison from two private accounting panels."""
import argparse
import csv
import json
from math import isclose
from pathlib import Path

from . import decade, rd_markets, us_study
from .exit_evidence import Sources, validate_output
from .international import TABLES, us_panel

# These inputs identify the two original experiments. No replacement from a live database.
CN = {
    "summary.json": "7160edf7ab441afc4ef48cb5bb7a739353578628eb39869562c82d76138f2609",
    "inputs.json": "0652f3263e44130af43997c1d1d89134b41eaa77e5b2e894a224cc056abe8e6c",
    "rd-2020.jsonl": "01be66dc0e0c150c28f7ec06eea3a706e95d68fddfa3a29774d3e92ccf3c4681",
    "rd-2021.jsonl": "629cbeaef349227c54778d7c77bc0c73b5203204f250c2e3bb6c33f6d237726a",
    "rd-2022.jsonl": "d7494eb154ab52f283181ebcf5fed04cc7463f022ac62de413c683430d5db6a4",
    "rd-2023.jsonl": "4376489153d948e88fc64fd7493e9f31febc9c466cad836623d313159781124d",
    "rd-2024.jsonl": "e739dfa4c34a239f1043d2bda256635646201714360c2e2ac305c1c94357c681",
}
US = {
    "panel.csv": "e29e3aabdf63f8242c7ce380ce6e68a17d51dd376b1b6817ea0c1f0b177fa61e",
    "summary.json": "d39c6f69d73e116ea564fe516a198524f819cfe465e28a9e22754d1734f880ca",
    "agreement.json": "496d493e6e709e03cd034d7ec6768f5468b76d0e6a5a77664ff8026ec47efa82",
}


def retained(folder, files):
    if any(decade.digest(folder/k) != v for k, v in files.items()):
        raise ValueError("Changed study snapshot")


def sec(folder):
    retained(folder, US)
    financials = us_study.from_sec(us_study.records(folder/"panel.csv"))
    income, _, _, sectors = [financials[name] for name in TABLES]
    old = json.loads((folder/"summary.json").read_bytes())
    if (us_panel(financials) != old["as_filed"] or old["availability_at_trade_time_verified"] is not False
            or old["verification"]["panel_sha256"] != US["panel.csv"]):
        raise ValueError("Use the reviewed SEC snapshot")
    book = {(year, code): (sales, -expense if expense is not None else None)
            for (code, year), (sales, _, expense) in income.items()}
    return {year: [row for code, industry in sectors.items()
                   if (row := feature(book, code, year, industry)) is not None]
            for year in rd_markets.YEARS}, old["as_filed"]["years"]


def feature(book, code, year, industry):
    reports = [book.get((year-lag, code)) for lag in range(3)]
    return rd_markets.features(code, industry, reports, book.get((year+1, code), (None,))[0])


def match(original, book, excluded, year):
    code = original["symbol"]
    if code.split(".")[0] in excluded:
        raise ValueError("Blind company in historical panel")
    row = feature(book, code, year, original["industry"])
    if not row or any(original[k] != row[k] for k in ("intensity", "stock", "sales_next", "growth")):
        raise ValueError("Annual amounts no longer match the original study")
    if not decade.positive(original["sales_yield"]):
        raise ValueError("Expected positive trailing sales yield")
    return dict(original, **row, ps=1/original["sales_yield"])


def mainland(folder, contract):
    import duckdb
    retained(folder, CN)
    sources = Sources(contract, folder)
    excluded = set(decade.frozen_sample(decade.load_protocol()))
    path = sources.source("normalized_fundamentals", "components/income/data/part.parquet", original=True)
    with duckdb.connect(config={"threads": 2, "memory_limit": "2GB"}) as db:
        records = db.execute("""select ts_code,end_date,ann_date,f_ann_date,revenue,rd_exp
            from read_parquet(?, hive_partitioning=false) where report_type='1' and comp_type='1'
            and end_date between '20181231' and '20251231' and right(end_date,4)='1231'
            and regexp_full_match(ts_code,'(60[0-9]{4}|68[0-9]{4}|00[0-9]{4}|30[0-9]{4})[.](SH|SZ)')""",
                             [path]).fetchall()
    book = decade.accounts(records, excluded)
    annual = {}
    for year in rd_markets.YEARS:
        with (folder/f"rd-{year}.jsonl").open() as f:
            annual[year] = [match(json.loads(line), book, excluded, year) for line in f]
    sources.verify()
    return annual, sources.history["years"]


def unchanged(public, reference):
    for market, reports in reference.items():
        previous = {r["year"]: r["sales_next" if market == "CN" else "rd"] for r in reports}
        for row in public[market]["annual"]:
            item = previous[row["year"]]
            if (row["n"] != item["comparable"] or not isclose(row["raw"], item["raw"], abs_tol=1e-12)
                    or not isclose(row["full" if market == "CN" else "current"], item["partial"],
                                   abs_tol=1e-12)):
                raise ValueError("Baseline membership or rank coefficient changed")


def run(cn, us, contract, output, audit=None):
    validate_output(output.resolve())
    cn_windows, cn_previous = mainland(cn, contract)
    us_windows, us_previous = sec(us)
    output.mkdir(mode=0o700)
    public = rd_markets.compare({"CN": cn_windows, "US": us_windows},
                                output/"components.csv", output/"price-checks.json")
    unchanged(public, {"CN": cn_previous, "US": us_previous})
    retained(cn, CN)
    retained(us, US)
    if audit is not None:
        with audit.open(newline="") as f:
            rd_markets.verify(csv.DictReader(f), public)
        body = json.dumps(public, indent=2, allow_nan=False, sort_keys=True)
        with (output/"rd-results.mjs").open("x") as f:
            f.write("export const results = "+body+";\n")
    with (output/"summary.json").open("x") as f:
        json.dump(dict(independent_arithmetic=audit is not None, point_in_time_verified=False,
                       comparison=public), f, indent=2, allow_nan=False)
    print(json.dumps({k: v["summary"] for k, v in public.items()}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("decade", "sec", "contract", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--audit", type=Path, help="Independent rd-window CSV required for a Pages excerpt")
    args = parser.parse_args()
    run(args.decade, args.sec, args.contract, args.output, args.audit)


if __name__ == "__main__":
    main()
