"""Does a cash advantage outweigh a small current profit disadvantage? Offline audit."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import re

from ..paths import PROFIT_PAIRS
from ..storage import outside
from . import profit_inputs as source
from .audit_values import signature, verify

YEARS = range(2019, 2025)
PP = 10_000  # one percentage point in millionths of assets
CAPS = (PP//2, PP, 2*PP)
RULES = ("main", "narrow", "wide", "any", "large", "agree", "positive", "other")
EMPTY = (0,)*6


@dataclass(frozen=True, slots=True)
class Firm:
    sector: str
    profit: int
    cash: int
    future: int | None
    # Keep the original sign when a very small loss rounds to zero.
    loss: bool | None = None


def units(value):
    # Match the panel's binary64 ratios, including at exact half-unit boundaries.
    scaled = round(Fraction.from_float(value) * 1_000_000)
    if abs(scaled) > 10**15:
        raise ValueError("Invalid ratio")
    return scaled


def read(text):
    data = defaultdict(dict)
    for row in source.csv_rows(text, source.HEADER):
        r = source.member(row["market"], int(row["year"]), row["code"], row["industry"],
                          float(row["profit"]), float(row["cash"]), float(row["gap"]),
                          float(row["future"]) if row["future"] else None)
        bucket = data[r["market"], r["year"]]
        code, sector = r["code"], r["industry"]
        if (not re.fullmatch(r"[A-Z0-9.]{1,18}", code) or code in bucket
                or not re.fullmatch(r"[A-Za-z0-9_.-]{1,32}", sector)):
            raise ValueError("Unexpected firm or group")
        bucket[code] = Firm(sector, units(r["profit"]), units(r["cash"]),
                            None if r["future"] is None else units(r["future"]),
                            None if r["future"] is None else r["future"] < 0)
    if data.keys() != {(m,y) for m in source.MARKETS for y in source.YEARS}:
        raise ValueError("Missing markets or years")
    return data


def match(profits, cap):
    """Maximum number, then smallest distance, then earliest edges. No cash or labels."""
    rows = sorted(profits)
    n = len(rows)
    best = [(0,0)] * (n+1)
    link = [False] * n
    for i in range(n-2, -1, -1):
        gap = rows[i+1][0] - rows[i][0]
        count, distance = best[i+2]
        take = count+1, distance-gap
        link[i] = gap <= cap and take >= best[i+1]
        best[i] = take if link[i] else best[i+1]
    pairs = []
    i = 0
    while i < n:
        if link[i]:
            pairs.append((rows[i][1], rows[i+1][1]))
        i += 1 + link[i]
    return pairs


def state(cash, peer):
    """Higher cash wins, loses, ties, or is missing alone, peer alone, both."""
    if cash is None:
        return 5 if peer is None else 3
    if peer is None:
        return 4
    return 0 if cash > peer else 1 if cash < peer else 2


def decisions(cap, left, right):
    if left.profit == right.profit:
        return
    lead = left.cash - right.cash  # left has the lower profit
    if cap != PP:
        if lead >= 5*PP:
            yield "narrow" if cap < PP else "wide"
        return
    if lead <= -5*PP:
        yield "agree"
    if lead > 0:
        yield "any"
    if lead >= 5*PP:
        yield "main"
        yield "positive" if left.profit > 0 else "other"
    if lead >= 10*PP:
        yield "large"


def groups(firms):
    by_sector = defaultdict(list)
    for code, f in firms.items():
        by_sector[f.sector].append((f.profit, code))
    return [g for g in by_sector.values() if len(g) >= 5]


def main_pairs(firms, *, cash_floor=5*PP):
    """Keep the earnings matches fixed even when testing another cash floor."""
    for group in groups(firms):
        for a,b in match(group, PP):
            left, right = firms[a], firms[b]
            if left.profit < right.profit and left.cash - right.cash >= cash_floor:
                yield a,b


def annual(year, firms):
    eligible = groups(firms)
    fixed = {cap:[edge for g in eligible for edge in match(g, cap)] for cap in CAPS}
    rows = {rule:list(EMPTY) for rule in RULES}
    sectors = defaultdict(lambda: list(EMPTY))
    edges, states = [], []
    equal = 0
    for cap, pairs in fixed.items():
        for a,b in pairs:
            left, right = firms[a], firms[b]
            key = f"{cap}|{left.sector}|{a}|{b}"
            edges.append(key)
            if cap == PP and left.profit == right.profit:
                equal += 1
            for rule in decisions(cap, left, right):
                high, low = (right, left) if rule == "agree" else (left, right)
                outcome = state(high.future, low.future)
                rows[rule][outcome] += 1
                states.append(f"{key}|{rule}|{outcome}")
                if rule == "main":
                    sectors[left.sector][outcome] += 1
    public = dict(year=year, eligible=sum(map(len, eligible)),
                  paired=[len(fixed[cap]) for cap in CAPS], equal=equal, **rows)
    private = dict(pairs=signature(edges), states=signature(states), sectors=dict(sectors))
    return public, private


def study(book):
    groups = defaultdict(list)
    for market in source.MARKETS:
        for year in YEARS:
            row, audit = annual(year, book[market,year])
            groups[market].append(dict(row=row, audit=audit))
    return dict(groups)


def summary(counts):
    wins, losses, ties, *missing = counts
    known = wins + losses + ties
    absent = sum(missing)
    total = known + absent
    earned = 50 * (2*wins + ties)
    return (Fraction(earned, known) if known else None,
            Fraction(earned, total) if total else None,
            Fraction(earned + 100*absent, total) if total else None)


def average(vectors):
    cols = zip(*(summary(row) for row in vectors), strict=True)
    return [None if None in col else sum(col)/len(col) for col in cols]


def spread(samples):
    # Do not quietly drop an omission with no usable denominator.
    rows = list(samples)
    return {name:[None if None in col else float(fn(col)) for col in zip(*rows, strict=True)]
            for name,fn in (("min",min), ("max",max))}


def publish(series):
    rows = [entry["row"] for entry in series]
    counts = [row["main"] for row in rows]
    groups = [entry["audit"]["sectors"] for entry in series]
    names = set().union(*groups)
    def without(sector):
        for annual_counts, local in zip(counts, groups, strict=True):
            yield [n-k for n,k in zip(annual_counts, local.get(sector, EMPTY), strict=True)]
    return dict(rows=rows, industries=len(names),
                industry=spread(average(without(s)) for s in names) if names else None,
                year=spread(average(counts[:i]+counts[i+1:]) for i in range(len(rows))))


def release(check, audit, formed):
    verify(check, audit)
    verify(formed, {m:[e["row"]["eligible"] for e in v] for m,v in check.items()})
    return {m:publish(series) for m,series in check.items()}


def calculate(panel, audit):
    pin = json.loads(PROFIT_PAIRS.read_bytes())
    book = read(source.frozen(outside(panel), pin["panel"]))
    return release(study(book), json.loads(outside(audit).read_bytes()), pin["formed"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path, help="Frozen profit-ranks comparison CSV")
    parser.add_argument("audit", type=Path, help="Corresponding private Java profit-pairs JSON")
    args = parser.parse_args()
    try:
        report = calculate(args.panel, args.audit)
    except (ValueError, KeyError, OSError, OverflowError) as error:
        parser.error(f"Cannot verify the paired comparison ({type(error).__name__})")
    print(json.dumps(report, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
