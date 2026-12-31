"""Compare changes in inventory with the following accounts. Print the Pages module or a count table."""
import argparse
from collections import Counter
from contextlib import nullcontext
import csv
from fractions import Fraction
import json
from math import isclose
import re
import sys

from ..paths import INVENTORY, INVENTORY_CHANGES, RD_ANNUAL
from . import rd_annual
from .rd_cases import panel_script

FIRMS = ("nintendo", "electron", "advantest", "lenovo", "xiaomi")
FACTS = "id,end,sales,cost,gross,inventory,finished,work,materials,income_page,inventory_page,report"
CHANGES = "id,end,page,transition,inventory,finished,work,sales,cost"
RESULTS = ("stock", "days", "average", "margin", "phase", "group", "average_up", "outcome",
           "growth", "margin_change", "days_fell", "prior_basis_days", "prior_basis_margin")
NOTES = {
    ("electron", "2022-03-31"): ("break", {"finished", "work", "sales", "cost"}),
    ("advantest", "2019-03-31"): ("break", {"inventory"}),
    ("nintendo", "2022-03-31"): ("minor", set()),
    ("lenovo", "2019-03-31"): ("minor", set()),
}
MI_PATHS = (
    "2021/07/27/4-59-41/2018%20AR.pdf", "2021/07/20/11-34-00/2019_AR_E.pdf",
    "2021/07/20/12-08-39/annual_report_2020_e.pdf", None,
    "2023/04/26/9-07-43/2022%20Annual%20Report_CHN.pdf", "2024/04/25/5-36-08/2023%20Annual%20Report.pdf",
    "2025/04/24/5-27-15/%E8%8B%B1%E6%96%87.pdf", "2026/04/28/5-29-08/Xiaomi%202025%20AR_EN.pdf",
)


def source_url(name, year):
    """Only allow the two issuer archives and their reviewed editions. Japan uses the earlier register."""
    if name == "xiaomi":
        if year == 2021:
            return "https://ir.mi.com/static-files/b85f34c0-0010-4a8c-94b9-269d8cd4eca4"
        return "https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/" + MI_PATHS[year - 2018]
    if name == "lenovo":
        return f"https://doc.irasia.com/listco/hk/lenovo/annual/{year}/ar{year}.pdf"
    return ""


def amount(value):
    if not re.fullmatch("[1-9][0-9]{0,14}", value):
        raise ValueError("Use positive integers in the printed unit")
    return int(value)


def records(file, header):
    reader = csv.DictReader(file, strict=True)
    if reader.fieldnames != header.split(","):
        raise ValueError("Unexpected inventory header")
    for item in reader:
        if None in item or None in item.values():
            raise ValueError("Malformed row")
        yield item


def changes(file):
    notes = {}
    for row in records(file, CHANGES):
        key = row["id"], row["end"]
        if key not in NOTES or key in notes:
            raise ValueError("Unexpected or repeated accounting note")
        effects = {}
        for field in ("inventory", "finished", "work", "sales", "cost"):
            if value := row[field]:
                if field in ("inventory", "finished"):
                    if not value.startswith("-"):
                        raise ValueError("Expected an inventory reduction")
                    effects[field] = -amount(value[1:])
                else:
                    effects[field] = amount(value)
        if (row["transition"], set(effects)) != NOTES[key]:
            raise ValueError("Check the scope of the accounting change")
        notes[key] = dict(page=amount(row["page"]), transition=row["transition"], effects=effects)
    if notes.keys() != NOTES.keys():
        raise ValueError("Missing accounting note")
    return notes


def register():
    with RD_ANNUAL.open(encoding="utf8", newline="") as source:
        return rd_annual.review(records(source, ",".join(rd_annual.FIELDS)), rd_annual.reference())


def read_stock(row, name):
    """Read the same balance sheet lines in both releases and filings."""
    pieces = {k: amount(row[k]) for k in ("finished", "work", "materials") if row[k]}
    if name == "electron":
        if len(pieces) != 3 or row["inventory"]:
            raise ValueError("Use all three inventory components, without a duplicate total")
        return dict(stock=sum(pieces.values()), components=pieces)
    if pieces:
        raise ValueError("Use only reported consolidated inventory")
    return dict(stock=amount(row["inventory"]))


def read_year(row, name, ref, note):
    if not row or (row["id"], row["end"], amount(row["sales"])) != (name, ref["end"], ref["sales"]):
        raise ValueError("Check the issuer, fiscal close and revenue against the original register")
    if row["report"] != source_url(name, ref["reportYear"]):
        raise ValueError("Use the matching issuer archive and year")
    entry = {k: ref[k] for k in ("end", "reportYear", "published", "sales", "document") if k in ref}
    entry.update(url=row["report"] or ref["url"], cost=amount(row["cost"]), gross=amount(row["gross"]),
                 inventoryPage=amount(row["inventory_page"]), incomePage=amount(row["income_page"]))
    sales, cost = entry["sales"], entry["cost"]
    if abs(sales - cost - entry["gross"]) > (0 if "document" in entry else 1):
        raise ValueError("Gross profit fails the printed-unit check")
    entry.update(read_stock(row, name))
    if note:
        entry["note"] = note
        effect = note["effects"]
        if "cost" in effect:
            old_cost, old_sales = cost - effect["cost"], sales - effect["sales"]
            old_stock = entry["stock"] - effect["finished"] - effect["work"]
            if min(old_stock, old_cost, old_sales) <= 0:
                raise ValueError("Check the disclosed bridge to the earlier basis")
            entry.update(prior_basis_days=365 * old_stock / old_cost,
                         prior_basis_margin=100 * (old_sales - old_cost) / old_sales)
    return entry


def broke(year):
    return year.get("note", {}).get("transition") == "break"


def movement(prior, current):
    amount_up = current["stock"] > prior["stock"]
    days_up = Fraction(current["stock"], current["cost"]) > Fraction(prior["stock"], prior["cost"])
    return (("neither", "days"), ("amount", "both"))[amount_up][days_up]


def classify(years):
    """Compare fractions, retaining each usable side of a window even if the other side breaks."""
    days = [Fraction(365 * r["stock"], r["cost"]) for r in years]
    margins = [100 - Fraction(100 * r["cost"], r["sales"]) for r in years]
    averages = [None] + [None if broke(r) else Fraction(365 * (p["stock"] + r["stock"]), 2 * r["cost"])
                         for p, r in zip(years, years[1:])]
    for i, r in enumerate(years):
        first, last = i == 0, i == len(years) - 1
        r.update(days=float(days[i]), margin=float(margins[i]))
        r["phase"] = ("first" if first else "pending" if last else "policy"
                      if broke(r) or broke(years[i + 1]) else "paired")
        if averages[i] is not None:
            r["average"] = float(averages[i])
            r["group"] = movement(years[i - 1], r)
            if averages[i - 1] is not None:
                r["average_up"] = averages[i] > averages[i - 1]
        if not last and not broke(years[i + 1]):
            delta = years[i + 1]["sales"] - r["sales"]
            change = margins[i + 1] - margins[i]
            r.update(growth=100 * delta / r["sales"], margin_change=float(change),
                     days_fell=days[i + 1] < days[i],
                     outcome=(("neither", "margin"), ("sales", "both"))[delta > 0][change >= 0])


def review(inventory, policy, books):
    notes = changes(policy)
    rows = records(inventory, FACTS)
    data = {}
    for name in FIRMS:
        book = books[name]
        years = [read_year(next(rows, None), name, ref, notes.get((name, ref["end"]))) for ref in book["rows"]]
        classify(years)
        data[name] = dict(market=book["market"], ticker=book["ticker"], unit=book["unit"], rows=years)
    if next(rows, None) is not None:
        raise ValueError("Extra fiscal year")
    return data


def load():
    with INVENTORY.open(encoding="utf8", newline="") as source, INVENTORY_CHANGES.open(
            encoding="utf8", newline="") as policy:
        return review(source, policy, register())


def paired(data):
    for name, firm in data.items():
        for r in firm["rows"]:
            if r["phase"] == "paired":
                yield name, r


def summary(data):
    result = {}
    samples = list(paired(data))
    for key in ("both", "amount", "days", "neither"):
        rows = [row for _, row in samples if row["group"] == key]
        result[key] = dict(count=len(rows), outcomes=Counter(row["outcome"] for row in rows),
                           days_fell=sum(row["days_fell"] for row in rows),
                           all_three=sum(row["days_fell"] and row["outcome"] == "both" for row in rows))
    averages = [row for _, row in samples if "average_up" in row]
    result["changes"] = [(name, r["reportYear"]) for name, r in samples if "average_up" in r
                         and r["average_up"] != (r["group"] in ("both", "days"))]
    result["comparable"] = len(averages)
    for basis in ("closing", "average"):
        buckets = {True: [], False: []}
        for row in averages:
            stock_up = row["group"] in ("both", "amount")
            days_up = row["group"] in ("both", "days") if basis == "closing" else row["average_up"]
            buckets[stock_up and days_up].append(row["outcome"] == "both")
        result[basis] = [[sum(rows), len(rows)] for rows in buckets.values()]
    for exclude in ("none", *FIRMS, "xiaomi2019"):
        keep = [row for name, row in samples if exclude not in (name, name + str(row["reportYear"]))]
        for k in (True, False):
            group = [row for row in keep if (row["group"] == "both") == k]
            result.setdefault("exclude", {}).setdefault(exclude, []).append(
                [sum(row["outcome"] == "both" for row in group), len(group)])
    return result


def verify(data, source, results=RESULTS):
    rows = records(source, ",".join(("id", "end", *results)))
    for name, book in data.items():
        for r in book["rows"]:
            audit = next(rows, None)
            if not audit or (audit["id"], audit["end"]) != (name, r["end"]):
                raise ValueError("Missing or misplaced audit result")
            for k in results:
                value, printed = r.get(k), audit[k]
                if isinstance(value, float):
                    ok = isclose(float(printed), value, rel_tol=0, abs_tol=1e-10)
                else:
                    ok = printed == ("" if value is None else str(value).lower())
                if not ok:
                    raise ValueError(f"Check {name} {r['end']} {k}")
    if next(rows, None) is not None:
        raise ValueError("Unexpected extra result")


def script(data):
    return panel_script("inventory", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", metavar="AUDIT.csv", help="Check every Java row first. Use - for stdin.")
    parser.add_argument("--summary", action="store_true", help="Show counts instead of the Pages module.")
    args = parser.parse_args()
    try:
        data = load()
        if args.verify:
            audit = nullcontext(sys.stdin) if args.verify == "-" else open(args.verify, encoding="utf8", newline="")
            with audit as source:
                verify(data, source)
        print(json.dumps(summary(data), indent=2) + "\n" if args.summary else script(data), end="")
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
