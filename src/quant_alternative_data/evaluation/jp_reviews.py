"""Priority for checking March EDINET filings. All inputs are fixed, local snapshots."""

import argparse
import json
from collections import Counter, defaultdict
from datetime import date, timedelta
from fractions import Fraction
from hashlib import sha256
from io import StringIO
from math import fsum
from pathlib import Path

from ..paths import JAPAN_LEDGER, JAPAN_REVIEWS
from . import jp_ledger
from .audit_values import canonical, signature, verify

TRAIN = range(2018, 2026)
TEST = range(2021, 2026)
MODELS = {"constant": (), "shift": (1,), "history": (0,), "both": (0, 1), "week": (0, 2)}


def cause(book):
    counters = Counter()
    affected = set()
    for versions in book.amendments.values():
        parents = book.originals.get(versions[0].parent, [])
        if len(set(versions)) <= 1 and len(set(parents)) <= 1:
            continue
        affected.update(v.parent for v in versions)
        counters["links"] += 1
        counters["possible"] += int(any(v.parent in book.selected for v in versions))
        counters["amendment_changed"] += int(len(set(versions)) != 1)
        counters["original_changed"] += int(len(set(parents)) > 1)
        starts = {v.start for v in parents}
        counters["multiple_start"] += int(len(starts) > 1)
        counters["null_start"] += int(None in starts)
        counters["distinct_dates"] += int(len(starts - {None}) > 1)
        fields = ("doc", "issuer", "code", "filed", "end", "parent", "minute")
        counters["other"] += int(any(len({getattr(e, a) for e in parents}) > 1 for a in fields))
    return {**counters, "parents": len(affected)}


def cohorts(records):
    """Cut at June 30, then use the following July–June for first corrections."""
    by_year = defaultdict(dict)
    march = Counter()
    for row in records:
        end = row["end"]
        if not row["standard"] or end.year not in range(2017, 2026) or (end.month, end.day) != (3, 31):
            continue
        year = end.year
        march[year] += 1
        if row["filed"] > date(year, 6, 30):
            continue
        issuer = row["issuer"]
        if issuer in by_year[year] or row["filed"] < end or row["changed"] and row["changed"] < row["filed"]:
            raise ValueError("Ambiguous report or amendment chronology")
        by_year[year][issuer] = row
    attrition = {}
    panels = {}
    for year in TRAIN:
        cutoff = date(year, 6, 30)
        prior = by_year[year - 1]
        n = already = 0
        members = {}
        for issuer, now in by_year[year].items():
            if issuer not in prior:
                n += 1
                continue
            change = now["changed"]
            if change and change <= cutoff:
                already += 1
                continue
            old = prior[issuer]
            history = old["changed"] is not None and old["changed"] <= cutoff
            shift = now["filed"] >= old["filed"].replace(year=year) + timedelta(days=7)
            week = now["filed"] >= date(year, 6, 24)
            amended = change is not None and change <= date(year + 1, 6, 30)
            members[issuer] = tuple(int(v) for v in (history, shift, week, amended))
        panels[year] = members
        attrition[year] = {
            "march": march[year],
            "late": march[year] - len(by_year[year]),
            "no_prior": n,
            "already": already,
            "eligible": len(members),
        }
    return attrition, panels


def allocate(training, test, model, slots):
    """Pool exact probabilities before allocating the last review places."""
    if not training or not 0 < slots <= len(test):
        raise ValueError("Incomplete forecast window")
    fields = MODELS[model]

    def group(row):
        return tuple(row[k] for k in fields)

    records = Counter(group(row) for row in training)
    cases = Counter(group(row) for row in training if row[-1])
    fallback = Fraction(1 + sum(cases.values()), 2 + len(training))
    rates = {key: Fraction(1 + cases[key], 2 + count) for key, count in records.items()}
    probs = {name: rates.get(group(row), fallback) for name, row in test.items()}
    tied = Counter(probs.values())
    weights = {}
    left = slots
    for rate in sorted(tied, reverse=True):
        places = min(left, tied[rate])
        weights[rate] = Fraction(places, tied[rate])
        left -= places
    return probs, {name: weights[p] for name, p in probs.items()}


def measure(test, probabilities, weights, reference):
    slots = sum(weights.values())
    events = sum(row[-1] for row in test.values())
    expected = sum(weight for name, weight in weights.items() if test[name][-1])
    replaced = sum(max(weights[name] - reference[name], 0) for name in test)
    if slots <= 0 or slots != sum(reference.values()):
        raise ValueError("Different budgets")
    return {
        "precision": float(100 * expected / slots),
        "recall": float(100 * expected / events) if events else None,
        "replaced": float(100 * replaced / slots),
        "loss": fsum((float(probabilities[k]) - row[-1]) ** 2 for k, row in test.items()) / len(test),
    }


def forecast(panels, year, gap):
    if year not in TEST or gap not in (0, 1):
        raise ValueError("Unsupported forecast")
    earlier = range(TRAIN.start, year - gap)
    if len(earlier) < 2 or not all(panels.get(y) for y in earlier):
        raise ValueError("Missing historical year")
    training = [row for y in earlier for row in panels[y].values()]
    test = panels[year]
    slots = len(test) // 10
    scores = {model: allocate(training, test, model, slots) for model in MODELS}
    history = scores["history"][1]
    summaries = {}
    checks = {}
    for model, (probabilities, weights) in scores.items():
        summaries[model] = measure(test, probabilities, weights, history)
        checks[model] = signature(f"{k}|{canonical(probabilities[k])}|{canonical(weights[k])}" for k in test)
    return {"trained": len(training), "models": summaries, "signatures": checks}


def results(records):
    losses, panels = cohorts(records)
    annual = []
    for year, rows in panels.items():
        # Marginals, never private identifiers or per-company scores.
        counts = {}
        for name, index in (("history", 0), ("shift", 1), ("week", 2)):
            counts[name] = [sum(r[index] for r in rows.values()), sum(r[index] * r[3] for r in rows.values())]
        annual.append(
            dict(
                year=year,
                **losses[year],
                counts=counts,
                events=sum(r[-1] for r in rows.values()),
                members=signature(k + "|" + "".join(map(str, r)) for k, r in rows.items()),
                forecasts=[forecast(panels, year, g) for g in (0, 1)] if year in TEST else [],
            )
        )
    return annual


def check_ambiguity(book, expected):
    counts = cause(book)
    if counts.get("possible", 0):
        raise ValueError("Unresolved correction on a selected original")
    verify(expected, counts)


def calculate(book, expected):
    check_ambiguity(book, expected)
    _, changes = jp_ledger.match(book.originals, book.amendments)
    rows = jp_ledger.decisions(book.selected.values(), book.originals, changes, jp_ledger.END)
    return results(rows)


def render(annual):
    """Only publish known counts and aggregate scoring metrics, never per-filing hashes."""

    def count(n):
        if type(n) is not int or not 0 <= n <= 100_000:
            raise ValueError("Invalid public count")
        return n

    def metric(v):
        if type(v) not in (int, float) or not 0 <= v <= 100:
            raise ValueError("Invalid public score")
        return round(v, 10)

    public = []
    for row in annual:
        year = {
            k: count(row[k]) for k in ("year", "march", "late", "no_prior", "already", "eligible", "events")
        }
        year["counts"] = {
            name: list(map(count, row["counts"][name])) for name in ("history", "shift", "week")
        }
        year["forecasts"] = []
        for estimate in row["forecasts"]:
            models = {}
            for m in MODELS:
                values = estimate["models"][m]
                models[m] = {
                    k: None if k == "recall" and not row["events"] else metric(values[k])
                    for k in ("precision", "recall", "replaced", "loss")
                }
            year["forecasts"].append({"trained": count(estimate["trained"]), "models": models})
        public.append(year)
    return "export const reviews = " + json.dumps(public, sort_keys=True, allow_nan=False, indent=2) + ";\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("archive", "directory", "windows", "audit"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    root, listing, window, audit = [
        jp_ledger.outside(p) for p in (args.archive, args.directory, args.windows, args.audit)
    ]
    inputs = json.loads(JAPAN_LEDGER.read_bytes())
    proof = json.loads(JAPAN_REVIEWS.read_bytes())
    raw = jp_ledger.read(window)
    if sha256(raw).hexdigest() != proof["windows"]:
        raise ValueError("Window snapshot changed")
    book, _, _ = jp_ledger.replay(root, listing, inputs)
    jp_ledger.check_timing(book, StringIO(raw.decode("ascii"), newline=""))
    annual = calculate(book, proof["ambiguity"])
    verify(annual, json.loads(jp_ledger.read(audit)), tolerance=1e-10)
    content = render(annual)
    if sha256(content.encode()).hexdigest() != proof["chart"]:
        raise ValueError("Summary changed")
    print(content, end="")


if __name__ == "__main__":
    main()
