"""Optional offline numerical reference. Run on a private decade output folder."""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import rankdata, spearmanr
from statsmodels.regression.linear_model import OLS


def within(rows, fields):
    _, groups = np.unique([r["industry"] for r in rows], return_inverse=True)
    x = rankdata([[r[k] for k in fields] for r in rows], axis=0) / len(rows)
    for g in np.unique(groups):
        x[groups == g] -= x[groups == g].mean(axis=0)
    return x


def check(root):
    data = json.loads((root/"summary.json").read_bytes())
    checks = forecasts = 0
    for prefix, key, target, baseline, signal in (
        ("rd", "years", "sales_next", "intensity", "stock"),
        ("cash", "cash_years", "roa_next", "roa", "quality"),
    ):
        history = []
        inputs = ["size", "sales_yield", "margin", "growth", "momentum", baseline, signal]
        for annual in data[key]:
            rows = [json.loads(line) for line in (root/f"{prefix}-{annual['year']}.jsonl").read_text().splitlines()]
            if len(rows) != annual["cohort"]:
                raise ValueError("Cohort mismatch")
            for field in (target, "three_month", "twelve_month"):
                valid = [r for r in rows if r[field] is not None]
                groups = Counter(r["industry"] for r in valid)
                sample = [r for r in valid if groups[r["industry"]] >= 5]
                if len(sample) < 30:
                    if (annual[field] or {}).get("partial") is not None:
                        raise ValueError("Unexpected estimate")
                    continue
                x = within(sample, inputs+[field])
                controls = x[:, :-2]
                residuals = [OLS(col, controls, hasconst=False).fit().resid for col in x[:, -2:].T]
                partial = np.corrcoef(*residuals)[0, 1]
                raw = spearmanr([r[signal] for r in sample], [r[field] for r in sample]).statistic
                np.testing.assert_allclose([partial, raw], [annual[field]["partial"], annual[field]["raw"]],
                                           atol=1e-10, rtol=0)
                checks += 1
            observed = [r[target] is not None for r in rows]
            if sum(observed) < 30:
                continue
            x = within(rows, inputs)[observed]
            y = within([r for r in rows if r[target] is not None], [target]).ravel()
            if len(history) >= 3:
                train = np.vstack(history)
                for width, name in ((6, "base"), (7, "augmented")):
                    # Independent SVD solve, augmenting the design with penalty rows.
                    design = np.vstack((train[:, :width], np.eye(width)*np.sqrt(.001*len(train))))
                    beta = np.linalg.lstsq(design, np.r_[train[:, -1], np.zeros(width)], rcond=None)[0]
                    mae = np.abs(y-x[:, :width] @ beta).mean()
                    np.testing.assert_allclose(mae, annual["forward"][name], atol=1e-10, rtol=0)
                forecasts += 1
            history.append(np.column_stack([x, y]))
    print("Correlation pairs:", checks, "Forward comparisons:", forecasts)


if __name__ == "__main__":
    check(Path(sys.argv[1]))
