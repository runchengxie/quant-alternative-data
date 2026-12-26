"""Independent receipt, calendar, quote and sensitivity checks for the private Java exit file."""
from collections import Counter, defaultdict
import csv
from datetime import datetime
from decimal import Decimal
import json
from statistics import mean

from src.quant_alternative_data.evaluation.decade import digest
from src.quant_alternative_data.evaluation.exit_evidence import HORIZONS, PANELS, POSITION, QUOTE, same

OUTPUT = ("study", "year", "symbol", "side", "reason", "limit", "identity", "offset", "later", "risk", "change")


def read(path, keys, header):
    rows = {}
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(header):
            raise ValueError("Unexpected columns")
        for r in reader:
            key = tuple(r[k] for k in keys)
            if key in rows or None in r or None in r.values():
                raise ValueError("Duplicate or malformed row")
            rows[key] = r
    if not rows:
        raise ValueError("No data")
    return rows


def amount(r, name):
    v = r[name]
    if not v:
        return None
    x = Decimal(v)
    if not x.is_finite():
        raise ValueError("Non-finite amount")
    return x


def state(r):
    if r["present"] == "0":
        if any(r[k] for k in ("volume", "close", "low", "high")):
            raise ValueError("Bar without a quote")
        return "no_row"
    if r["present"] != "1":
        raise ValueError("Unknown presence flag")
    return next((k for k in ("volume", "close", "factor") if (amount(r, k) or 0) <= 0), "observed")


def limit(r, side):
    if state(r) != "observed":
        return "not_observed"
    down, low, close, high, up = [amount(r,k) for k in ("down","low","close","high","up")]
    if None in (down, low, high, up) or not 0 < down <= low <= close <= high <= up or down == up:
        return "unknown"
    if close != (down if side == "high" else up):
        return "away"
    return "one_price" if low == high else "at_limit"


def identity(p, last):
    if not p["listed"]:
        return "unknown"
    if p["listed"] > p["entry"]:
        return "changed_listing"
    when = p["delisted"]
    if not when:
        return "no_delist_record"
    if when <= p["target"]:
        return "delisted_by_target"
    return "delisted_in_window" if when <= last else "delisted_later"


def reference(p, series):
    if p["study"] not in PANELS or p["side"] not in {"high", "low"}:
        raise ValueError("Unexpected group")
    today = series[0]
    expected = 1 if p["original"] else HORIZONS[-1]+1
    dates = [q["day"] for q in series]
    if (len(series) != expected or dates[0] != p["target"] or sorted(set(dates)) != dates
            or any(int(q["offset"]) != i for i,q in enumerate(series))):
        raise ValueError("Wrong quote history")
    for day in dates:
        datetime.strptime(day, "%Y%m%d")

    def change(r):
        return float(amount(r, "close"))*float(amount(r, "factor"))/float(p["initial"])-1

    reason = state(today)
    result = dict(reason=reason, limit=limit(today, p["side"]), identity="not_applicable",
                  offset="", later="", risk="", change="")
    if reason == "observed":
        if not p["original"] or not same(change(today),float(p["original"])):
            raise ValueError("Changed observation")
        return result
    if p["original"]:
        raise ValueError("Missing observation")
    result["identity"] = identity(p, dates[-1])
    if p["listed"] and p["listed"] <= p["entry"]:
        candidates = [q for q in series[1:] if state(q) == "observed" and
                      (not p["delisted"] or q["day"] < p["delisted"])]
        if candidates:
            q = min(candidates, key=lambda r: r["day"])
            result.update(offset=q["offset"], later=q["day"], risk=limit(q,p["side"]), change=str(change(q)))
    return result


def counts(rows):
    missing = [r for r in rows if r["reason"] != "observed"]
    return dict(assignments=len(rows), gaps=len(missing),
                causes=dict(Counter(r["reason"] for r in missing)),
                identity=dict(Counter(r["identity"] for r in missing)),
                recovered={h: sum(bool(r["offset"]) and int(r["offset"])<=h for r in missing) for h in HORIZONS},
                unresolved=dict(Counter(r["identity"] for r in missing if not r["offset"])))


def summary(rows):
    return dict(**counts(rows), limit=dict(Counter(r["limit"] for r in rows if r["reason"]=="observed")),
                delayed_limit=dict(Counter(r["risk"] for r in rows if r["offset"])))


def stress(rows):
    """Preserve leg size regardless of missing evidence. Never label an assumption as proceeds."""
    legs = {side:[r for r in rows if r["side"] == side] for side in ("high", "low")}
    if not legs["high"] or len(legs["high"]) != len(legs["low"]):
        raise ValueError("Bad fifths")

    def move(r, horizon):
        if r["original"]:
            return float(r["original"])
        if r["offset"] and int(r["offset"]) <= horizon:
            return float(r["change"])
        return -1 if r["side"] == "high" else 1

    return {h: mean(move(r,h) for r in legs["high"])-mean(move(r,h) for r in legs["low"])-4*.0025
            for h in HORIZONS}


def report(rows):
    unique = {}
    for row in rows:
        key = row["symbol"], row["target"]
        old = unique.setdefault(key, row)
        if any(row[k] != old[k] for k in ("reason","identity","offset","later","original","change")):
            raise ValueError("Same security and date have inconsistent outcomes")
    result = {"distinct":counts(list(unique.values())), "historical_availability_verified":False,
              "delisting_proceeds_verified":False}
    for study in PANELS:
        cohort = [r for r in rows if r["study"] == study]
        years = {}
        if not cohort:
            raise ValueError("Missing study")
        for y in sorted({r["year"] for r in cohort}):
            part = [r for r in cohort if r["year"] == y]
            years[y] = dict(target=part[0]["target"], **summary(part), adverse=stress(part))
        result[study] = dict(**summary(cohort), by_year=years,
                             by_side={s:summary([r for r in cohort if r["side"] == s]) for s in ("high","low")},
                             adverse={h:mean(row["adverse"][h] for row in years.values()) for h in HORIZONS})
    return result


def verify(folder, output):
    meta = json.loads((folder/"manifest.json").read_bytes())
    if meta["exports"] != {f:digest(folder/f) for f in ("positions.csv", "quotes.csv")}:
        raise ValueError("Changed input tables")
    key = ("study", "year", "symbol")
    positions = read(folder/"positions.csv", key, POSITION)
    results = read(output, key, OUTPUT)
    if positions.keys() != results.keys():
        raise ValueError("Changed assignments")
    lookup = defaultdict(list)
    calendar = {}
    for (symbol, target, offset), bar in read(folder/"quotes.csv", ("symbol","target","offset"),QUOTE).items():
        if calendar.setdefault((target, offset),bar["day"]) != bar["day"]:
            raise ValueError("Conflicting session dates")
        lookup[symbol,target].append(bar)
    if lookup.keys() != {(p["symbol"],p["target"]) for p in positions.values()}:
        raise ValueError("Unmatched quote series")
    rows = []
    for k, p in positions.items():
        observed = results[k]
        series = lookup[p["symbol"], p["target"]]
        expected = reference(p, sorted(series,key=lambda r:int(r["offset"])))
        if observed["side"] != p["side"]:
            raise ValueError("Side changed")
        for field, value in expected.items():
            if observed[field] == value:
                continue
            if field == "change" and value and observed[field] and same(float(value),float(observed[field])):
                continue
            raise ValueError("Java reference mismatch: "+field)
        rows.append(p | observed)
    return dict(audit_sha256=digest(output), manifest_sha256=digest(folder/"manifest.json"), **report(rows))
