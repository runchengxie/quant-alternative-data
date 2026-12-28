"""Compare R&D expense and subsequent sales in separate, retrospective markets."""
from __future__ import annotations

import csv
import json
from math import isclose, isfinite
from statistics import mean, median

from . import decade
from .decade import correlation, ranks, residuals, restrict

YEARS = range(2020, 2025)
MAIN = ("intensity",)
STAGES = ("single", "raw", "industry", "current", "own", "trend")
COLUMNS = ("market", "year", "symbol", "industry", "rd", "rd1", "rd2",
           "sales", "sales1", "sales2", "next_sales", "ps")


def features(symbol, industry, reports, following):
    """Eligibility depends on three completed years only. A missing future stays in formation."""
    if not industry or len(reports) != 3 or any(
        not r or not decade.positive(r[0]) or r[1] is None or not isfinite(r[1]) or r[1] < 0
        for r in reports
    ):
        return None
    (sales, rd), (s1, d1), (s2, d2) = reports
    future = following if decade.positive(following) else None
    return dict(symbol=symbol, industry=industry, rd=rd, rd1=d1, rd2=d2, sales=sales,
                sales1=s1, sales2=s2, next_sales=future,
                stock=(rd + .8*d1 + .64*d2)/sales, intensity=rd/sales,
                own=rd/sales + .8*(d1/s1) + .64*(d2/s2), growth=sales/s1-1,
                sales_next=future/sales-1 if future is not None else None)


def corr(rows, x, y, controls=None):
    if len(rows) < 30:
        return None

    def column(field):
        return (ranks([r[field] for r in rows]) if controls is None
                else residuals(rows, field, controls))

    a, b = column(x), column(y)
    if controls is not None and min(max(map(abs, a)), max(map(abs, b))) < 1e-8:
        return None
    return correlation(a, b)


def legs(rows, controls, signal="stock"):
    """Sort before observing outcomes. ID breaks a tie within a nonconstant score."""
    width = len(rows)//5
    if width < 6:
        return None
    scores = sorted(zip(residuals(rows, signal, controls), rows),
                    key=lambda s: (s[0], s[1]["symbol"]))
    if scores[-width][0]-scores[width-1][0] <= 1e-8:
        return None
    return [[row for _, row in group] for group in (scores[:width], scores[-width:])]


def groups(rows):
    sides = legs(rows, MAIN)
    if sides is None:
        return None
    result = dict(size=len(sides[0]))
    for name, group in zip(("low", "high"), sides, strict=True):
        observed = [r["sales_next"] for r in group if r["sales_next"] is not None]
        result[name] = median(observed) if observed else None
        result[name+"_missing"] = len(group)-len(observed)
    return result


def growth(rows):
    if len({r["symbol"] for r in rows}) != len(rows):
        raise ValueError("Duplicate formation")
    if any(isinstance(v, float) and not isfinite(v) for r in rows for v in r.values()):
        raise ValueError("Non-finite observation")
    formed = restrict(rows)
    paired = restrict([r for r in formed if r["sales_next"] is not None])
    values = [corr(paired, x, "sales_next", z) for x, z in (
        ("intensity", None), ("stock", None), ("stock", ()), ("stock", MAIN),
        ("own", MAIN), ("own", (*MAIN, "growth")),
    )]
    return formed, paired, dict(formed=len(formed), n=len(paired),
                                **dict(zip(STAGES, values, strict=True)), groups=groups(formed))


def mainland(formed, paired):
    """Compare prices paid at formation on all entrants. No conditioning on future sales."""
    return dict(full=corr(paired, "stock", "sales_next", decade.CONTROLS),
                valuation=dict(single=corr(formed, "intensity", "ps", ()),
                               industry=corr(formed, "stock", "ps", ()),
                               current=corr(formed, "stock", "ps", MAIN)))


def diagnostic(rows, controls, horizon):
    """Private only. Missing quotes cost opposite legs 100% each in the stress scenario."""
    sides = legs(rows, controls)
    if sides is None:
        return None
    low, high = ([r[horizon] for r in group if r[horizon] is not None] for group in sides)
    size = len(sides[0])
    missing_low, missing_high = size-len(low), size-len(high)
    spread = mean(high)-mean(low) if low and high else None
    charge = 4*.0025
    return dict(size=size, missing_low=missing_low, missing_high=missing_high,
                spread=spread, stress=None if spread is None else spread-charge,
                adverse=((sum(high)-missing_high)-(sum(low)+missing_low))/size-charge)


def overview(annual):
    def across(key):
        values = [a[key] for a in annual if a[key] is not None]
        return mean(values) if len(values) == len(YEARS) else None

    estimates = [r["current"] for r in annual if r["current"] is not None]
    omit = [mean(estimates[:i]+estimates[i+1:]) for i in range(len(estimates))
            if len(estimates) == len(YEARS)]
    return dict(n=sum(r["n"] for r in annual), formed=sum(r["formed"] for r in annual),
                **{key: across(key) for key in STAGES},
                positive=sum(r>0 for r in estimates), negative=sum(r<0 for r in estimates),
                leave_one_out=[min(omit), max(omit)] if omit else None)


def compare(windows, path, price_path):
    """Keep a separate private audit of raw components and two price checks."""
    prices = []
    public = {}
    with path.open("x", newline="") as f:
        writer = csv.DictWriter(f, COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for market, years in windows.items():
            if sorted(years) != list(YEARS):
                raise ValueError("Expected the full common window")
            annual = []
            for year in YEARS:
                formed, paired, result = growth(years[year])
                for row in formed:
                    writer.writerow(dict(row, market=market, year=year))
                if market == "CN":
                    result.update(mainland(formed, paired))
                    for window in ("three_month", "twelve_month"):
                        old = diagnostic(formed, decade.CONTROLS, window)
                        prior = decade.evaluate(formed, window)
                        check = ("spread", "stress", "adverse", "missing_low", "missing_high")
                        if not old or any(prior.get(k) != old[k] for k in check):
                            raise ValueError("Original price check changed")
                        prices.append(dict(year=year, window=window, original=old,
                                           common=diagnostic(formed, MAIN, window)))
                annual.append(dict(year=year, **result))
            public[market] = dict(annual=annual, summary=overview(annual))
    with price_path.open("x") as f:
        json.dump(prices, f, indent=2, allow_nan=False)
    return public


def verify(rows, public):
    """Cross-check the separate JVM implementation before producing any Pages output."""
    expected = {(m, r["year"]): r for m, panel in public.items() for r in panel["annual"]}
    for row in rows:
        key = (row["market"], int(row["year"]))
        if key not in expected:
            raise ValueError("Unexpected or repeated audit row")
        original = expected.pop(key)
        flat = {k: original[k] for k in ("n", "formed", *STAGES)}
        for k in ("single", "industry", "current"):
            flat["ps_"+k] = original.get("valuation", {}).get(k)
        for k in ("size", "low", "high", "low_missing", "high_missing"):
            flat[k] = (original["groups"] or {}).get(k)
        if set(row) != {"market", "year", *flat}:
            raise ValueError("Unexpected audit columns")
        for k, value in flat.items():
            if value is None:
                same = row[k] == ""
            else:
                same = row[k] and isclose(value, float(row[k]), rel_tol=0, abs_tol=1e-10)
            if not same:
                raise ValueError(f"Independent check differs at {key}/{k}")
    if expected:
        raise ValueError("Missing audit windows")
