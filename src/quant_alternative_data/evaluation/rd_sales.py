"""Compare actual R&D with a sales-only score on the frozen mainland and US cohorts."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
from io import StringIO
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import mean

from ..paths import ROOT
from . import decade
from .rd_markets import COLUMNS, MAIN, YEARS, corr, features, legs

SOURCE = "bef691aecfcace5b402d66c7698f405998fcd0900f2977a65575c81f822a2e9a"
MARKETS = ("CN", "US")
CONTROLS = (*MAIN, "history")
MODELS = {
    "mae_history": ("history",),
    "mae_current": ("history", "intensity"),
    "mae_stock": ("history", "intensity", "stock"),
    "mae_own": ("history", "intensity", "own"),
}
COUNTS = ("formed", "n", "size", "low_overlap", "high_overlap", "train_end", "train_n")
HEADER = ("market", "year", *COUNTS, "current", "history", "adjusted", "alignment", "controlled",
          "own", "own_controlled", "ps_current", "ps_history", "ps_controlled", *MODELS)


def observation(r):
    def amount(key, allow_zero=False):
        x = float(r[key])
        if not isfinite(x) or x < 0 or (x == 0 and not allow_zero):
            raise ValueError("Invalid amount")
        return x

    if (r["market"] not in MARKETS or not r["industry"].strip() or not r["symbol"].strip()
            or (r["market"] == "CN") != (r["ps"] != "")):
        raise ValueError("Check market, industry, symbol or price multiple")
    reports = [(amount("sales"+k), amount("rd"+k, True)) for k in ("", "1", "2")]
    row = features(r["symbol"], r["industry"], reports, amount("next_sales") if r["next_sales"] != "" else None)
    row["history"] = (.8*row["sales1"] + .64*row["sales2"]) / row["sales"]
    row["ps"] = amount("ps") if r["market"] == "CN" else None
    if any(isinstance(v, float) and not isfinite(v) for v in row.values()):
        raise ValueError("Non-finite ratio")
    return row


def cohorts(records):
    panels = defaultdict(list)
    seen = set()
    for r in records:
        if set(r) != set(COLUMNS) or None in r.values():
            raise ValueError("Incomplete components")
        key = r["market"], int(r["year"])
        identity = (*key, r["symbol"])
        if key[1] not in YEARS or str(key[1]) != r["year"] or identity in seen:
            raise ValueError("Repeated or out-of-range observation")
        panels[key].append(observation(r))
        seen.add(identity)
    if set(panels) != {(market, year) for market in MARKETS for year in YEARS}:
        raise ValueError("Expected ten market-years")
    return panels


def overlap(formed):
    original = legs(formed, MAIN)
    reference = legs(formed, MAIN, signal="history")
    if original is None or reference is None:
        return dict(size=None, low_overlap=None, high_overlap=None)

    def shared(index):
        sets = [{r["symbol"] for r in sort[index]} for sort in (original, reference)]
        return len(sets[0] & sets[1])

    return dict(size=len(original[0]), low_overlap=shared(0), high_overlap=shared(1))


def batch(formed, paired):
    """Rank inputs before removing any missing labels. Rank outcomes only on comparable pairs."""
    if len(paired) < 30:
        return []
    fields = ("history", "intensity", "stock", "own")
    columns = {key: decade.transform(formed, key) for key in fields}
    index = {row["symbol"]: i for i, row in enumerate(formed)}
    targets = decade.transform(paired, "sales_next")
    return [({k: v[index[row["symbol"]]] for k, v in columns.items()}, target)
            for row, target in zip(paired, targets, strict=True)]


def forecast(year, archive, test):
    """Omit the intervening cohort. Never tune on future or concurrent outcomes."""
    training = [archive[y] for y in YEARS if y <= year-2]
    if not training or not all(training) or not test:
        return dict.fromkeys(("train_end", "train_n", *MODELS))
    past = [pair for sample in training for pair in sample]
    result = dict(train_end=year-2, train_n=len(past))
    for name, fields in MODELS.items():
        weights = decade.fit(past, fields)
        result[name] = mean(abs(y-decade.dot(weights.values(), (x[k] for k in weights))) for x, y in test)
    return result


def evaluate(panels):
    result = {market: [] for market in MARKETS}
    for market, records in result.items():
        archive = {}
        for year in YEARS:
            formed = decade.restrict(panels[market, year])
            paired = decade.restrict([r for r in formed if r["sales_next"] is not None])
            test = batch(formed, paired)
            records.append(dict(
                year=year, formed=len(formed), n=len(paired), **overlap(formed),
                current=corr(paired, "stock", "sales_next", MAIN),
                history=corr(paired, "history", "sales_next", ()),
                adjusted=corr(paired, "history", "sales_next", MAIN),
                alignment=corr(paired, "stock", "history", MAIN),
                controlled=corr(paired, "stock", "sales_next", CONTROLS),
                own=corr(paired, "own", "sales_next", MAIN),
                own_controlled=corr(paired, "own", "sales_next", CONTROLS),
                ps_current=corr(formed, "stock", "ps", MAIN) if market == "CN" else None,
                ps_history=corr(formed, "history", "ps", MAIN) if market == "CN" else None,
                ps_controlled=corr(formed, "stock", "ps", CONTROLS) if market == "CN" else None,
                **forecast(year, archive, test)))
            archive[year] = test
    return result


def compare_original(data, module):
    prefix = "export const results = "
    text = module.strip()
    if not text.startswith(prefix) or not text.endswith(";"):
        raise ValueError("Check reference module format")
    reference = json.loads(text[len(prefix):-1])
    for market in MARKETS:
        for old, new in zip(reference[market]["annual"], data[market], strict=True):
            if any(old[k] != new[k] for k in ("year", "formed", "n", "current", "own")):
                raise ValueError("Prior study no longer matches")
            if market == "CN" and old["valuation"]["current"] != new["ps_current"]:
                raise ValueError("Prior valuation changed")


def verify(data, lines):
    expected = {(m, r["year"]): r for m, records in data.items() for r in records}
    reader = csv.DictReader(lines, strict=True)
    if tuple(reader.fieldnames or ()) != HEADER:
        raise ValueError("Unexpected independent audit header")
    for check in reader:
        if None in check or None in check.values():
            raise ValueError("Invalid audit row length")
        key = (check["market"], int(check["year"]))
        if key not in expected:
            raise ValueError("Repeated or unexpected audit row")
        original = expected.pop(key)
        for k in HEADER[2:]:
            want, raw = original[k], check[k]
            if want is None:
                same = raw == ""
            elif k in COUNTS:
                same = str(want) == raw
            else:
                same = isclose(want, float(raw), abs_tol=1e-10, rel_tol=0)
            if not same:
                raise ValueError(f"Independent result differs for {key} {k}")
    if expected:
        raise ValueError("Incomplete independent audit")


def script(data):
    return "export const salesReview = " + json.dumps(data, allow_nan=False, indent=2) + ";\n"


def run(path, audit):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != SOURCE:
        raise ValueError("Expected the reviewed historical R&D components file")
    reader = csv.DictReader(StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if tuple(reader.fieldnames or ()) != COLUMNS:
        raise ValueError("Unexpected components header")
    data = evaluate(cohorts(reader))
    compare_original(data, (ROOT/"docs/rd-results.mjs").read_text(encoding="utf-8"))
    with audit.open(encoding="utf-8", newline="") as f:
        verify(data, f)
    return script(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("components", type=Path, help="Private components.csv from rd-markets")
    parser.add_argument("--audit", required=True, type=Path, help="Independent Java rd-sales CSV")
    args = parser.parse_args()
    try:
        print(run(args.components, args.audit), end="")
    except (ValueError, OSError, csv.Error) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
