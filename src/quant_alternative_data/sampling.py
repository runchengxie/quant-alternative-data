"""Draw a deterministic issuer-level sample plan across six markets.

The plan is a one-time draw. An issuer whose documents later prove missing stays in the
plan; `frame_sha256` shows when a plan was redrawn from a different frame.
"""
import hashlib
import json
import re

FIELDS = ("market", "security_id", "issuer_id", "sector", "role")
ROLES = ("development", "holdout", "candidate")
# Format checks only: they do not show that a security exists or belongs to an issuer.
SECURITY_ID = {
    "CN": re.compile(r"[0-9]{6}"),
    "HK": re.compile(r"[0-9]{5}"),
    "US": re.compile(r"[A-Z]{1,5}(\.[A-Z]{1,2})?"),
    "JP": re.compile(r"[0-9][0-9A-Z][0-9][0-9A-Z]"),
    "KR": re.compile(r"[0-9][0-9A-Z]{5}"),
    "TW": re.compile(r"[0-9]{4}([0-9]{2}|[A-Z])?"),
}
MARKETS = tuple(SECURITY_ID)
# Verified pairs for this research snapshot only. See docs/markets.md.
# Route listing-based identifiers through the same issuer before exclusion.
ALIASES = {"HK:02208": "CN:002202", "HK:00981": "CN:688981"}
# Uppercase only, so case or spacing variants cannot hide a prior issuer.
ISSUER_ID = re.compile(r"[A-Z0-9][A-Z0-9._:-]{0,63}")
PLACEHOLDERS = {"NA", "N/A", "N.A.", "NAN", "NONE", "NULL", "UNKNOWN", "TBD", "-"}


def _digest(*parts):
    return hashlib.sha256(json.dumps(parts).encode("ascii")).hexdigest()


def _sector_ok(value):
    return (isinstance(value, str) and value == value.strip() != "" and value.isprintable()
            and value.upper() not in PLACEHOLDERS)


def _row_error(row):
    if not isinstance(row, dict):
        return "expected a row dictionary"
    for field in FIELDS:
        if not isinstance(row.get(field), str):
            return f"{field} is missing or not text"
    if row["market"] not in SECURITY_ID:
        return f"unknown market {row['market']!r}"
    if not SECURITY_ID[row["market"]].fullmatch(row["security_id"]):
        return f"invalid {row['market']} security_id {row['security_id']!r}"
    if not ISSUER_ID.fullmatch(row["issuer_id"]) or row["issuer_id"] in PLACEHOLDERS:
        return f"invalid issuer_id {row['issuer_id']!r}"
    if not _sector_ok(row["sector"]):
        return f"invalid sector {row['sector']!r}"
    if row["role"] not in ROLES:
        return f"unknown role {row['role']!r}"
    return None


def _validate(frame):
    """Return plain rows, or raise one error listing every bad row (numbered from 1)."""
    rows, errors, seen, issuers, sectors = [], [], set(), {}, {}
    for number, row in enumerate(frame, 1):
        error = _row_error(row)
        if not error:
            market, security, issuer, sector, role = (row[f] for f in FIELDS)
            issuer = ALIASES.get(issuer, issuer)
            listing = f"{market}:{security}"
            if listing in ALIASES or listing in ALIASES.values():
                if issuer != ALIASES.get(listing, listing):
                    errors.append(f"row {number}: inconsistent issuer for {listing}")
                    continue
            record = (market, security, issuer, sector, role)
            if (market, security, role) in seen:
                error = f"duplicate {role} row for {market} {security}"
            elif issuers.setdefault((market, security), issuer) != issuer:
                error = f"{market} {security} has two issuers"
            elif sectors.setdefault((market, issuer), sector) != sector:
                error = f"issuer {issuer} has two sectors in {market}"
            seen.add((market, security, role))
            rows.append(record)
        if error:
            errors.append(f"row {number}: {error}")
    if errors:
        raise ValueError("; ".join(errors))
    return rows


def _check_targets(targets):
    if not targets:
        raise ValueError("targets must not be empty")
    for key, count in targets.items():
        if not (isinstance(key, tuple) and len(key) == 2 and key[0] in MARKETS
                and _sector_ok(key[1])):
            raise ValueError(f"invalid target {key!r}: expected (market, sector)")
        if type(count) is not int or count < 1:
            raise ValueError(f"target {key!r} must be a positive integer")


def _allocate(options, targets):
    """Place issuers, in the order given, in at most one stratum each.

    A placed issuer may move to another of its own strata to make room, but is never
    dropped. A shortfall therefore never results from where a cross-listed issuer was put.
    """
    placed = {key: [] for key in targets}
    closed = set()

    def place(issuer, visited):
        for key in options[issuer]:
            if key in visited or key in closed:
                continue
            visited.add(key)
            if len(placed[key]) < targets[key]:
                placed[key].append(issuer)
                return True
            for other in placed[key]:
                if place(other, visited):
                    placed[key].remove(other)
                    placed[key].append(issuer)
                    return True
        return False

    for issuer in options:
        visited = set()
        if not place(issuer, visited):
            # Every stratum reached is full and cannot free a place later.
            closed |= visited
    return placed


def draw_plan(frame, targets, seed):
    """Return a JSON-ready plan.

    `frame` is an iterable of dictionaries with FIELDS; `targets` maps (market, sector) to an
    issuer count. Issuers with any development or holdout row are excluded in all markets.
    Invalid input raises ValueError; a stratum that cannot be filled is reported as short.
    """
    if not isinstance(seed, str) or not seed.strip():
        raise ValueError("seed must be non-empty text")
    _check_targets(targets)
    rows = _validate(frame)
    prior = {issuer for _, _, issuer, _, role in rows if role != "candidate"}
    securities, excluded = {}, {}
    for market, security, issuer, sector, role in rows:
        if role == "candidate":
            group = excluded if issuer in prior else securities
            group.setdefault((market, sector), {}).setdefault(issuer, []).append(security)

    strata = {}
    for key, issuers in securities.items():
        if key in targets:
            for issuer in issuers:
                strata.setdefault(issuer, []).append(key)
    options = {
        issuer: sorted(strata[issuer], key=lambda key: _digest(seed, "stratum", issuer, *key))
        for issuer in sorted(strata, key=lambda issuer: _digest(seed, "issuer", issuer))}
    placed = _allocate(options, targets)

    selected, report = [], []
    for key in sorted(targets):
        market, sector = key
        for issuer in sorted(placed[key], key=lambda issuer: _digest(seed, "issuer", issuer)):
            security = min(securities[key][issuer],
                           key=lambda security: _digest(seed, "security", market, security))
            selected.append({"market": market, "sector": sector, "issuer_id": issuer,
                             "security_id": security})
        report.append({
            "market": market, "sector": sector, "target": targets[key],
            "eligible": len(securities.get(key, ())),
            "excluded_prior": len(excluded.get(key, ())),
            "selected": len(placed[key]), "shortfall": targets[key] - len(placed[key])})
    return {
        "seed": seed,
        "frame_sha256": _digest(*sorted(rows)),
        "selected": selected,
        "strata": report,
        "untargeted_strata": [list(key) for key in sorted(securities.keys() - targets.keys())],
        "untargeted_markets": [m for m in MARKETS if m not in {key[0] for key in targets}],
    }
