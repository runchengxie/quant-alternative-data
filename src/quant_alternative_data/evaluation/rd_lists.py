"""Compare the same sales forecasts before and after a document requirement."""

from collections import Counter, defaultdict
from fractions import Fraction
from math import ceil, floor, fsum, isfinite

from . import decade, profit_ranks, rd_sales

YEARS = range(2022, 2025)
READABLE = ("original", "added", "miss")
LOSSES = ("pilot", "unmatched", "late", "unreadable")
RULES = ("original", "both")
CONTRASTS = (("free", "screen"), ("free", "matched"), ("matched", "screen"))


def fit(year, history, rows):
    """Use an expanding historical window. Do not rescale after restricting to a subset."""
    if year not in YEARS or any(not history.get(y) for y in range(2020, year - 1)):
        raise ValueError("Incomplete past sales cohorts")
    train = [pair for y in range(2020, year - 1) for pair in history[y]]
    weights = [decade.fit(train, rd_sales.MODELS[k]) for k in ("mae_history", "mae_current")]
    columns = {k: decade.transform(rows, k) for k in weights[1]}
    return len(train), [
        {r["symbol"]: fsum(w[k] * columns[k][i] for k in w) for i, r in enumerate(rows)} for w in weights
    ]


def accuracy(codes, old, new, labels):
    observed = {k: labels[k] for k in codes if k in labels}
    result = {"formed": len(codes), "observed": len(observed)}
    if len(observed) < 30:
        return result
    return result | profit_ranks.errors({k: old[k] for k in codes}, {k: new[k] for k in codes}, observed)


def allocate(members, grades, budget):
    """Fractional quotas include the shares split by the first cutoff."""
    quota = Fraction(budget)
    if quota < 0 or quota > len(members) or len(set(members)) != len(members):
        raise ValueError("Infeasible or repeated candidates")
    if not quota:
        return {}
    cutoff = sorted((grades[k] for k in members), reverse=True)[ceil(quota) - 1]
    top = sum(grades[k] > cutoff for k in members)
    share = (quota - top) / sum(grades[k] == cutoff for k in members)
    return {k: share if grades[k] == cutoff else Fraction(1) for k in members if grades[k] >= cutoff}


def support(categories, groups):
    """All sensitivity checks keep the original rule's budgets and sectors."""
    active = []
    result = Counter()
    for members in groups.values():
        n = len(members)
        seats = n // 5
        if not seats:
            status = "small"
        elif sum(categories[k] == "original" for k in members) < seats:
            status = "short"
        else:
            status = "used"
            active.append((members, seats))
        result[status + "_groups"] += 1
        result[status + "_firms"] += n
        result[status + "_slots"] += seats
    return active, {
        key + "_" + unit: result[key + "_" + unit]
        for key in ("small", "short", "used")
        for unit in ("groups", "firms", "slots")
    }


def lists(scores, categories, venues, active, rule):
    if rule not in RULES or any(not isfinite(x) for x in scores.values()):
        raise ValueError("Unknown gate or nonfinite prediction")
    grades = {code: floor(value * 1e9 + 0.5) for code, value in scores.items()}
    free, matched, screen = ({k: Fraction() for k in scores} for _ in range(3))
    include = {"original", "added"} if rule == "both" else {"original"}
    for members, seats in active:
        free.update(allocate(members, grades, seats))
        picked = allocate([k for k in members if categories[k] in include], grades, seats)
        screen.update(picked)
        # Match the selected budgets ex post, then lift only the heading rule.
        for venue in ("SH", "SZ"):
            local = [k for k in members if venues[k] == venue]
            quota = sum(screen[k] for k in local)
            matched.update(allocate(local, grades, quota))
    slots = sum(b for _, b in active)
    if not slots or any(sum(weights.values()) != slots for weights in (free, screen, matched)):
        raise ValueError("No common list or changed number of slots")
    return {"free": free, "screen": screen, "matched": matched}


def check_lists(weights, venues, percentiles):
    data = {}
    for a, b in CONTRASTS:
        data[b + "_" + a] = profit_ranks.decisions(weights[a], weights[b], percentiles)
    for name, picks in weights.items():
        data[name + "_sh"] = float(sum(w for k, w in picks.items() if venues[k] == "SH"))
    if data["screen_sh"] != data["matched_sh"]:
        raise ValueError("Venue quotas changed")
    return data


def annual(year, history, rows, paired, classes):
    codes = [r["symbol"] for r in rows]
    if (
        len(set(codes)) != len(codes)
        or set(codes) != set(classes)
        or not set(classes.values()) <= set(READABLE + LOSSES)
    ):
        raise ValueError("Incomplete document mapping")
    train, (old, new) = fit(year, history, rows)
    venues = {k: k.split(".")[1] for k in codes}
    if not set(venues.values()) <= {"SZ", "SH"}:
        raise ValueError("Unexpected listing venue")
    read = [k for k in codes if classes[k] in READABLE]
    groups = defaultdict(list)
    for row in rows:
        if classes[row["symbol"]] in READABLE:
            groups[row["industry"]].append(row["symbol"])
    active, losses = support(classes, groups)
    weights = {rule: lists(new, classes, venues, active, rule) for rule in RULES} if active else {}

    # Bring in current labels only after fixing all three lists and both rules.
    known = [r["symbol"] for r in paired]
    if len(known) < 30 or len(set(known)) != len(known) or not set(known) <= set(codes):
        raise ValueError("Invalid observed sales sample")
    labels = dict(zip(known, decade.transform(paired, "sales_next"), strict=True))
    ranks = decade.ranks([r["sales_next"] for r in paired])
    percentiles = {k: v / len(known) for k, v in zip(known, ranks, strict=True)}
    tests = {"all": codes, "read": read}
    for rule in RULES:
        keep = {"original", "added"} if rule == "both" else {"original"}
        tests[rule] = [k for k in read if classes[k] in keep]
        tests["outside_" + rule] = [k for k in read if classes[k] not in keep]
    metrics = {name: accuracy(pool, old, new, labels) for name, pool in tests.items()}
    status = Counter(classes.values())
    result = {
        "year": year,
        "train": train,
        "status": {k: status[k] for k in LOSSES + READABLE},
        "support": losses,
        "accuracy": metrics,
        "comparisons": {rule: check_lists(w, venues, percentiles) for rule, w in weights.items()},
    }
    # The verifier compares private identities, fractions and forecast order as well as the totals.
    checks = {
        "pool": profit_ranks.signature(k + "|" + classes[k] for k in codes),
        "paired": profit_ranks.signature(known),
        "scores": profit_ranks.signature(k + "|" + str(floor(new[k] * 1e9 + 0.5)) for k in codes),
    }
    for rule, panels in weights.items():
        for kind, picks in panels.items():
            checks[rule + "_" + kind] = profit_ranks.signature(
                k + "|" + profit_ranks.canonical(w) for k, w in picks.items()
            )
    return result, checks


def evaluate(panels, categories):
    history = {}
    results = []
    signatures = []
    for year in rd_sales.YEARS:
        formed = decade.restrict(panels["CN", year])
        paired = decade.restrict([r for r in formed if r["sales_next"] is not None])
        if year in YEARS:
            result, checks = annual(
                year, history, formed, paired, {r["symbol"]: categories[year, r["symbol"]] for r in formed}
            )
            results.append(result)
            signatures.append(checks)
        history[year] = rd_sales.batch(formed, paired)
    return results, signatures
