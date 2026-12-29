"""Stratified finite-population audit of the original document screen, outside CN1."""

import csv
from bisect import bisect_left
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from math import comb

from .rd_coverage import grouped, hit

SEED = "filing-atlas-rd-v1"
REVIEW = ("sample", "page", "decision", "witness", "reviewer")
PER_CELL = 12


def draw(rows):
    """Sample without replacement in each venue, era and positive/negative cell."""
    pool = [d for d in rows if d["group"] == "expansion" and d["status"] == "ok"]
    if not pool or len({d["sha256"] for d in pool}) != len(pool):
        raise ValueError("Missing or repeated population")

    def cell(r):
        return (r["exchange"], "early" if int(r["year"]) < 2021 else "recent", hit(r))

    def rank(r):
        return sha256((SEED + "\n" + r["sha256"]).encode("ascii")).hexdigest()

    chosen = []
    for (exchange, era, positive), group in sorted(grouped(pool, cell).items()):
        selected = sorted(group, key=rank)[:PER_CELL]
        for row in selected:
            chosen.append(
                {
                    "sha256": row["sha256"],
                    "pages": int(row["pages"]),
                    "stratum": f"{exchange}-{era}-{int(positive)}",
                    "positive": positive,
                    "population": len(group),
                    "selected": len(selected),
                }
            )
    # The draw rank itself is informative about stratum size. Use an unrelated
    # order and neutral labels. This is a reproducible worksheet, not a secret key.
    chosen.sort(key=lambda r: sha256(("display\n" + r["sha256"]).encode("ascii")).digest())
    return [dict(r, sample=f"R{i:02}") for i, r in enumerate(chosen, 1)]


def template(path, sample):
    """Omit findings, page hints and strata from the page readers' sheets."""
    with path.open("x", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(REVIEW)
        for d in sample:
            for p in range(1, d["pages"] + 1):
                w.writerow([d["sample"], p, "", "", ""])


def manual(path, sample):
    if not path.is_file() or path.is_symlink():
        raise ValueError("Use a local review file")
    remaining = {(d["sample"], str(page)) for d in sample for page in range(1, d["pages"] + 1)}
    labels = {d["sample"]: False for d in sample}
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        if tuple(reader.fieldnames or ()) != REVIEW:
            raise ValueError("Wrong review columns")
        for r in reader:
            key = r["sample"], r["page"]
            if (
                key not in remaining
                or None in r
                or None in r.values()
                or not r["reviewer"].strip()
                or r["decision"] not in {"table", "absent"}
                or (r["decision"] == "table" and not r["witness"].strip())
            ):
                raise ValueError("Incomplete, duplicate or unadjudicated page judgment")
            remaining.remove(key)
            labels[r["sample"]] |= r["decision"] == "table"
    if remaining:
        raise ValueError("All pages must have a decision, including pages after the first hit")
    return labels


def bounds(population, size, observed, groups):
    """Integer inversion of two hypergeometric tails. Simultaneous coverage >= 95%."""
    if not (0 <= observed <= size <= population and 1 <= size <= PER_CELL and groups > 0):
        raise ValueError("Invalid survey cell")
    if size == population:
        return observed, observed

    def lower(k):
        # Smallest population success count with Pr(sample successes >= k) >= .025/groups.
        def admitted(m):
            tail = sum(comb(m, i) * comb(population - m, size - i) for i in range(k, size + 1))
            return 40 * groups * tail >= comb(population, size)

        return bisect_left(range(population + 1), True, key=admitted)

    return lower(observed), population - lower(size - observed)


def score(sample, labels):
    if (
        not sample
        or set(labels) != {d["sample"] for d in sample}
        or len(labels) != len(sample)
        or any(type(v) is not bool for v in labels.values())
    ):
        raise ValueError("Exactly one binary outcome per sampled PDF is required")
    strata = grouped(sample, lambda r: r["stratum"])
    total = Counter()
    groups = sum(rows[0]["population"] > len(rows) for rows in strata.values()) or 1
    for rows in strata.values():
        N, hit_group = rows[0]["population"], rows[0]["positive"]
        n = len(rows)
        if n != min(N, PER_CELL) or any(
            (r["population"], r["positive"], r["selected"]) != (N, hit_group, n) for r in rows
        ):
            raise ValueError("Incomplete stratum or inconsistent sampling weights")
        k = sum(labels[r["sample"]] for r in rows)
        lo, hi = bounds(N, n, k, groups)
        total[hit_group, "size"] += N
        total[hit_group, "value"] += Fraction(N * k, n)
        total[hit_group, "lo"] += lo
        total[hit_group, "hi"] += hi

    def ratio(top, base):
        return round(float(top / base), 8) if base else None

    good = total[True, "value"]
    missed = total[False, "value"]
    yes = total[True, "size"]
    lower = total[True, "lo"]
    upper = total[True, "hi"]
    if not upper + total[False, "hi"]:
        recall_interval = [None, None]
    else:
        recall_interval = [
            ratio(lower, lower + total[False, "hi"]) if total[False, "hi"] else 1.0,
            ratio(upper, upper + total[False, "lo"]) if upper else 0.0,
        ]
    return {
        "reviewed": len(sample),
        "reports": yes + total[False, "size"],
        "precision": ratio(good, yes),
        "precision_bounds": [ratio(lower, yes), ratio(upper, yes)],
        "recall": ratio(good, good + missed),
        "recall_bounds": recall_interval,
    }
