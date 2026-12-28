"""Optional NumPy and pandas check against the ten fixed sales-comparison aggregates."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd


def ranks(df, fields):
    values = df[fields].rank(method="average", pct=True)
    return values - values.groupby(df.industry).transform("mean")


def remove(x, z):
    if not z:
        return x.to_numpy()
    m = np.column_stack(z)
    return x.to_numpy() - m @ np.linalg.lstsq(m, x.to_numpy(), rcond=None)[0]


def rho(x, y, *z):
    return np.corrcoef(remove(x, z), remove(y, z))[0, 1]


def check(source, published):
    raw = pd.read_csv(source, dtype={"industry": str, "symbol": str}, float_precision="round_trip")
    if raw.duplicated(["market", "year", "symbol"]).any() or raw.industry.isna().any():
        raise ValueError("Check issuer keys")
    raw["h"] = (.8*raw.sales1 + .64*raw.sales2)/raw.sales
    raw["i"] = raw.rd/raw.sales
    raw["t"] = (raw.rd + .8*raw.rd1 + .64*raw.rd2)/raw.sales
    raw["a"] = raw.i + .8*(raw.rd1/raw.sales1) + .64*(raw.rd2/raw.sales2)
    raw["y"] = raw.next_sales/raw.sales - 1
    totals = dict(correlations=0, overlaps=0, forecasts=0)
    keys = set()
    for market in ("CN", "US"):
        training = []
        for year, row in zip(range(2020, 2025), published[market], strict=True):
            keys.add((market, year))
            all_rows = raw[(raw.market == market) & (raw.year == year)]
            all_rows = all_rows.groupby("industry").filter(lambda x: len(x) >= 5)
            pairs = all_rows.dropna(subset=["y"]).groupby("industry").filter(lambda x: len(x) >= 5)
            width = len(all_rows)//5
            if (row["year"], row["formed"], row["n"], row["size"]) != (year, len(all_rows), len(pairs), width):
                raise ValueError("Selection differs")
            x = ranks(all_rows, ["i", "t", "a", "h", "ps"])
            p = ranks(pairs, ["i", "t", "a", "h", "y"])
            tests = dict(current=rho(p.t, p.y, p.i), history=rho(p.h, p.y),
                         adjusted=rho(p.h, p.y, p.i), alignment=rho(p.t, p.h, p.i),
                         controlled=rho(p.t, p.y, p.i, p.h), own=rho(p.a, p.y, p.i),
                         own_controlled=rho(p.a, p.y, p.i, p.h))
            if market == "CN":
                tests.update(ps_current=rho(x.t, x.ps, x.i), ps_history=rho(x.h, x.ps, x.i),
                             ps_controlled=rho(x.t, x.ps, x.i, x.h))
            for key, value in tests.items():
                np.testing.assert_allclose(value, row[key], atol=1e-10, rtol=0)
                totals["correlations"] += 1

            def order(field):
                score = remove(field, [x.i])
                return all_rows.symbol.to_numpy()[np.lexsort((all_rows.symbol.to_numpy(), score))]

            actual, reference = order(x.t), order(x.h)
            for sl, name in ((slice(width), "low_overlap"), (slice(-width, None), "high_overlap")):
                if len(set(actual[sl]) & set(reference[sl])) != row[name]:
                    raise ValueError("Different formation sort")
                totals["overlaps"] += 1

            scored = x.loc[pairs.index, ["h", "i", "t", "a"]].copy()
            scored["target"] = p.y
            if year >= 2022:
                train = pd.concat(training[:-1])
                if row["train_n"] != len(train) or row["train_end"] != year-2:
                    raise ValueError("Wrong training window")
                for key, cols in (("history", "h"), ("current", "hi"), ("stock", "hit"), ("own", "hia")):
                    inputs = train[list(cols)].to_numpy()
                    design = np.vstack((inputs, np.sqrt(.001*len(train))*np.eye(len(cols))))
                    beta = np.linalg.lstsq(design, np.r_[train.target, np.zeros(len(cols))], rcond=None)[0]
                    errors = scored.target - scored[list(cols)].to_numpy() @ beta
                    np.testing.assert_allclose(errors.abs().mean(), row["mae_"+key], atol=1e-10, rtol=0)
                    totals["forecasts"] += 1
            training.append(scored)
    if set(zip(raw.market, raw.year)) != keys:
        raise ValueError("Unexpected market or year")
    print(totals)


if __name__ == "__main__":
    module = Path(sys.argv[2]).read_text(encoding="utf8")
    check(Path(sys.argv[1]), json.loads(module.removeprefix("export const salesReview = ").removesuffix(";\n")))
