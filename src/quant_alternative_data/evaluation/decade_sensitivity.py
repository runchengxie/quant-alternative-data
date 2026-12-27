"""Reconcile rank correlations and missing-exit stress from a private decade summary."""
import argparse
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import mean, stdev


def number(value):
    if type(value) not in (float, int) or not isfinite(value):
        raise ValueError("Expected finite metric")
    return value


def diagnostic(panel, field):
    """Equal weight per available year. No imputation into the observed legs."""
    years, ics, spreads, adverse = set(), {}, {}, []
    missing_high = missing_low = 0
    for row in panel:
        year, window = row["year"], row[field]
        if type(year) is not int or year in years:
            raise ValueError("Invalid or duplicate year")
        years.add(year)
        if window is None:
            continue
        if window.get("partial") is not None:
            ic = number(window["partial"])
            if abs(ic) > 1.00000001:
                raise ValueError("Invalid rank correlation")
            ics[year] = ic
        if "leg" not in window and "spread" not in window:
            continue
        n, mh, ml = (window[k] for k in ("leg", "missing_high", "missing_low"))
        if any(type(x) is not int for x in (n, mh, ml)) or not (n > 0 and 0 <= mh <= n and 0 <= ml <= n):
            raise ValueError("Inconsistent leg counts")
        missing_high += mh
        missing_low += ml
        if "spread" not in window and n in (mh, ml):
            continue
        if n in (mh, ml) or "spread" not in window:
            raise ValueError("Inconsistent spread availability")
        high, low = number(window["high"]), number(window["low"])
        spread = high - low
        if not isclose(spread, number(window["spread"]), abs_tol=1e-10):
            raise ValueError("Spread differs from leg means")
        # Unobserved high returns -100%, unobserved low returns +100%.
        stress = ((n - mh)*high - mh - (n - ml)*low - ml)/n
        if "adverse" in window and not isclose(stress - 0.01, number(window["adverse"]), abs_tol=1e-10):
            raise ValueError("Adverse scenario differs from reference")
        spreads[year] = spread
        adverse.append(stress)

    avg = mean(ics.values()) if ics else None
    sigma = stdev(ics.values()) if len(ics) > 1 else None
    # Two legs, each entered and exited once. Use the same windows for both scenarios.
    costs = [dict(one_way_bps=bps, observed=mean(spreads.values()) - 4*bps/10000,
                  adverse=mean(adverse) - 4*bps/10000)
             for bps in (0, 10, 25, 50)] if spreads else []
    return dict(ic_years=sorted(ics), mean_partial_rank_ic=avg, icir=avg/sigma if sigma else None,
                spread_years=sorted(spreads), no_spread_years=sorted(years - spreads.keys()),
                missing_high=missing_high, missing_low=missing_low, costs=costs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summary", type=Path)
    args = parser.parse_args()
    raw = args.summary.read_bytes()
    data = json.loads(raw)
    if data["source"] != sha256(Path(__file__).with_name("decade.py").read_bytes()).hexdigest():
        raise ValueError("Unmatched study revision")
    panels = {key: {term: diagnostic(data[name], term) for term in ("three_month", "twelve_month")}
              for key, name in (("cash", "cash_years"), ("rd", "years"))}
    print(json.dumps(dict(summary_sha256=sha256(raw).hexdigest(), panels=panels), allow_nan=False))


if __name__ == "__main__":
    main()
