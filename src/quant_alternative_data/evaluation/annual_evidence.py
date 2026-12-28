"""Export reviewed inventory and order summaries to a private Research Desk ledger, offline."""

import argparse
import csv
import json

from . import inventory, inventory_mix


NAMES = {"nintendo": "Nintendo", "electron": "Tokyo Electron", "advantest": "Advantest",
         "lenovo": "Lenovo", "xiaomi": "Xiaomi"}


def claim(name, issuer, report, series, kind, product, unit, page, assertion, *, event=None, detail=""):
    """Cite the edition used for the figures. A local filing date cannot time-stamp a copy."""
    if type(page) is not int or page < 1:
        raise ValueError("Expected a one-based PDF page")
    note = f"Local filing date {report['published']}. No receipt time. Summary of reviewed figures."
    if "document" in report:
        note += f" HKEX filing {report['document']}. Page refers to the issuer copy."
    if series == "inventory" and "note" in report:
        note += f" Check the accounting change on PDF p. {report['note']['page']} before comparing balances."
    fields = ["issuer", "product", "kind", "assertion"]
    if event is not None:
        fields.append("event")
    if unit is not None:
        fields.append("unit")
    proof = dict(fields=fields, medium="summary", stance="support",
                 source=report["url"], location=f"PDF p. {page}",
                 excerpt=f"{NAMES[name]} ({issuer}) · {product}. {assertion}{detail}", quote=assertion,
                 published=None, publication_precision="unknown", first_seen=None)
    return dict(id=f"annual.{issuer}.{report['end']}.{series}", version=1,
                issuer=issuer, product=product, kind=kind, unit=unit, event=event,
                assertion=assertion, note=note, effective=None, evidence=[proof])


def balance(name, issuer, annual, unit):
    end = annual["end"]
    detail = ""
    if "components" in annual:
        parts = annual["components"]
        detail = (f" Sum of finished goods including merchandise {parts['finished']}, "
                  f"work in progress {parts['work']} and materials {parts['materials']} ({unit}).")
    return claim(name, issuer, annual, "inventory", "inventory_balance", "Consolidated inventory",
                 unit, annual["inventoryPage"], f"Closing inventory on {end} was {annual['stock']} {unit}.",
                 event=dict(start=end, end=end, precision="day"), detail=detail)


def orders(issuer, annual, detail, unit):
    end = annual["end"]
    # Keep the same series identifier even when the report stops disclosing amounts.
    supplied = {"orders", "backlog"}.intersection(detail)
    expected = {"orders", "backlog"} if annual["reportYear"] <= 2022 else set()
    if supplied != expected:
        raise ValueError("Inconsistent orders and backlog disclosure")
    if supplied:
        kind = "orders_backlog"
        text = (f"Orders for the year ended {end} were {detail['orders']} {unit}. "
                f"Backlog at the close was {detail['backlog']} {unit}.")
    else:
        kind, unit = "orders_omitted", None
        text = f"The report for the year ended {end} omits order and backlog amounts."
    return claim("advantest", issuer, annual, "orders", kind, "Orders and backlog",
                 unit, detail["orders_page"], text)


def batch(books, details):
    """Select only same-report facts from the validated tables, never subsequent outcomes."""
    if books.keys() != details.keys() or books.keys() != NAMES.keys():
        raise ValueError("Expected the same five reviewed issuers")
    rows = []
    for name in inventory.FIRMS:
        firm, notes = books[name], details[name]
        if firm["ticker"] != notes["ticker"]:
            raise ValueError("Mismatched ticker")
        issuer = f"{firm['market']}.{firm['ticker']}"
        for report, detail in zip(firm["rows"], notes["rows"], strict=True):
            if (report["end"], report["stock"]) != (detail["end"], detail["total"]):
                raise ValueError("Mismatched fiscal close or inventory amount")
            rows.append(balance(name, issuer, report, firm["unit"]))
            if name == "advantest":
                rows.append(orders(issuer, report, detail, firm["unit"]))
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate annual claim")
    return dict(schema="company-events.v1", claims=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        books = inventory.load()
        result = batch(books, inventory_mix.load(books))
    except (ValueError, KeyError, OSError, csv.Error):
        parser.error("Check the reviewed annual register, inventory notes and orders before exporting.")
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
