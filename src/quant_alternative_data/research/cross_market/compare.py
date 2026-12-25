"""Validate dated X1 events and issuer links, then compare three fixed signals."""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import json
from math import isfinite
from pathlib import Path
import re

from ...paths import example_path

CHINA = timezone(timedelta(hours=8))
KINDS = {"capex", "order_intake"}
CHANGES = {"increase": 1, "decrease": -1, "unchanged": 0, "unknown": None}
# The A-share firm's role relative to the overseas issuer.
RELATIONS = {"supplier", "customer", "competitor", "unknown", "none_found"}
# Hypothesised channel and sign when the event is an increase.
EXPECTED = {
    ("capex", "supplier"): ("demand", 1),
    ("order_intake", "supplier"): ("demand", 1),
    ("order_intake", "competitor"): ("competition", -1),
}
MODELS = ("price", "event", "relationship")
STATES = ("linked", "stale", "unknown", "unlinked")

PROVENANCE = {"id", "revision", "source", "source_version", "location", "published",
              "first_seen", "reviewer", "unknowns"}
FIELDS = {
    "entities": {"id", "name", "side"},
    "events": PROVENANCE | {"issuer", "kind", "change", "summary", "valid_from", "valid_to"},
    "links": PROVENANCE | {"a_share", "overseas", "relation", "summary", "valid_from",
                           "valid_to", "evidence_as_of"},
    "panel": {"decision", "a_share", "theme_return", "theme_available", "outcome",
              "outcome_available"},
}


def moment(text):
    value = datetime.fromisoformat(text)
    if value.tzinfo is None:
        raise ValueError(f"Timestamp needs a UTC offset: {text}")
    return value


def publication_bounds(text):
    """Return the earliest and latest publication moment; a date alone spans its whole day."""
    match = re.fullmatch(r"(\d{4}-\d{2}-\d{2})([+-]\d{2}:\d{2})", text)
    if match:
        start = moment(f"{match[1]}T00:00:00{match[2]}")
        return start, start + timedelta(days=1)
    value = moment(text)
    return value, value


def day(text):
    return date.fromisoformat(text) if text is not None else None


def available(record):
    if record["first_seen"] is None:
        return None
    return max(publication_bounds(record["published"])[1], moment(record["first_seen"]))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def filled(value):
    return isinstance(value, str) and bool(value.strip())


def number(value):
    return type(value) in (int, float) and isfinite(value)


def validate_records(data, kind, sides):
    synthetic = data["synthetic"]
    chains = {}
    for record in data[kind]:
        key = (record["id"], record["revision"])
        require(all(filled(record[f]) for f in
                    ("id", "source", "source_version", "location", "summary")),
                f"Missing identity or source for {key}")
        prefix = "synthetic:" if synthetic else "https://"
        require(record["source"].startswith(prefix), f"Source must start with {prefix}: {key}")
        require(record["reviewer"] is None or filled(record["reviewer"]),
                f"Blank reviewer for {key}")
        require(isinstance(record["unknowns"], list) and all(map(filled, record["unknowns"])),
                f"Invalid unknowns for {key}")
        require(type(record["revision"]) is int and record["revision"] > 0,
                f"Invalid revision for {key}")
        start, _ = publication_bounds(record["published"])
        if record["first_seen"] is not None:
            require(moment(record["first_seen"]) >= start, f"Seen before publication: {key}")
        valid_from, valid_to = day(record["valid_from"]), day(record["valid_to"])
        require(None in (valid_from, valid_to) or valid_from <= valid_to,
                f"Reversed validity for {key}")
        if kind == "events":
            require(record["kind"] in KINDS and record["change"] in CHANGES,
                    f"Invalid kind or change for {key}")
            require(sides.get(record["issuer"]) == "overseas", f"Invalid issuer for {key}")
        else:
            require(record["relation"] in RELATIONS, f"Invalid relation for {key}")
            require(sides.get(record["a_share"]) == "a_share"
                    and sides.get(record["overseas"]) == "overseas",
                    f"Invalid link endpoints for {key}")
            require(day(record["evidence_as_of"]) <= start.date(),
                    f"Evidence postdates publication: {key}")
        chains.setdefault(record["id"], []).append(record)
    parties = ("issuer",) if kind == "events" else ("a_share", "overseas")
    for name, chain in chains.items():
        chain.sort(key=lambda r: r["revision"])
        require([r["revision"] for r in chain] == list(range(1, len(chain) + 1)),
                f"Revisions must run from 1 without gaps or duplicates: {name}")
        require(len({tuple(r[p] for p in parties) for r in chain}) == 1,
                f"Revision changes the parties: {name}")
        dated = [r["first_seen"] is not None for r in chain]
        require(dated == sorted(dated, reverse=True),
                f"Dated revision follows an undated one: {name}")
        published = [publication_bounds(r["published"])[0] for r in chain]
        seen = [available(r) for r in chain if r["first_seen"] is not None]
        require(published == sorted(published) and seen == sorted(seen),
                f"Revision predates the version it corrects: {name}")


def validate(data):
    require(set(data) == {"synthetic", "note", *FIELDS}, "Unexpected dataset fields")
    require(type(data["synthetic"]) is bool and filled(data["note"]), "Label the dataset")
    for kind, fields in FIELDS.items():
        for record in data[kind]:
            require(set(record) == fields, f"Expected {kind} fields {sorted(fields)}")
    sides = {e["id"]: e["side"] for e in data["entities"]}
    require(len(sides) == len(data["entities"]), "Duplicate entity")
    require(all(filled(e["id"]) and filled(e["name"]) and e["side"] in ("overseas", "a_share")
                for e in data["entities"]), "Invalid entity")
    validate_records(data, "events", sides)
    validate_records(data, "links", sides)

    seen, themes = set(), {}
    for row in data["panel"]:
        decision = moment(row["decision"])
        key = (decision, row["a_share"])
        require(sides.get(row["a_share"]) == "a_share" and key not in seen,
                f"Unknown or duplicate panel row {key}")
        seen.add(key)
        require(number(row["theme_return"]), f"Invalid theme return for {key}")
        require(moment(row["theme_available"]) < decision, f"Theme return looks ahead: {key}")
        require(themes.setdefault(decision, row["theme_return"]) == row["theme_return"],
                f"Theme return differs within a decision: {key}")
        if row["outcome"] is None:
            require(row["outcome_available"] is None, f"Missing outcome has a time: {key}")
        else:
            require(number(row["outcome"]) and moment(row["outcome_available"]) > decision,
                    f"Outcome must be numeric and follow the decision: {key}")
    return data


def visible(records, decision):
    """Yield the first and latest versions of each record seen before the decision."""
    chains = {}
    for record in records:
        when = available(record)
        if when is not None and when < decision:
            chains.setdefault(record["id"], []).append(record)
    for name in sorted(chains):
        chain = sorted(chains[name], key=lambda r: r["revision"])
        yield chain[0], chain[-1]


def event_issues(original, event, decision, event_days):
    issues = []
    # Late observation or a correction must not make old news fresh again.
    if decision > publication_bounds(original["published"])[1] + timedelta(days=event_days):
        issues.append("expired")
    if event["valid_to"] and day(event["valid_to"]) < decision.astimezone(CHINA).date():
        issues.append("past_valid_to")
    if CHANGES[event["change"]] is None:
        issues.append("unknown_change")
    if event["reviewer"] is None:
        issues.append("unreviewed")
    return issues


def link_issues(link, decision, link_days):
    today = decision.astimezone(CHINA).date()
    issues = []
    if (link["valid_to"] and day(link["valid_to"]) < today
            or day(link["evidence_as_of"]) + timedelta(days=link_days) < today):
        issues.append("stale")
    if link["valid_from"] and day(link["valid_from"]) > today:
        issues.append("not_yet_valid")
    if link["reviewer"] is None:
        issues.append("unreviewed")
    return issues


def assess_link(event, link, decision, link_days):
    issues = link_issues(link, decision, link_days)
    channel, sign = EXPECTED.get((event["kind"], link["relation"]), (None, None))
    if "stale" in issues:
        state = "stale"
    elif issues or link["relation"] == "unknown":
        state = "unknown"
    elif link["relation"] == "none_found":
        state = "unlinked"
    else:
        state = "linked" if channel else "unknown"
        if not channel:
            issues.append("unresolved_direction")
    change = CHANGES[event["change"]]
    contribution = sign * change if state == "linked" and change is not None else 0
    return {"link": link["id"], "revision": link["revision"], "relation": link["relation"],
            "state": state, "issues": issues, "channel": channel, "contribution": contribution}


def assess(data, decision, event_days=7, link_days=730):
    """List every visible event against every A-share firm using only prior records."""
    links = [current for _, current in visible(data["links"], decision)]
    firms = [e["id"] for e in data["entities"] if e["side"] == "a_share"]
    results = []
    for original, event in visible(data["events"], decision):
        issues = event_issues(original, event, decision, event_days)
        for firm in firms:
            details = [assess_link(event, link, decision, link_days) for link in links
                       if link["a_share"] == firm and link["overseas"] == event["issuer"]]
            states = {d["state"] for d in details}
            state = next((s for s in STATES if s in states), "unknown")
            results.append({
                "event": event["id"], "event_revision": event["revision"],
                "event_change": event["change"], "event_issues": issues,
                "event_usable": not issues, "a_share": firm, "state": state, "links": details})
    return results


def clip(value):
    return max(-1, min(1, value))


def score(row, assessments, weight):
    active = [a for a in assessments if a["event_usable"] and a["a_share"] == row["a_share"]]
    states = {a["state"] for a in active}
    channels = Counter()
    for item in active:
        for link in item["links"]:
            if link["state"] == "linked":
                channels[link["channel"]] += link["contribution"]
    sector = clip(sum(CHANGES[a["event_change"]] for a in active))
    directed = clip(clip(channels["demand"]) + clip(channels["competition"]))
    price = row["theme_return"]
    return {
        "decision": row["decision"], "a_share": row["a_share"],
        "state": next((s for s in STATES if s in states), "no_event"),
        "demand": clip(channels["demand"]), "competition": clip(channels["competition"]),
        "predictions": {"price": price, "event": price + weight * sector,
                        "relationship": price + weight * directed},
        "outcome": row["outcome"]}


def summarise(rows):
    if not rows:
        return None
    errors = {m: sum(abs(r["predictions"][m] - r["outcome"]) for r in rows) / len(rows)
              for m in MODELS}
    order = {m: Counter(correct=0, wrong=0, tied=0) for m in MODELS}
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if moment(a["decision"]) != moment(b["decision"]) or a["outcome"] == b["outcome"]:
                continue
            for m in MODELS:
                gap = a["predictions"][m] - b["predictions"][m]
                agrees = (gap > 0) == (a["outcome"] > b["outcome"])
                order[m]["tied" if gap == 0 else "correct" if agrees else "wrong"] += 1
    return {"rows": len(rows), "mean_absolute_error": errors,
            "within_date_pairs": {m: dict(c) for m, c in order.items()}}


def compare(data, as_of, event_days=7, link_days=730, weight=0.01):
    """Score identical rows with all three models once their outcomes are available."""
    rows, excluded = [], Counter()
    for row in data["panel"]:
        if row["outcome"] is None:
            excluded["missing_outcome"] += 1
        elif moment(row["outcome_available"]) > as_of:
            excluded["pending_outcome"] += 1
        else:
            assessments = assess(data, moment(row["decision"]), event_days, link_days)
            rows.append(score(row, assessments, weight))
    return {
        "matched_linked_and_unlinked":
            summarise([r for r in rows if r["state"] in ("linked", "unlinked")]),
        "by_state": {s: summarise([r for r in rows if r["state"] == s])
                     for s in (*STATES, "no_event")},
        "excluded": dict(excluded), "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--as-of", required=True, type=moment, help="ISO time with UTC offset")
    parser.add_argument("--event-days", type=int, default=7)
    parser.add_argument("--link-days", type=int, default=730)
    parser.add_argument("--weight", type=float, default=0.01)
    args = parser.parse_args()
    if min(args.event_days, args.link_days) < 0 or not isfinite(args.weight) or args.weight < 0:
        parser.error("Windows and weight must be finite and non-negative")
    data = validate(json.loads(example_path(args.dataset).read_text(encoding="utf-8")))
    print(json.dumps({
        "as_of": args.as_of.isoformat(), "synthetic": data["synthetic"], "note": data["note"],
        "parameters": {"event_days": args.event_days, "link_days": args.link_days,
                       "weight": args.weight},
        "undated_records": sorted({r["id"] for k in ("events", "links") for r in data[k]
                                   if r["first_seen"] is None}),
        "assessments": assess(data, args.as_of, args.event_days, args.link_days),
        "comparison": compare(data, args.as_of, args.event_days, args.link_days, args.weight)
        if data["panel"] else None,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
