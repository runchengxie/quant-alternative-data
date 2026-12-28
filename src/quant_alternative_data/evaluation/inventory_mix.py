"""Check inventory movements and the disclosed order and sales series. The study is retrospective."""
import argparse
from contextlib import nullcontext
import csv
import json
import sys

from ..paths import ADVANTEST_ORDERS, INVENTORY_NOTES
from . import inventory
from .inventory import amount, records
from .rd_cases import panel_script

NOTES = "id,end,source,page,finished,work,materials,combined,parts,other,allowance,charge,charge_page,transfer,opening"
SALES = "end,orders,backlog,orders_page,systems,mechatronics,services,elimination,sales_page"
OUTPUT = ("finished,inputs,rest,rounding,allowance,charge,transfer,orders,backlog,systems,delta_total,"
          "delta_finished,delta_inputs,delta_rest,delta_rounding,larger,group,outcome,average_up").split(",")
RESULTS = {
    2021: ("2022-03-22", "https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2022/03/31/1-55-53/ANNUAL%20RESULTS%20ANNOUNCEMENT%20FOR%20THE%20YEAR%20ENDED%20DECEMBER%2031%2C%202021.pdf"),
    2022: ("2023-03-24", "https://ir.mi.com/system/files-encrypted/nasdaq_kms/assets/2023/03/24/7-36-47/HKEX-EPS_20230324_10644396_0.PDF"),
}


def fields(record, expected, exempt):
    """Preserve the distinction between an omitted amount and a printed number."""
    if {k for k, v in record.items() if v} - set(exempt) != set(expected):
        raise ValueError("Unexpected disclosure scope")
    return {k: amount(record[k]) for k in expected}


def activity(sales, current):
    if not sales or sales["end"] != current["end"]:
        raise ValueError("Missing or misplaced sales statement")
    year = current["reportYear"]
    scope = ["systems", "mechatronics", "services", "sales_page", "orders_page"]
    if year <= 2022:
        scope.extend(("orders", "backlog"))
    result = fields(sales, scope, ("end", "elimination"))
    elim = sales["elimination"]
    if year < 2024:
        if not elim.startswith("-"):
            raise ValueError("Missing sales elimination")
        result["elimination"] = -amount(elim[1:])
    elif elim:
        raise ValueError("Keep the reported dash blank")
    if sum(result[k] for k in ("systems", "mechatronics", "services")) + result.get("elimination", 0) != current["sales"]:
        raise ValueError("Sales do not reconcile to group revenue")
    return result


def reconcile(raw, name, current, last):
    year = current["reportYear"]
    if not raw or (raw["id"], raw["end"]) != (name, current["end"]):
        raise ValueError("Missing or misplaced note")
    kind = "face" if name == "electron" else "results" if name == "xiaomi" and year in RESULTS else "note"
    if raw["source"] != kind:
        raise ValueError("Check which statement contains the figures")
    scope = ["charge", "charge_page"]
    if name == "lenovo":
        scope = ["page", "finished", "combined", "parts"]
        if year <= 2019:
            scope.append("charge_page")
        if year == 2018:
            scope.append("charge")
    elif kind != "face":
        scope.extend(("page", "finished", "work", "materials"))
    if name == "xiaomi":
        scope.extend(("parts", "other", "allowance"))
        if not last:
            scope.append("opening")
        if year != 2021:
            scope.append("transfer")
    r = dict(end=current["end"], source=kind, total=current["stock"])
    r.update(fields(raw, scope, ("id", "end", "source")))
    if kind == "face":
        r.update(current["components"], page=current["inventoryPage"])
    if kind == "results":
        r["dated"], r["url"] = RESULTS[year]
        if not current["end"] < r["dated"] <= current["published"]:
            raise ValueError("The results must precede the full report")
    if "transfer" in r:
        opening = last["allowance"] if last else r.pop("opening")
        if opening + r["charge"] - r["transfer"] != r["allowance"]:
            raise ValueError("Check the provision movement")
    r["inputs"] = r["combined"] if name == "lenovo" else r["work"] + r["materials"]
    r["rest"] = r.get("parts", 0) + r.get("other", 0) - r.get("allowance", 0)
    r["rounding"] = r["total"] - r["inputs"] - r["finished"] - r["rest"]
    if not 0 <= r["rounding"] <= (2 if name == "nintendo" else 0):
        raise ValueError("The categories do not reconcile to reported stock")
    if last and not inventory.broke(current):
        for k in ("total", "finished", "inputs", "rest", "rounding"):
            r["delta_" + k] = r[k] - last[k]
    if current["phase"] == "paired":
        r.update(group=current["group"], outcome=current["outcome"])
        if r["delta_total"] > 0:
            f, u = r["delta_finished"], r["delta_inputs"]
            r["larger"] = "equal" if f == u else "finished" if f > u else "inputs"
            if "average_up" in current:
                r["average_up"] = current["average_up"]
    return r


def review(details, business, original):
    notes = records(details, NOTES)
    sales = records(business, SALES)
    result = {}
    for name, firm in original.items():
        rows = []
        for current in firm["rows"]:
            entry = reconcile(next(notes, None), name, current, rows[-1] if rows else None)
            if name == "advantest":
                entry.update(activity(next(sales, None), current))
            rows.append(entry)
        result[name] = dict(ticker=firm["ticker"], rows=rows)
    if next(notes, None) is not None or next(sales, None) is not None:
        raise ValueError("Unexpected extra year")
    return result


def load(original=None):
    """Reconcile against the caller's checked register or read it once here."""
    with INVENTORY_NOTES.open(encoding="utf8", newline="") as source, ADVANTEST_ORDERS.open(
            encoding="utf8", newline="") as sales:
        return review(source, sales, inventory.load() if original is None else original)


def summary(data):
    """Count sales up with non-decreasing gross margin, under four explicitly separate screens."""
    result = {}
    for basis in ("closing", "common", "average", "amount"):
        groups = {"finished": [], "inputs": [], "equal": []}
        for name, firm in data.items():
            for r in firm["rows"]:
                if "larger" not in r:
                    continue
                if basis in ("closing", "common") and r["group"] != "both":
                    continue
                if basis == "common" and "average_up" not in r:
                    continue
                if basis == "average" and not r.get("average_up"):
                    continue
                groups[r["larger"]].append((name, r["end"], r["outcome"]))
        result[basis] = {k: [sum(outcome == "both" for _, _, outcome in rows), len(rows)] for k, rows in groups.items()}
    return result


def script(data):
    return panel_script("inventoryNotes", data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", metavar="AUDIT.csv", help="Compare the Java rows first. Use - for stdin.")
    parser.add_argument("--summary", action="store_true", help="Print outcome counts instead of the Pages module.")
    args = parser.parse_args()
    try:
        data = load()
        if args.verify:
            audit = nullcontext(sys.stdin) if args.verify == "-" else open(args.verify, encoding="utf8", newline="")
            with audit as source:
                inventory.verify(data, source, OUTPUT)
        print(json.dumps(summary(data), indent=2) + "\n" if args.summary else script(data), end="")
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
