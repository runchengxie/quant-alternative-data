"""Compare annual Korean cash and earnings ranks on a fixed, retrospective snapshot."""
import argparse
import csv
from hashlib import sha256
import json
from math import fsum, isfinite
import os
from pathlib import Path
from statistics import mean

from src.quant_alternative_data.evaluation import decade, international, kr_dart
from src.quant_alternative_data.paths import KOREA_CASH
from src.quant_alternative_data.storage import git_marker

FIELDS = ("baseline", "signal", "cash")
AMOUNTS = ("assets", "profit", "cash", "prior_assets", "prior_profit", "prior_cash")
GROUPS = ("same", "different", "missing")
HASHES = ("formed_hash", "scored_hash", "strata_hash")
RULES = ("name", "code")


def usable(row):
    return row.status in ("ok", "no_cash")


def formation(rows):
    eligible = []
    for code, a in sorted(rows.items()):
        if a.status == "ok":
            eligible.append(dict(code=code, industry=a.sector, baseline=a.profit/a.assets,
                                 signal=(a.cash-a.profit)/a.assets, cash=a.cash/a.assets))
    cohort = decade.restrict(eligible)
    for key in FIELDS:
        for row, grade in zip(cohort, decade.transform(cohort, key), strict=True):
            row.setdefault("x", {})[key] = grade
    return cohort


def comparison(original, later):
    amounts = (later.prior_assets, later.prior_profit, later.prior_cash)
    if None in amounts:
        return "missing"
    return "same" if amounts == (original.assets, original.profit, original.cash) else "different"


def signature(keys):
    return sha256("".join(key+"\n" for key in sorted(keys)).encode("ascii")).hexdigest()


def estimate(history, fields):
    weights = decade.fit(history, fields)
    return lambda x: fsum(weight*x[k] for k, weight in weights.items())


def forecast(training, cohort, labels, strata, delay):
    """Rank current issuers once. Labels affect evaluation only, never predictors."""
    if len(training) < 3 or not labels:
        return {}
    history = [pair for _, pairs in training for pair in pairs]
    prefix = "late_" if delay else ""
    metrics = dict(last=training[-1][0], years=len(training), train=len(history))
    base = estimate(history, ("baseline",))
    cash = estimate(history, ("baseline", "signal"))
    direct = estimate(history, ("baseline", "cash"))
    errors, augmented, simple, uncertainty = [], [], [], []
    direct_width, gap_width = [], []
    by = {group: [] for group in GROUPS}
    for row in cohort:
        code, x = row["code"], row["x"]
        a, b, c = base(x), cash(x), direct(x)
        if code not in labels:
            uncertainty.append(abs(a-b))
            direct_width.append(abs(a-c))
            gap_width.append(abs(b-c))
            continue
        y = labels[code]
        errors.append(abs(y-a))
        augmented.append(abs(y-b))
        simple.append(abs(y-c))
        by[strata[code]].append(errors[-1]-augmented[-1])
    delta = fsum(errors)-fsum(augmented)
    metrics.update(base=100*mean(errors), extra=100*mean(augmented),
                   direct=100*mean(simple), gain=100*delta/len(labels))
    if not delay:
        # With fixed predictions the unknown error difference is at most |a-b|.
        spread = fsum(uncertainty)
        metrics.update(lower=100*(delta-spread)/len(cohort), upper=100*(delta+spread)/len(cohort))
        # Exploratory follow-up after inspecting direct cash. Leave the original pair intact.
        for label, other, widths in (("flow",errors,direct_width), ("versus",augmented,gap_width)):
            improvement = fsum(other)-fsum(simple)
            metrics[label+"_gain"] = 100*improvement/len(labels)
            metrics[label+"_lower"] = 100*(improvement-fsum(widths))/len(cohort)
            metrics[label+"_upper"] = 100*(improvement+fsum(widths))/len(cohort)
        for group, gains in by.items():
            metrics[group+"_gain"] = 100*mean(gains) if gains else None
    return {prefix+k: v for k,v in metrics.items()}


def annual_scores(annual, rule):
    if rule not in RULES:
        raise ValueError("Undeclared match rule")
    batches, scores = [], []
    for year in sorted(annual)[:-1]:
        current, following = annual[year], annual[year+1]
        cohort = formation(current)
        matched, missing, renamed = [], 0, 0
        for row in cohort:
            code = row["code"]
            later = following.get(code)
            if later is None or not usable(later):
                missing += 1
                continue
            if current[code].name != later.name:
                renamed += 1
                if rule == "name":
                    continue
            matched.append(dict(row, future=later.profit/later.assets))
        measured = international.measure(matched)
        scored = decade.restrict(matched)
        if len(scored) != measured["comparable"]:
            raise ValueError("Inconsistent peer groups")
        if len(scored) < 30:
            scored = []
        labels = {r["code"]: grade for r, grade in zip(scored, decade.transform(scored, "future"), strict=True)}
        strata = {code: comparison(current[code], following[code]) for code in labels}
        counts = {key: sum(v==key for v in strata.values()) for key in GROUPS}
        result = dict(rule=rule, year=year, formed=len(cohort), missing_outcome=missing,
                      renamed=renamed, scored=len(labels), **measured, **counts,
                      formed_hash=signature(r["code"] for r in cohort), scored_hash=signature(labels),
                      strata_hash=signature(k+"="+v for k,v in strata.items()))
        for delay in (False, True):
            training = [batch for batch in batches if batch[0] < year-int(delay)]
            result.update(forecast(training, cohort, labels, strata, delay))
        scores.append(result)
        if labels:
            batches.append((year, [(row["x"], labels[row["code"]]) for row in scored]))
    return scores


def write_panel(annual, target):
    writer = csv.writer(target, lineterminator="\n")
    writer.writerow(["code", "year", "name", "sector", *AMOUNTS])
    for year, rows in sorted(annual.items()):
        for code, row in sorted(rows.items()):
            if usable(row):
                writer.writerow([code, year, row.name, row.sector, *(getattr(row,f) for f in AMOUNTS)])


def check(audit, expected):
    """Require identical memberships, period counts, nulls and unrounded statistics."""
    reader = csv.DictReader(audit)
    fields = reader.fieldnames
    union = set().union(*(set(r) for r in expected))
    if not fields or len(set(fields)) != len(fields) or set(fields)!=union:
        raise ValueError("Unexpected comparison header")
    for test, actual in zip(expected, reader, strict=True):
        if None in actual or None in actual.values():
            raise ValueError("Ragged comparison")
        for key in fields:
            want, observed = test.get(key), actual[key]
            if type(want) == float:
                got = float(observed)
                valid = isfinite(got) and isfinite(want) and abs(got-want)<=1e-9
            else:
                valid = ("" if want is None else str(want)) == observed
            if not valid:
                raise ValueError(f"Mismatch at {test['rule']} {test['year']} {key}")


def overview(rows, field):
    observed = [row[field] for row in rows if row.get(field) is not None]
    result = dict(n=len(observed), positive=sum(x>0 for x in observed))
    if observed:
        result["mean"] = mean(observed)
    if len(observed)>1:
        leave_one = [(fsum(observed)-x)/(len(observed)-1) for x in observed]
        result.update(low=min(leave_one), high=max(leave_one))
    return result


def verified(annual, coverage, audit):
    scores = {rule: annual_scores(annual, rule) for rule in RULES}
    check(audit, [r for rows in scores.values() for r in rows])
    def public(rows):
        fields = ("raw","partial","base","extra","direct","gain","late_gain","lower","upper",
                  "flow_gain","flow_lower","flow_upper","versus_gain","versus_lower","versus_upper")
        data = [{k:v for k,v in row.items() if k not in (*HASHES,"rule")} for row in rows]
        return dict(years=data, metrics={key:overview(rows,key) for key in fields})
    return dict(coverage=coverage, **{k:public(v) for k,v in scores.items()})


def outside(path):
    if path.absolute()!=path.resolve() or any(git_marker(p) for p in (path,*path.parents)):
        raise ValueError("Use a canonical path outside any checkout")
    return path.resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Directory containing annual ZIPs and receipts")
    parser.add_argument("manifest", type=Path, help="Frozen filename-to-receipt hash map")
    parser.add_argument("new", type=Path, help="New private panel CSV or, with --audit, verified aggregate JSON")
    parser.add_argument("--audit", type=Path, help="Java kr-cash summary for this exact panel")
    args = parser.parse_args()
    dest = outside(args.new)
    if dest.exists():
        raise FileExistsError(dest)
    proof = json.loads(KOREA_CASH.read_bytes())
    annual, coverage, _ = kr_dart.extract(outside(args.archive), outside(args.manifest), proof["inputs"])
    if args.audit:
        with outside(args.audit).open(encoding="ascii", newline="") as file:
            summary = json.dumps(verified(annual, coverage, file), allow_nan=False, indent=2)
    with open(dest, "x", newline="", encoding="ascii",
              opener=lambda path, flags: os.open(path, flags, 0o600)) as output:
        if args.audit:
            print(summary, file=output)
        else:
            write_panel(annual, output)


if __name__ == "__main__":
    main()
