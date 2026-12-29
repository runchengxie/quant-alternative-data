"""Optional independent check. Run on the same private accounts.csv with pandas and NumPy."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

COLUMNS = "market,year,universe,dated,reported,inventory,receivables,payables,all_three,complete,formed,observed,paired,train_end,train_years,train_n,base,total,split".split(",")
TRIO = ["inventory","receivables","payables"]
LABELS = ["ocf","profit","total",*TRIO]
# Positions in the independent design matrix.
MODELS = {"base":[0,1], "total":[0,1,2], "split":[0,1,3,4,5]}


def significant_groups(frame):
    return frame[frame.groupby("industry")["ocf"].transform("size")>=5]


def scaled(frame):
    grades = frame.rank(pct=True)
    return grades-grades.groupby(frame.index.get_level_values("industry")).transform("mean")


def check_prices(formed, score, year):
    n = len(formed)//5
    ordered = formed.reset_index().assign(score=score).sort_values(["score","symbol"])
    if n < 6 or ordered.iloc[-n].score - ordered.iloc[n-1].score <= 1e-8:
        return dict(year=year,check=None)
    result = {"width":n}
    for key in ("three_month","twelve_month"):
        low, high = ordered[key].iloc[:n], ordered[key].iloc[-n:]
        cost = .01
        value = high.mean()-low.mean()-cost
        result[key] = {"missing_low":int(low.isna().sum()),"missing_high":int(high.isna().sum()),
                       "after_cost":float(value) if pd.notna(value) else None,
                       "adverse":float(high.fillna(-1).mean()-low.fillna(1).mean()-cost)}
    return dict(year=year,check=result)


def calculate(path, *, frequencies=None):
    records = pd.read_csv(path, dtype=str, keep_default_na=False)
    for field in ("ocf","profit","assets",*TRIO,"next_ocf","next_assets"):
        records[field] = pd.array([int(x) if x else None for x in records[field]],dtype="Int64")
    for field in ("three_month","twelve_month"):
        records[field] = pd.to_numeric(records[field].replace("",np.nan))
    us = records[records.market=="US"]
    data = {"CN":records[records.market=="CN"],"US":us,"US_distinct":us[us.shared=="0"]}
    output, stress = [], []
    for name, sample in data.items():
        archive = {}
        scored = Counter()
        for y, cohort in sample.groupby("year",sort=True):
            year = int(y)
            known = cohort.dropna(subset=TRIO)
            basis = known[known.stage=="reported"]
            formed = significant_groups(basis).set_index(["industry","symbol"])
            observed = formed.dropna(subset=["next_ocf","next_assets"])
            paired = significant_groups(observed)
            past = [t for t in archive if t < year-1]
            record = dict(market=name,year=year,universe=len(cohort),dated=(cohort.stage!="undated").sum(),
                          reported=(cohort.stage=="reported").sum(),**cohort[TRIO].count().to_dict(),
                          all_three=len(known),complete=len(basis),formed=len(formed),observed=len(observed),
                          paired=len(paired),train_end=max(past,default=None),train_years=len(past),
                          train_n=sum(len(archive[t]) for t in past))
            if len(paired)>=30:
                total = formed[TRIO].sum(axis=1)
                features = formed.assign(total=total)[LABELS].astype(float)
                X = scaled(features.div(formed.assets.astype(float),axis=0))
                target = (paired.next_ocf/paired.next_assets).astype(float)
                Y = scaled(target.to_frame(name="outcome"))
                if len(past)>=2:
                    scored.update(paired.index.get_level_values("symbol"))
                    train = pd.concat([archive[t] for t in past]).to_numpy()
                    design = X.loc[paired.index].to_numpy()
                    fitted = {}
                    for model, idx in MODELS.items():
                        # Solve the penalised design by SVD, without the project rank or fitting code.
                        u,s,vt = np.linalg.svd(train[:,idx], full_matrices=False)
                        beta = vt.T @ ((u.T @ train[:,-1])*s/(s*s+.001*len(train)))
                        record[model] = np.abs(Y.outcome.to_numpy()-design[:,idx]@beta).mean()
                        fitted[model] = X.to_numpy()[:,idx]@beta
                    if name=="CN":
                        stress.append(check_prices(formed,fitted["split"]-fitted["base"],year))
                archive[year] = X.loc[paired.index].join(Y)
            output.append(record)
        if frequencies is not None and scored:
            frequencies[name] = dict(issuers=len(scored), pairs=scored.total(),
                                     years_per_issuer=dict(sorted(Counter(scored.values()).items())))
    return output, stress


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accounts",type=Path)
    parser.add_argument("--stress",type=Path,help="Compare against the private price check")
    parser.add_argument("--issuers",action="store_true",help="Print counts by number of scored years instead of errors")
    args = parser.parse_args()
    frequencies = {}
    rows, sensitivity = calculate(args.accounts, frequencies=frequencies)
    if args.stress:
        observed = json.loads(args.stress.read_bytes())
        for a,b in zip(observed,sensitivity,strict=True):
            if a["year"]!=b["year"] or (a["check"] is None)!=(b["check"] is None):
                raise ValueError("Different test years")
            if a["check"] is None:
                continue
            if a["check"]["width"]!=b["check"]["width"]:
                raise ValueError("Different leg size")
            for horizon in ("three_month","twelve_month"):
                left, right = a["check"][horizon], b["check"][horizon]
                for key,val in right.items():
                    if not (left[key]==val or (val is not None and left[key] is not None and
                                               np.isclose(left[key],val,atol=1e-12,rtol=0))):
                        raise ValueError("Different cost or missing-exit result")
    if args.issuers:
        print(json.dumps(frequencies))
        return
    writer = csv.DictWriter(sys.stdout,COLUMNS)
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
