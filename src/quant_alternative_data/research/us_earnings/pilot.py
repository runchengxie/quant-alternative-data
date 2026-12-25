"""Compare two quarters of US earnings disclosures and join later outcomes point in time."""
import argparse
from datetime import datetime
import hashlib
from html.parser import HTMLParser
import json
import math
from pathlib import Path

from ...paths import ARTIFACTS

TOPICS = ("orders", "prices", "inventory", "guidance")
HORIZONS = (5, 20)
SECTIONS = {
    "filing": {("management", "filing")},
    "transcript": {("management", "prepared"), ("management", "answer"), ("analyst", "question")},
}


def timestamp(value):
    if value is None:
        return None
    moment = datetime.fromisoformat(value) if isinstance(value, str) else value
    if moment.utcoffset() is None:
        raise ValueError(f"Timestamp needs a time zone: {value}")
    return moment


def available_at(source):
    """A version is usable once it is both published and observed. Unknown stays unknown."""
    times = [timestamp(source[key]) for key in ("published_at", "first_seen_at")]
    return None if None in times else max(times)


def validate(data):
    tickers = [peer["ticker"] for peer in data["peers"]]
    if len(tickers) != 10 or len(set(tickers)) != 10:
        raise ValueError("Expected ten distinct peers")
    sources, versions = {}, set()
    for source in data["sources"]:
        available_at(source)
        version = (*event_key(source), source["revision"])
        if source["id"] in sources or version in versions or source["revision"] < 1:
            raise ValueError(f"Duplicate or invalid source {source['id']}")
        if (source["ticker"] not in tickers or source["kind"] not in SECTIONS
                or source["quarter"] not in (1, 2, 3, 4)):
            raise ValueError(f"Unknown peer, kind or quarter in {source['id']}")
        if source["kind"] == "transcript" and not (source["license"] or "").strip():
            raise ValueError(f"Transcript without a documented license: {source['id']}")
        sources[source["id"]] = source
        versions.add(version)
    seen = set()
    for item in data["statements"]:
        source = sources[item["source"]]
        if (item["role"], item["section"]) not in SECTIONS[source["kind"]]:
            raise ValueError(f"Speaker role does not fit the section in {item['source']}")
        if item["topic"] not in (*TOPICS, "revenue") or not item["quote"].strip():
            raise ValueError(f"Unknown topic or missing quote in {item['source']}")
        if item["role"] == "analyst":
            if item["low"] is not None or item["high"] is not None:
                raise ValueError("An analyst's number is not a company disclosure")
            continue
        if not (math.isfinite(item["low"]) and math.isfinite(item["high"])
                and item["low"] <= item["high"]):
            raise ValueError(f"Invalid range in {item['source']}")
        key = (item["source"], item["topic"], item["metric"])
        if key in seen:
            raise ValueError(f"Duplicate metric {key}")
        seen.add(key)


def event_key(source):
    return source["ticker"], source["year"], source["quarter"], source["kind"], source["event"]


def visible_sources(data, ticker, period, kind, cutoff):
    """Latest version of each event before the cutoff. None is a hindsight view of all versions."""
    latest = {}
    for source in data["sources"]:
        if (source["ticker"], (source["year"], source["quarter"]), source["kind"]) != (
                ticker, period, kind):
            continue
        available = available_at(source)
        if cutoff is not None and (available is None or available >= cutoff):
            continue
        key = event_key(source)
        if key not in latest or source["revision"] > latest[key]["revision"]:
            latest[key] = source
    return list(latest.values())


def statements(data, sources, role="management"):
    ids = {source["id"] for source in sources}
    return [item for item in data["statements"] if item["source"] in ids and item["role"] == role]


def metrics(items, topic):
    found = {}
    for item in items:
        if item["topic"] == topic:
            if item["metric"] in found:
                raise ValueError(f"Conflicting visible sources for {topic} {item['metric']}")
            found[item["metric"]] = item
    return found


def compare_topics(data, before, after):
    result = {}
    for topic in TOPICS:
        old, new = (metrics(statements(data, group), topic) for group in (before, after))
        changes = []
        for name in sorted(old.keys() | new.keys()):
            pair = [group.get(name) for group in (old, new)]
            change = {"metric": name, "before": None, "after": None, "midpoint_change": None}
            for side, item in zip(("before", "after"), pair):
                if item:
                    change[side] = {k: item[k] for k in ("low", "high", "unit", "source")}
            if all(pair):
                if pair[0]["unit"] != pair[1]["unit"]:
                    raise ValueError(f"Unit changed for {name}")
                middle = [(item["low"] + item["high"]) / 2 for item in pair]
                change["midpoint_change"] = round(middle[1] - middle[0], 6)
            changes.append(change)
        if not before or not after:
            status = "missing_source"
        elif any(change["midpoint_change"] is not None for change in changes):
            status = "compared"
        else:
            status = "one_period_only" if changes else "not_found"
        result[topic] = {"status": status, "changes": changes}
    return result


def compare(data, ticker, before, after, cutoff=None):
    """Keep the disclosure-only baseline whether or not licensed Q&A is available."""
    filings = [visible_sources(data, ticker, period, "filing", cutoff) for period in (before, after)]
    calls = [visible_sources(data, ticker, period, "transcript", cutoff) for period in (before, after)]
    result = {"disclosure_only": compare_topics(data, *filings), "qa_status": "unavailable",
              "management_call": None, "analyst_questions": None}
    if all(calls):
        result.update(
            qa_status="available",
            management_call=compare_topics(data, *calls),
            analyst_questions=[
                {topic: sum(item["topic"] == topic for item in statements(data, group, "analyst"))
                 for topic in TOPICS} for group in calls])
    return result


def next_quarter(period):
    year, quarter = period
    return (year + 1, 1) if quarter == 4 else (year, quarter + 1)


def revenue_growth(data, ticker, period, cutoff=None, after=None):
    """Year-over-year growth with both quarters taken from one release."""
    sources = visible_sources(data, ticker, period, "filing", cutoff)
    found = metrics(statements(data, sources), "revenue")
    pair = [found.get(name) for name in ("revenue", "revenue_prior_year")]
    if not all(pair):
        return {"status": "missing", "value": None}
    if pair[0]["source"] != pair[1]["source"] or pair[0]["unit"] != pair[1]["unit"]:
        raise ValueError("Growth must use one release and one unit")
    if pair[1]["low"] <= 0:
        return {"status": "invalid_base", "value": None}
    source, = [s for s in sources if s["id"] == pair[0]["source"]]
    if after is not None:
        first = min((available_at(s) for s in data["sources"]
                     if event_key(s) == event_key(source) and available_at(s)))
        if first <= after:
            return {"status": "known_at_entry", "value": None}
    return {"status": "observed", "value": round(pair[0]["low"] / pair[1]["low"] - 1, 6),
            "source": source["id"]}


def relative_return(peers, ticker, sessions, closes, entry, horizon, as_of):
    """Subject return minus the equal-weighted return of all other peers, close to close."""
    result = {"horizon": horizon, "status": None, "value": None, "missing": []}
    if entry + horizon >= len(sessions):
        return result | {"status": "calendar_too_short"}
    start, end = sessions[entry], sessions[entry + horizon]
    if end >= as_of:
        return result | {"status": "not_yet_observed"}
    returns = {}
    for name in peers:
        prices = [closes.get(name, {}).get(day) for day in (start, end)]
        if None in prices:
            result["missing"].append(name)
        elif not all(math.isfinite(price) and price > 0 for price in prices):
            raise ValueError(f"Invalid price for {name}")
        else:
            returns[name] = prices[1] / prices[0] - 1
    if result["missing"]:
        return result | {"status": "price_missing"}
    others = [value for name, value in returns.items() if name != ticker]
    return result | {"status": "observed", "entry": start, "exit": end,
                     "value": returns[ticker] - sum(others) / len(others)}


def join(data, ticker, before, after, sessions, closes, as_of):
    """Freeze the signal at the first close after the original release, then attach outcomes.

    Sessions are time-zone-aware closing times for every trading day. Closes are
    split- and dividend-adjusted prices by ticker and session.
    """
    validate(data)
    as_of, sessions = timestamp(as_of), [timestamp(session) for session in sessions]
    if any(a >= b for a, b in zip(sessions, sessions[1:])):
        raise ValueError("Sessions must be strictly increasing")
    if after != next_quarter(before):
        raise ValueError("Expected adjacent quarters")
    held = {"status": None, "signal": None, "next_revenue_growth": None, "returns": None}
    release = [s for s in data["sources"] if event_key(s) == (
        ticker, *after, "filing", "earnings_release") and s["revision"] == 1]
    if not release:
        return held | {"status": "missing_release"}
    released = available_at(release[0])
    if released is None:
        return held | {"status": "undated_release"}
    entry = next((i for i, session in enumerate(sessions) if session > released), None)
    if entry is None:
        return held | {"status": "no_entry_session"}
    if sessions[entry] >= as_of:
        return held | {"status": "not_yet_observed"}
    start = sessions[entry]
    signal = compare(data, ticker, before, after, start)
    signal["revenue_growth"] = revenue_growth(data, ticker, after, start)
    peers = [peer["ticker"] for peer in data["peers"]]
    return {"status": "joined", "entry": start, "signal": signal,
            "next_revenue_growth": revenue_growth(data, ticker, next_quarter(after), as_of, start),
            "returns": [relative_return(peers, ticker, sessions, closes, entry, horizon, as_of)
                        for horizon in HORIZONS]}


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"p", "div", "tr", "td", "br", "li"}:
            self.parts.append(" ")

    def handle_data(self, data):
        self.parts.append(data)


def verify(data, directory):
    """Check local copies against recorded hashes and find every recorded quote."""
    for source in data["sources"]:
        raw = (directory / source["url"].rsplit("/", 1)[1]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != source["sha256"]:
            raise ValueError(f"Different file for {source['id']}")
        parser = Text()
        parser.feed(raw.decode("utf-8"))
        text = " ".join("".join(parser.parts).split())
        for item in data["statements"]:
            if item["source"] == source["id"] and item["quote"] not in text:
                raise ValueError(f"Quote not found in {source['id']}: {item['quote']}")
    return {"sources": len(data["sources"]), "statements": len(data["statements"])}


def load(path=ARTIFACTS / "us1/pilot.json"):
    data = json.loads(path.read_text(encoding="utf-8"))
    validate(data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticker", choices=("INTC", "AMD"), default="INTC",
                        help="Select the issuer for comparison. --verify still checks all files.")
    parser.add_argument("--as-of", type=timestamp, help="ISO time with zone. Default is hindsight.")
    parser.add_argument("--verify", type=Path, metavar="DIR", help="check downloaded filings")
    args = parser.parse_args()
    data = load()
    if args.verify:
        result = verify(data, args.verify)
    else:
        result = {
            "ticker": args.ticker,
            "view": args.as_of or "hindsight, not a replay",
            "peers": {peer["ticker"]: peer["status"] for peer in data["peers"]},
            "comparison": compare(data, args.ticker, (2026, 1), (2026, 2), args.as_of),
            "revenue_growth": revenue_growth(data, args.ticker, (2026, 2), args.as_of),
            "next_revenue_growth": revenue_growth(data, args.ticker, (2026, 3), args.as_of),
            "point_in_time_join": join(data, args.ticker, (2026, 1), (2026, 2), [], {},
                                       args.as_of or datetime.now().astimezone())["status"],
        }
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
