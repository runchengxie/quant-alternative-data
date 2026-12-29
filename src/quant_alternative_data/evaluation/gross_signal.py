"""Compare two untrained gross-profit forecasts on exactly the same issuer pairs."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from math import fsum
from statistics import median

from .decade import ranks


@dataclass(frozen=True)
class Accounts:
    """Both profit components and consolidated closing assets in integer fen."""
    main: int
    other: int
    assets: int

    def __post_init__(self):
        if any(type(v) is not int for v in (self.main, self.other, self.assets)) or self.assets <= 0:
            raise ValueError("Expected integer fen and positive consolidated assets")


@dataclass(frozen=True)
class Pair:
    earlier: Accounts
    later: Accounts
    industry: str | None
    unchanged: bool
    strict: bool


def predictors(a):
    return Fraction(100 * (a.main + a.other), a.assets), Fraction(100 * a.main, a.assets)


def point(pair, target="total"):
    """The later accounts affect the outcome only, never either forecast."""
    total, main = predictors(pair.earlier)
    later = pair.later
    if target == "total":
        outcome = predictors(later)[0]
    elif target == "main":
        outcome = predictors(later)[1]
    elif target == "fixed":
        outcome = Fraction(100 * (later.main + later.other), pair.earlier.assets)
    else:
        raise ValueError("Unknown target")
    return total, main, outcome


def mean(xs):
    return fsum(xs) / len(xs)


def loss(points):
    """The signed gain is positive if excluding other business reduces absolute error."""
    if not points:
        return None
    all_errors = [abs(a-y) for a, _, y in points]
    main_errors = [abs(b-y) for _, b, y in points]
    gains = [a-b for a, b in zip(all_errors, main_errors, strict=True)]
    return dict(n=len(points), total=round(mean(all_errors), 6), main=round(mean(main_errors), 6),
                gain=round(mean(gains), 6), median=round(float(median(gains)), 6),
                counts=[sum(x > 0 for x in gains), sum(x == 0 for x in gains), sum(x < 0 for x in gains)])


def midrank(values):
    if len(values) < 2:
        raise ValueError("Ranking requires at least two observations")
    return [100 * (Fraction(r) - 1) / (len(values)-1) for r in ranks(values)]


def industries(groups, missing):
    qualifying = [values for values in groups.values() if len(values) >= 3]
    summary = dict(groups=len(qualifying), eligible=sum(map(len, qualifying)), missing=missing,
                   rank=None, equal_weight=None)
    if summary["groups"] < 10 or summary["eligible"] < 50:
        return summary
    scores, gains = [], []
    for values in qualifying:
        ranked = [midrank(column) for column in zip(*values, strict=True)]
        sample = list(zip(*ranked, strict=True))
        scores.extend(sample)
        gains.append(mean([abs(a-y) - abs(b-y) for a,b,y in sample]))
    return dict(summary, rank=loss(scores), equal_weight=round(mean(gains), 6))


def omit(groups, points):
    """Omit one identified industry at a time from the full level comparison."""
    if len(groups) < 2:
        return None
    def sum_gain(items):
        return fsum(abs(a-y) - abs(b-y) for a,b,y in items)
    total = sum_gain(points)
    gains = [(total - sum_gain(values)) / (len(points) - len(values)) for values in groups.values()]
    return dict(groups=len(groups), low=round(min(gains), 6), high=round(max(gains), 6))


def summarize(rows):
    scores = [point(r) for r in rows]
    groups = defaultdict(list)
    unknown = 0
    for r, score in zip(rows, scores, strict=True):
        if r.industry:
            groups[r.industry].append(score)
        else:
            unknown += 1
    return dict(total=loss(scores), main=loss([point(r, "main") for r in rows]),
                fixed=loss([point(r, "fixed") for r in rows]),
                unchanged=loss([point(r) for r in rows if r.unchanged]),
                strict=loss([point(r) for r in rows if r.strict]),
                positive=loss([point(r) for r in rows if r.earlier.other > 0]),
                negative=loss([point(r) for r in rows if r.earlier.other < 0]),
                signs=[sum(r.earlier.other > 0 for r in rows), sum(r.earlier.other == 0 for r in rows),
                       sum(r.earlier.other < 0 for r in rows)],
                omit=omit(groups, scores), industry=industries(groups, unknown))
