"""Offline operating diagnostics only. Never combine issuers or price returns across markets."""
import argparse
import csv
from contextlib import contextmanager
from datetime import date
from io import StringIO
import json
from math import isfinite
from pathlib import Path
from statistics import mean
import subprocess
import tarfile

from src.quant_alternative_data.evaluation.decade import correlation, digest, ranks, residuals, restrict

TABLES = {
    "us-income-annual-full.csv": ("Revenue", "Net Income", "Research & Development"),
    "us-balance-annual-full.csv": ("Total Assets",),
    "us-cashflow-annual-full.csv": ("Net Cash from Operating Activities",),
    "us-companies.csv": ("IndustryId",),
}


def number(raw):
    if not raw:
        return None
    x = float(raw)
    return x if isfinite(x) else None


def load_table(name, rows, strict):
    out = {}
    for row in rows:
        symbol = row["SimFinId"]
        if not symbol:
            continue
        if name == "us-companies.csv":
            key, values = symbol, row["IndustryId"] or None
        else:
            end = row["Report Date"]
            # SimFin labels year-end balance snapshots Q4, annual flows FY.
            periods = {"FY", "Q4"} if name == "us-balance-annual-full.csv" else {"FY"}
            if not end.endswith("-12-31") or row["Currency"] != "USD" or row["Fiscal Period"] not in periods:
                continue
            y = int(end[:4])
            if not 2013 <= y <= 2024 or str(y) != row["Fiscal Year"]:
                continue
            if strict:
                if not row["Publish Date"] or not row["Restated Date"]:
                    continue
                published, revised = (date.fromisoformat(row[k]) for k in ("Publish Date", "Restated Date"))
                if not date(y, 12, 31) < published <= revised <= date(y+1, 5, 31):
                    continue
            key = symbol, y
            values = tuple(number(row[field]) for field in TABLES[name])
        out[key] = None if key in out else values
    return {k: v for k, v in out.items() if v is not None}


@contextmanager
def decompress(path, expected):
    if not expected or digest(path) != expected:
        raise ValueError("US snapshot mismatch")
    with subprocess.Popen(["zstd", "-dc", "--long=27", "--", str(path.resolve())],
                          stdout=subprocess.PIPE) as process:
        try:
            yield process.stdout
            while process.stdout.read(1024*1024):
                pass
            if process.wait():
                raise ValueError("Unpacking failed")
        finally:
            process.stdout.close()


def members(stream):
    seen = set()
    with tarfile.open(mode="r|", fileobj=stream) as archive:
        for member in archive:
            name = member.name.removeprefix("USA/")
            if name not in TABLES:
                continue
            if name in seen or not member.isfile() or not 0 < member.size <= 100_000_000:
                raise ValueError("Unrecognized or repeated statement")
            seen.add(name)
            yield name, archive.extractfile(member).read()
    if seen != TABLES.keys():
        raise ValueError("Incomplete US archive")


def read_archive(stream):
    versions = {"bounded": {}, "latest": {}}
    for name, raw in members(stream):
        text = raw.decode("utf-8-sig")
        for mode, tables in versions.items():
            reader = csv.DictReader(StringIO(text), delimiter=";")
            tables[name] = load_table(name, reader, mode == "bounded")
    return versions


def measure(rows):
    sample = restrict(rows)
    result = dict(available=len(rows), comparable=len(sample))
    if len(sample) >= 30:
        result["raw"] = correlation(ranks([r["signal"] for r in sample]), ranks([r["future"] for r in sample]))
        result["partial"] = correlation(residuals(sample, "signal", ("baseline",)),
                                        residuals(sample, "future", ("baseline",)))
    return result


def us_panel(tables):
    income, assets, flows, codes = [tables[name] for name in TABLES]
    reports = []
    for y in range(2015, 2025):
        cash, research = [], []
        count = 0
        for (symbol, year), (rev, profit, expense) in income.items():
            if y != year or not rev or rev <= 0:
                continue
            count += 1
            following = income.get((symbol, y+1))
            industry = codes.get(symbol)
            if not industry or not following:
                continue
            asset = assets.get((symbol, y), (None,))[0]
            future_asset = assets.get((symbol, y+1), (None,))[0]
            ocf = flows.get((symbol, y), (None,))[0]
            if (asset and asset > 0 and future_asset and future_asset > 0
                    and None not in (profit, following[1], ocf)):
                cash.append(dict(industry=industry, baseline=profit/asset,
                                 signal=(ocf-profit)/asset, future=following[1]/future_asset))
            history = [income.get((symbol, y-i)) for i in range(3)]
            if (following[0] and following[0] > 0 and
                    all(r and r[0] and r[0] > 0 and r[2] is not None and r[2] <= 0 for r in history)):
                research.append(dict(industry=industry, baseline=-expense/rev,
                                     signal=-sum(w*r[2] for w, r in zip((1,.8,.64), history))/rev,
                                     future=following[0]/rev-1))
        reports.append(dict(year=y, revenue_rows=count, cash=measure(cash), rd=measure(research)))
    result = dict(years=reports)
    for metric in ("cash", "rd"):
        values = [r[metric]["partial"] for r in reports if r[metric].get("partial") is not None]
        result[metric] = dict(n=len(values), positive=sum(v>0 for v in values),
                              mean=mean(values) if values else None)
    return result


def hong_kong():
    # First-party FY2025 annual reports. Use consolidated profit including minorities.
    # Tencent: PDF pp.4,139 in CNY million. SMIC: pp.18,28 in USD thousand.
    firms = {"00700": [(2024,258521,196467,1780995), (2025,303052,229801,2038986)],
             "00981": [(2024,3175555,729993,49161248), (2025,3194303,988944,52271308)]}
    return {symbol: [dict(year=y, quality=(flow-profit)/assets, roa=profit/assets)
                     for y, flow, profit, assets in obs] for symbol, obs in firms.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--us", type=Path, help="SimFin USA.tar.zst")
    parser.add_argument("--sha256", help="Digest from the selected external manifest")
    args = parser.parse_args()
    data = {"hk": hong_kong(), "historical_availability_verified": False}
    if args.us:
        with decompress(args.us, args.sha256) as stream:
            tables = read_archive(stream)
        data["us"] = {k: us_panel(v) for k, v in tables.items()}
        data["sha256"] = args.sha256
    print(json.dumps(data, allow_nan=False))


if __name__ == "__main__":
    main()
