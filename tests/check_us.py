"""Independent numerical check on a private Java panel and summary, using SciPy and statsmodels."""
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import rankdata, spearmanr
from statsmodels.regression.linear_model import OLS


def outcomes(rows, year, metric):
    samples = []
    for (cik, y), now in rows.items():
        if y != year or (cik, y+1) not in rows:
            continue
        future = rows[cik, y+1]
        rev = now["revenue"]
        if rev is None or rev <= 0:
            continue
        if metric == "cash":
            if any(r[k] is None for r in (now, future) for k in ("assets", "profit")):
                continue
            if not now["assets"] > 0 or not future["assets"] > 0 or now["ocf"] is None:
                continue
            x = (now["ocf"]-now["profit"])/now["assets"]
            yval = future["profit"]/future["assets"]
            baseline = now["profit"]/now["assets"]
        else:
            history = [rows.get((cik, y-k)) for k in range(3)]
            if not all(r and r["rd"] is not None and r["rd"] >= 0 and (r["revenue"] or 0) > 0 for r in history):
                continue
            if not (future["revenue"] or 0) > 0:
                continue
            x = (now["rd"]+0.8*history[1]["rd"]+0.64*history[2]["rd"])/rev
            yval = future["revenue"]/rev-1
            baseline = now["rd"]/rev
        samples.append((now["sector"], x, yval, baseline))
    frequency = Counter(s[0] for s in samples)
    sample = [r for r in samples if frequency[r[0]] >= 5]
    if len(sample) < 30:
        return len(sample), None
    # An explicit matrix of sector indicators, no intercept. Different projection from the research code.
    groups = [r[0] for r in sample]
    x, y, z = rankdata([r[1:] for r in sample], axis=0).T
    controls = np.column_stack([z, *[[int(g == k) for g in groups] for k in sorted(set(groups))]])
    a, b = (OLS(v, controls).fit().resid for v in (x,y))
    return len(sample), (spearmanr(x,y).statistic, np.corrcoef(a,b)[0,1])


def verify(panel, summary):
    data = json.loads(summary.read_bytes())
    with panel.open(encoding="utf-8", newline="") as f:
        records = list(csv.DictReader(f))
    checks = 0
    issuers = {}
    for row in records:
        if row["audit"] == "verified" and row["accession"]:
            issuers.setdefault(row["accession"], set()).add(row["cik"])
    joint = set().union(*(ids for ids in issuers.values() if len(ids)>1))
    for name in ("as_filed", "with_review", "without_joint"):
        rows = {(r["cik"], int(r["year"])): {"sector":r["sic"][:2]} | {
                    k: float(r[k]) if r[k] else None for k in ("profit","assets","revenue","rd","ocf")}
                for r in records if r["status"]=="original" and (name=="with_review" or r["audit"]=="verified")
                and (name != "without_joint" or r["cik"] not in joint)}
        for annual in data[name]["years"]:
            for metric in ("cash", "rd"):
                count, result = outcomes(rows,annual["year"],metric)
                numbers = annual[metric]
                if count != numbers["comparable"] or (result is None) != (numbers.get("partial") is None):
                    raise ValueError("Different memberships or missing estimate")
                if result is not None:
                    np.testing.assert_allclose([numbers["raw"],numbers["partial"]],result,atol=1e-10,rtol=0)
                    checks += 1
    print("Checked correlation pairs",checks)


if __name__ == "__main__":
    verify(*map(Path,sys.argv[1:]))
