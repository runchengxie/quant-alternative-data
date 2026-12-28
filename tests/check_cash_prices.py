"""Offline second calculation of the private price checks using pandas and NumPy."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from tests.check_cash_forecast import LABELS, MODELS, TRIO, scaled, significant_groups

CONTROLS = ["size", "sales_yield", "margin", "growth", "momentum"]
HORIZONS = ["twelve_month", "three_month"]
KEYS = ["year", "model", "horizon"]
COUNTS = {"width", "near_ties", "prior_width", "prior_low", "prior_high", "total_low", "total_high",
          "train_end", "train_n", "formed", "no_outcome_low", "no_outcome_high",
          "missing_low", "missing_high", "industries", "support"}


def checked(path, digest):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise ValueError("Expected frozen input: "+path.name)
    return path


def sample(path, directory):
    records = pd.read_csv(path, dtype=str, keep_default_na=False)
    mainland = records.loc[records.market == "CN"].copy()
    for field in ("ocf","profit","assets",*TRIO,"next_ocf","next_assets"):
        mainland[field] = pd.array([int(x) if x else None for x in mainland[field]], dtype="Int64")
    for field in HORIZONS:
        mainland[field] = np.array([float(x) if x else np.nan for x in mainland[field]])
    for year in range(2016, 2025):
        rows = mainland.loc[mainland.year == str(year)].set_index(["industry","symbol"])
        with (directory/f"cash-{year}.jsonl").open() as f:
            controls = pd.DataFrame([json.loads(line) for line in f]).set_index(["industry","symbol"])
        if (not rows.index.is_unique or not controls.index.is_unique
                or not rows.index.sort_values().equals(controls.index.sort_values())):
            raise ValueError("Different market cohorts")
        controls = controls.loc[rows.index]
        for key in HORIZONS:
            if not np.array_equal(rows[key].to_numpy(), controls[key].astype(float).to_numpy(), equal_nan=True):
                raise ValueError("Different price changes")
        joined = rows.join(controls[CONTROLS],validate="one_to_one").reset_index()
        known = joined.loc[joined.stage == "reported"].dropna(subset=TRIO)
        formed = significant_groups(known).set_index(["industry","symbol"])
        paired = significant_groups(formed.dropna(subset=["next_ocf","next_assets"]))
        amounts = formed.assign(total=formed[TRIO].sum(axis=1))[LABELS].astype(float)
        ranks = scaled(amounts.div(formed.assets.astype(float), axis=0))
        target = scaled((paired.next_ocf/paired.next_assets).astype(float).to_frame("outcome"))
        yield year, formed, ranks, target


def fit(history, ranks):
    # Solve the penalized regressions on prior labels only. Do not reuse the Java QR.
    fitted = {}
    for model, idx in MODELS.items():
        u,s,vt = np.linalg.svd(history[:,idx], full_matrices=False)
        beta = vt.T @ ((u.T @ history[:,-1])*s/(s*s+.001*len(history)))
        if model == "total":
            weight = beta[2]
        fitted[model] = ranks.to_numpy()[:,idx]@beta
    return fitted, weight


def select(data, field):
    ordered = data.reset_index().sort_values([field, "symbol"])
    width = len(data)//5
    score = ordered[field].to_numpy()
    if width < 6 or score[-width]-score[width-1] <= 1e-8:
        raise ValueError("Insufficient separation")
    ties = np.count_nonzero(np.diff(score)[[width-1,-width-1]] < 1e-12)
    return ordered.iloc[:width], ordered.iloc[-width:], ties


def market(low, high, key):
    a, b = low[key], high[key]
    gross = b.mean()-a.mean()
    observed = pd.concat([side.groupby("industry")[key].agg(["mean", "count"]).add_prefix(prefix)
                          for side,prefix in ((low,"a"), (high,"b"))],axis=1,join="inner").dropna()
    weights = observed[["acount","bcount"]].min(axis=1)
    matched = np.average(observed.bmean-observed.amean,weights=weights) if len(weights) else np.nan
    return dict(missing_low=a.isna().sum(),missing_high=b.isna().sum(),gross=gross,
                after_cost=gross-.01,adverse=b.fillna(-1).mean()-a.fillna(1).mean()-.01,
                industries=len(observed),support=weights.sum(),within_gross=matched)


def rows(path, directory):
    prior, archive = {}, {}
    for year, formed, ranks, y in sample(path,directory):
        past = [t for t in archive if t < year-1]
        if year>=2019:
            if len(past)<2:
                raise ValueError("Incomplete history")
            train = pd.concat([archive[t] for t in past]).to_numpy()
            fitted, weight = fit(train,ranks)
            data = ranks[["total","ocf","profit"]].rename(columns={"total":"sum"})
            data = data.join(scaled(formed[CONTROLS])).join(formed[HORIZONS])
            data["surprise"] = y.outcome.reindex(data.index)-fitted["base"]
            data["raw"] = fitted["total"]-fitted["base"]
            data["details"] = fitted["split"]-fitted["base"]
            controls = data[["ocf","profit",*CONTROLS]].assign(intercept=1).to_numpy()
            beta,_,rank,_ = np.linalg.lstsq(controls,data.raw.to_numpy(),rcond=None)
            if rank!=controls.shape[1]:
                raise ValueError("Collinear control variables")
            data["adjusted"] = data.raw-controls@beta
            full = select(data, "raw")
            for model,field in (("total","raw"),("split","details"),("adjusted","adjusted")):
                low, high, ties = select(data,field)
                previous = prior.get(model)
                result = dict(year=year,model=model,formed=len(data),train_n=len(train),train_end=max(past),
                              sum_beta=weight,width=len(low),near_ties=ties,
                              prior_width=len(previous[0]) if previous else None)
                for i,(side,name) in enumerate(((low,"low"),(high,"high"))):
                    ids = set(side.symbol)
                    result["prior_"+name] = len(ids & previous[i]) if previous else None
                    result["total_"+name] = len(ids & set(full[i].symbol))
                    result["no_outcome_"+name] = side.surprise.isna().sum()
                prior[model] = set(low.symbol),set(high.symbol)
                forecast = "details" if model=="split" else "raw"
                for k,source in (("selection_gap",field),("forecast_gap",forecast),("surprise_gap","surprise")):
                    result[k] = high[source].mean()-low[source].mean()
                for k in ("sum","profit","ocf",*CONTROLS):
                    result[k] = high[k].mean()-low[k].mean()
                for key in HORIZONS:
                    yield dict(**result,horizon=key,**market(low,high,key))
        if len(y)>=30:
            archive[year] = ranks.loc[y.index].join(y)


def equal(field, observed, expected):
    if pd.isna(expected):
        return observed is None or observed==""
    if field in COUNTS:
        return str(observed) == str(int(expected))
    return observed is not None and observed!="" and math.isclose(
        float(observed),float(expected),rel_tol=0,abs_tol=1e-9)


def compare(expected, stream, earlier):
    reader = csv.DictReader(stream,strict=True)
    if not expected or sorted(reader.fieldnames or [])!=sorted(expected[0]):
        raise ValueError("Unexpected private audit columns")
    ledger = {int(r["year"]):r["check"] for r in earlier}
    if len(ledger)!=len(earlier) or sorted(ledger)!=list(range(2019,2025)):
        raise ValueError("Different years in the earlier stress check")
    count = 0
    for actual, wanted in zip(reader,expected,strict=True):
        if None in actual or None in actual.values():
            raise ValueError("Invalid row length")
        if any(actual[k]!=str(wanted[k]) for k in KEYS):
            raise ValueError("Different comparison or order")
        for k in wanted.keys()-set(KEYS):
            if not equal(k,actual[k],wanted[k]):
                raise ValueError(f"Private price checks differ for {wanted['year']} {wanted['model']} {k}")
        if wanted["model"]=="split":
            old = ledger[wanted["year"]]
            prior = old[wanted["horizon"]]
            if set(prior)!={"missing_high","missing_low","after_cost","adverse"}:
                raise ValueError("Unexpected earlier fields")
            if old["width"]!=wanted["width"] or any(not equal(k,v,wanted[k]) for k,v in prior.items()):
                raise ValueError("The original split diagnostic changed")
        count += 1
    if count!=36:
        raise ValueError("Expected six years and two horizons for three comparisons")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("accounts","cohorts","audit","previous"):
        parser.add_argument(field,type=Path)
    args = parser.parse_args()
    manifest = Path(__file__).resolve().parents[1]/"artifacts/studies/cash-fingerprints.json"
    digests = json.loads(manifest.read_bytes())
    checked(args.accounts,digests["accounts.csv"])
    for year in range(2016,2025):
        name = f"cash-{year}.jsonl"
        checked(args.cohorts/name,digests[name])
    earlier = json.loads(checked(args.previous,digests["price-check.json"]).read_bytes())
    with args.audit.open(newline="") as f:
        compare(list(rows(args.accounts,args.cohorts)),f,earlier)
    print("Verified 36 annual comparisons and the earlier split checks.")


if __name__=="__main__":
    main()
