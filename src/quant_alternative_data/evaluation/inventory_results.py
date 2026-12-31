"""Compare results announcements with later annual reports and replay the inventory screen offline."""
import argparse
from contextlib import nullcontext
import csv
from datetime import date
from fractions import Fraction
import json
from statistics import median
import sys

from ..paths import INVENTORY_RESULTS
from . import inventory
from .audit_values import signature
from .rd_cases import panel_script

COLUMNS = ("id,end,dated,unit,sales,cost,inventory,finished,work,materials,"
           "income_page,inventory_page,date_page,policy_page,url")
# Reviewed editions and page references, including the local annual date. Exclude the amounts:
# a discrepancy must survive comparison, even when it changes an assignment.
LOCATORS = "id end dated income_page inventory_page date_page policy_page url".split()
REVIEWED = "08d5cc2c55957ece8270437ce40c89f16064fa1f4699407face5efd5b5427b7e"
OUTPUT = ("dated", "published", "lead", "sales", "cost", "stock", "finished", "work", "materials",
          "match", "group", "annualGroup", "phase", "outcome", "releaseOutcome")


def review(source, books):
    releases = inventory.records(source, COLUMNS)
    anchors, data = [], {}
    for name in inventory.FIRMS:
        book = books[name]
        rows = []
        for i, report in enumerate(book["rows"]):
            row = next(releases, None)
            if not row or (row["id"], row["end"], row["unit"]) != (name, report["end"], book["unit"]):
                raise ValueError("Check issuer, fiscal close, order and printed unit")
            anchors.append("\t".join([*(row[k] for k in LOCATORS), report["published"], row["unit"]]))
            dated = date.fromisoformat(row["dated"])
            end = date.fromisoformat(row["end"])
            if not end < dated < end.replace(year=end.year + 1):
                raise ValueError("Check the date printed on the results announcement")
            age = (date.fromisoformat(report["published"]) - dated).days
            stock = inventory.read_stock(row, name)
            components = stock.pop("components", {})
            result = dict(end=row["end"], dated=row["dated"], published=report["published"], lead=age,
                          sales=inventory.amount(row["sales"]), cost=inventory.amount(row["cost"]),
                          **stock, **components, url=row["url"], datePage=inventory.amount(row["date_page"]),
                          incomePage=inventory.amount(row["income_page"]),
                          inventoryPage=inventory.amount(row["inventory_page"]))
            if bool(row["policy_page"]) != ("note" in report):
                raise ValueError("Check the accounting change against its annual reference")
            if row["policy_page"]:
                result["policyPage"] = inventory.amount(row["policy_page"])
            result["match"] = (all(result[k] == report[k] for k in ("sales", "cost", "stock"))
                               and components == report.get("components", {}))
            # Assign all six middle closes before consulting any policy or next-year information.
            if 0 < i < len(book["rows"]) - 1:
                result["group"] = inventory.movement(rows[-1], result)
                result["annualGroup"] = inventory.movement(book["rows"][i-1], report)
                if report["phase"] == "paired":
                    result["outcome"] = report["outcome"]
            result["phase"] = report["phase"]
            rows.append(result)
        # Keep this separate from assignment. Never use next year's announcement to construct a group.
        for current, following in zip(rows, rows[1:]):
            if current["phase"] == "paired":
                growth = following["sales"] > current["sales"]
                held = Fraction(following["cost"], following["sales"]) <= Fraction(current["cost"], current["sales"])
                current["releaseOutcome"] = (("neither", "margin"), ("sales", "both"))[growth][held]
        data[name] = dict(unit=book["unit"], rows=rows)
    if next(releases, None) is not None or signature(anchors) != REVIEWED:
        raise ValueError("Check the reviewed date, PDF edition, pages and row count")
    return data


def load():
    with INVENTORY_RESULTS.open(encoding="utf8", newline="") as source:
        return review(source, inventory.load())


def timing(rows):
    leads = [r["lead"] for r in rows]
    return dict(total=len(rows), earlier=sum(n > 0 for n in leads),
                identical=sum(r["match"] for r in rows),
                earlierIdentical=sum(r["match"] and r["lead"] > 0 for r in rows),
                minimum=min(leads), median=median(leads), maximum=max(leads))


def counts(rows):
    observed = [r["outcome"] for r in rows if "outcome" in r]
    joint = observed.count("both")
    return dict(total=len(rows), comparable=len(observed), sales=joint + observed.count("sales"),
                joint=joint, upper=joint + len(rows) - len(observed))


def summary(data):
    rows = [r for book in data.values() for r in book["rows"]]
    cases = [r for r in rows if "group" in r]
    return dict(all=timing(rows), firms={name: timing(book["rows"]) for name, book in data.items()},
                changes=sum(r["group"] != r["annualGroup"] for r in cases),
                outcomeChanges=sum(r["outcome"] != r["releaseOutcome"] for r in cases if "outcome" in r),
                build=counts([r for r in cases if r["group"] == "both"]),
                other=counts([r for r in cases if r["group"] != "both"]))


def script(data):
    return panel_script("inventoryResults", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", metavar="AUDIT.csv", help="Check the Java results first. Use - for stdin.")
    parser.add_argument("--summary", action="store_true", help="Show counts instead of the Pages module.")
    args = parser.parse_args()
    try:
        data = load()
        if args.verify:
            reader = nullcontext(sys.stdin) if args.verify == "-" else open(args.verify, encoding="utf8", newline="")
            with reader as audit:
                inventory.verify(data, audit, OUTPUT)
        print(json.dumps(summary(data), indent=2) + "\n" if args.summary else script(data), end="")
    except (ValueError, csv.Error, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
