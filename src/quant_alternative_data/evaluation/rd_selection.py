"""Apply a dated document gate to the original A-share sales forecasts. Local replay only."""

import argparse
import json
import re
from datetime import date
from hashlib import sha256
from math import isclose
from pathlib import Path

from ..paths import ROOT
from ..research.cn_rd import holdout
from . import rd_coverage, rd_inventory, rd_lists, rd_sales
from .archive_growth import SOURCE
from .profit_inputs import csv_rows, frozen
from .revenue_continuations import locked


def exchange(symbol):
    if not re.fullmatch(r"[0-9]{6}\.(SZ|SH)", symbol) or rd_inventory.exchange(symbol[:6]) != symbol[7:]:
        raise ValueError("Invalid symbol or venue")
    return symbol[:6]


def report_map(rows, excluded):
    reports = {}
    pilot = set()
    expansion = set()
    for doc in rows:
        code, year = doc["code"], int(doc["year"])
        key = (code, year)
        match = SOURCE.fullmatch(doc["url"])
        if (
            code in excluded
            or key in reports
            or not match
            or doc["exchange"] != rd_inventory.exchange(code)
            or doc["group"] not in {"expansion", "pilot", "other_pilot_year"}
        ):
            raise ValueError("Reserved, repeated or inconsistent filing")
        day = date.fromisoformat(match[1])
        if day.year != year + 1:
            raise ValueError("Unexpected publication year")
        reports[key] = (day, doc)
        if doc["group"] == "expansion":
            expansion.add(code)
        else:
            pilot.add(code)
    if expansion & pilot:
        raise ValueError("Pilot issuers must be excluded in every year")
    return reports, pilot


def classify(symbol, year, lookup, pilot):
    code = exchange(symbol)
    if code in pilot:
        return "pilot"
    if (code, year) not in lookup:
        return "unmatched"
    day, doc = lookup[code, year]
    if day > date(year + 1, 5, 31):
        return "late"
    if doc["status"] != "ok":
        return "unreadable"
    if rd_coverage.hit(doc):
        return "original"
    return "added" if rd_coverage.extended(doc) else "miss"


def study(components, reports, proof):
    if (
        holdout.digest(holdout.PROTOCOL) != proof["protocol"]
        or proof["components"] != rd_sales.SOURCE
        or reports.resolve() != reports
    ):
        raise ValueError("Changed research frame")
    excluded = set(holdout.frozen_sample(holdout.load_protocol()))
    lookup, pilot = report_map(locked(reports, proof["reports"]), excluded)
    if len(pilot) != 20 or len(excluded) != 10 or len(lookup) != 12636:
        raise ValueError("Changed pilot or archive scope")
    raw = list(csv_rows(frozen(components, proof["components"]), rd_sales.COLUMNS))
    if any(exchange(r["symbol"]) in excluded for r in raw if r["market"] == "CN"):
        raise ValueError("Reserved issuer in financial panel")
    panels = rd_sales.cohorts(raw)
    membership = {
        (year, r["symbol"]): classify(r["symbol"], year, lookup, pilot)
        for year in rd_lists.YEARS
        for r in panels["CN", year]
    }
    data, checks = rd_lists.evaluate(panels, membership)
    return {"annual": data, "checks": checks}


def verify(expected, actual):
    if type(expected) is dict and type(actual) is dict and expected.keys() == actual.keys():
        for key, val in expected.items():
            verify(val, actual[key])
    elif type(expected) is list and type(actual) is list and len(expected) == len(actual):
        for val, other in zip(expected, actual, strict=True):
            verify(val, other)
    elif type(expected) is float and type(actual) in (int, float):
        if not isclose(expected, actual, rel_tol=0, abs_tol=1e-9):
            raise ValueError("Independent calculations disagree")
    elif type(expected) != type(actual) or expected != actual:
        raise ValueError("Independent counts, schema or membership differ")


def benchmark(results, prior):
    for annual, ref in zip(results, prior[2:], strict=True):
        row = annual["accuracy"]["all"]
        if (annual["year"], annual["train"], row["formed"], row["observed"]) != (
            ref["year"],
            ref["train_n"],
            ref["formed"],
            ref["n"],
        ):
            raise ValueError("Old sales sample changed")
        verify(row["base"], 100 * ref["mae_history"])
        verify(row["error"], 100 * ref["mae_current"])


def render(annual):
    """Only expose the named aggregate years. Private membership digests stay local."""

    def rounded(v):
        if type(v) is dict:
            return {k: rounded(x) for k, x in v.items()}
        if type(v) is float:
            v = round(v, 9)
            return int(v) if v.is_integer() else v
        if type(v) is not int:
            raise ValueError("The annual panels must contain counts and rates only")
        return v

    return (
        "export const selection = "
        + json.dumps([rounded(r) for r in annual], indent=2, allow_nan=False, sort_keys=True)
        + ";\n"
    )


def main():
    from ..paths import RD_SELECTION

    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("components", "reports", "audit"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    proof = json.loads(RD_SELECTION.read_bytes())
    results = study(args.components, args.reports, proof)
    reference = (ROOT / "docs" / "sales-results.mjs").read_text(encoding="utf8").strip()
    benchmark(
        results["annual"],
        json.loads(reference.removeprefix("export const salesReview = ").removesuffix(";"))["CN"],
    )
    verify(results, json.loads(args.audit.read_bytes()))
    content = render(results["annual"])
    if sha256(content.encode()).hexdigest() != proof["chart"]:
        raise ValueError("Aggregate chart changed")
    print(content, end="")


if __name__ == "__main__":
    main()
