"""Offline R3 coverage and paired holdout audit for versioned E1 exports."""

import argparse
from bisect import bisect_right
from datetime import datetime, timezone
import json
from math import isfinite
from pathlib import Path
from statistics import mean


def instant(value):
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None:
        raise ValueError("timezone required")
    return dt.astimezone(timezone.utc)


def session_calendar(panel):
    """Validate an explicit schedule. An omitted session still needs an external check."""
    expected = panel["expected"]
    if (
        not isinstance(expected, list)
        or not expected
        or not all(isinstance(key, str) and key.strip() for key in expected)
        or len(set(expected)) != len(expected)
    ):
        raise ValueError("unique expected claim IDs required")
    opens = list(map(instant, panel["opens"]))
    start = instant(panel["calendar_start"])
    if (
        not opens
        or opens != sorted(set(opens))
        or opens[0] < start
        or not panel["market"]
    ):
        raise ValueError("ordered exchange calendar required")
    return set(expected), start, opens


def audit(history, panel, as_of=None):
    if history["schema"] != "company-events.result.v1" or history["as_of"] is not None:
        raise ValueError("use an unfiltered --history export")
    expected, start, opens = session_calendar(panel)
    cutoff = instant(as_of) if as_of is not None else None
    versions, missing_times, proxies, excluded = {}, [], [], []
    latest, last_effective = {}, {}
    later, superseded, selected = [], [], {}
    for row in history["results"]:
        key, version = row["id"], row["version"]
        if key not in expected:
            continue
        if type(version) is not int or version != versions.get(key, 0) + 1:
            raise ValueError("incomplete or duplicate history")
        versions[key] = version
        evidence = row["evidence"]
        if not evidence:
            raise ValueError("no evidence")
        if row["effective"] is not None:
            effective = instant(row["effective"])
            if key in last_effective and effective < last_effective[key]:
                raise ValueError("decreasing effective time")
            last_effective[key] = effective
        for e in evidence:
            published, seen = e["published"], e["first_seen"]
            if published is not None:
                if e["publication_precision"] not in {
                    "timestamp",
                    "sec_acceptance",
                    "date_end_proxy",
                }:
                    raise ValueError("unknown publication precision")
                if seen is not None and instant(seen) < instant(published):
                    raise ValueError("receipt predates release")
        dates = [row["effective"]] + [
            e[k] for e in evidence for k in ("published", "first_seen")
        ]
        if None in dates:
            if row["available"] is not None:
                raise ValueError("incomplete observation marked available")
            missing_times.append([key, version])
            continue
        at = max(map(instant, dates))
        if not row["available"] or instant(row["available"]) != at:
            raise ValueError("availability mismatch")
        if key in latest and at <= latest[key]:
            raise ValueError("non-increasing availability")
        latest[key] = at
        if cutoff is not None and at >= cutoff:
            later.append([key, version])
            continue
        i = bisect_right(opens, at)
        # A known replacement withdraws the earlier version before this open,
        # even when the replacement itself has insufficient precision to trade.
        prior = selected.pop((key, i), None)
        if prior:
            superseded.append([key, prior["version"]])
        if any(e["publication_precision"] == "date_end_proxy" for e in evidence):
            proxies.append([key, version])
            continue
        if at < start or i == len(opens):
            excluded.append([key, version])
            continue
        selected[key, i] = dict(
            id=key,
            version=version,
            issuer=row["issuer"],
            sha256=row["sha256"],
            known_at=at.isoformat(),
            session=opens[i].isoformat(),
            delay_seconds=(opens[i] - at).total_seconds(),
            disputed=bool(row["disputed_fields"]),
        )
    pending = []
    if cutoff is not None:
        for (key, i), sample in list(selected.items()):
            if opens[i] >= cutoff:
                pending.append([key, sample["version"]])
                del selected[key, i]
    usable = {key for key, _ in selected}
    return dict(
        schema="event-study.v1",
        market=panel["market"],
        as_of=as_of,
        after_cutoff=later,
        pending_open=pending,
        superseded=superseded,
        expected=len(expected),
        coverage=len(usable) / len(expected),
        missing=sorted(expected - versions.keys()),
        revisions=sum(n - 1 for n in versions.values()),
        missing_times=missing_times,
        proxies=proxies,
        outside_calendar=excluded,
        samples=list(selected.values()),
    )


def compare(report, forecasts):
    """Compare supplied frozen forecasts on the same unique outcomes."""
    eligible = {(s["id"], s["version"]): s for s in report["samples"]}
    seen, gains = set(), []
    for row in forecasts:
        key = row["id"], row["version"]
        sample = eligible[key]
        if key in seen or row["sha256"] != sample["sha256"]:
            raise ValueError("duplicate or stale forecast")
        seen.add(key)
        trained, forecast, outcome = (
            instant(row[k]) for k in ("trained", "forecast", "outcome")
        )
        if not (
            (report.get("as_of") is None or outcome < instant(report["as_of"]))
            and trained < forecast
            and instant(sample["known_at"])
            <= forecast
            < instant(sample["session"])
            < outcome
        ):
            raise ValueError("invalid holdout order")
        actual, baseline, augmented = (
            row[k] for k in ("actual", "baseline", "augmented")
        )
        if not all(
            type(x) in (float, int) and isfinite(x)
            for x in (actual, baseline, augmented)
        ):
            raise ValueError("expected finite numbers")
        gains.append(abs(actual - baseline) - abs(actual - augmented))
    return dict(
        paired=len(gains),
        unscored=len(eligible) - len(gains),
        mae_reduction=mean(gains) if gains else None,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("history", type=Path)
    p.add_argument("calendar", type=Path)
    p.add_argument("--forecasts", type=Path)
    p.add_argument("--as-of", help="exclusive cutoff for elapsed opens and outcomes")
    args = p.parse_args()
    report = audit(
        json.loads(args.history.read_text()),
        json.loads(args.calendar.read_text()),
        as_of=args.as_of,
    )
    if args.forecasts:
        report["holdout"] = compare(report, json.loads(args.forecasts.read_text()))
    print(json.dumps(report, allow_nan=False))
