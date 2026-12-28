"""Reconcile the second reading of the remaining statement fields with the original queue."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from io import StringIO
import re

from .statement_check import FIELDS

HEADER = ["sha256", "year", "field", "prior", "status", "heading_page", "value_page",
          "unit_page", "currency", "scale", "displayed"]
AUDIT = ["sha256", "year", "field", "status", "amount", "step"]

# Only the recorded follow-up may feed the public edition. Local experiments remain separate.
PUBLISHED = {
    "parts": "769761ef592c87909706a43b00c921533c1820a2925ac6a1d20d2f8d313fb628",
    "revenue_export": "855ea23f31c2c83a587c4633362292dc52f1730230c0f2bb63c8bc4a46258c33",
    "income": "38c6d7bbf53cbe0d79f33da58194c0a652c6f25f07ff58e22e90d23efa551ced",
    "balancesheet": "9a7afc0f30f4ed5f64e3d2c8d3291c8b3ad6d4a7d7a6354009e09bcfe56dd67d",
    "cashflow": "a9df9f5f226689a3d24179eb330df8d00d0a3805074d35c1542929ccb37e0f70",
    "manifest": "923d89be39f64222dc657d39dbdc7af3782961335a11082bb66e3ce71dfacc83",
    "candidates": "c1a1fb86ec563f304643c9d3fbfcde0e1c2a46b811f6931ba58714c8964b6ebd",
    "visual": "a3b3c7e19c9e1400fc238eb379cd2c87a3316359b27425593771e37ee77f9961",
    "readings": "6a648c18eb47789e3b0731269a2e787456d349a88a5e49711ec5f5e2891cd35d",
    "page_check": "31ec9d0ef8f6da40387d510723b46460386bf1915588d62b9cfb5de1bb947364",
}


def pending(rows, visual, page_counts, has_reference):
    """Use the same 70 filings. Never reconsider an amount or a previous visual reading."""
    earlier = {(doc["sha256"], field) for doc, field, *_ in visual}
    queue = {}
    for doc, field, record, status in rows:
        key = doc["sha256"], field
        if (doc["group"] in ("both", "statements") and field in FIELDS and key not in earlier
                and status in ("no_heading", "empty_text", "row") and has_reference(doc, field)):
            if record["status"] != status or key in queue:
                raise ValueError("Inconsistent earlier result")
            queue[key] = (doc, status, page_counts[key[0]])
    return queue


def _index(data, columns):
    reader = csv.DictReader(StringIO(data.decode("utf-8"), newline=""), strict=True)
    if reader.fieldnames != columns:
        raise ValueError("Check reading columns")
    result = {}
    for row in reader:
        key = (row["sha256"], row["field"])
        if key in result or None in row or None in row.values():
            raise ValueError("Duplicate or malformed reading")
        result[key] = row
    return result


def _values(row, pages):
    """Return yuan and displayed precision only when the statement is unambiguous."""
    def page(key):
        text = row[key]
        if not re.fullmatch("[1-9][0-9]{0,4}", text) or int(text) > pages:
            raise ValueError("Physical page out of range")
        return int(text)

    heading = page("heading_page")
    if row["status"] == "scope":
        if any(row[key] for key in HEADER[6:]):
            raise ValueError("No confirmed scope")
        return None
    value, unit = page("value_page"), page("unit_page")
    if (row["status"] not in ("consolidated", "caption") or not heading <= value <= heading+2
            or not heading <= unit <= value+1 or row["currency"] != "CNY"
            or row["scale"] not in ("0", "3", "4", "6")
            or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,15})(?:\.[0-9]{1,2})?", row["displayed"])):
        raise ValueError("Check statement, unit or amount")
    if row["status"] == "caption":
        return None
    amount = Decimal(row["displayed"])
    if amount.is_zero():  # BigDecimal keeps the scale but has no negative zero.
        amount = amount.copy_abs()
    scale = int(row["scale"])
    return amount.scaleb(scale), Decimal(1).scaleb(scale + amount.as_tuple().exponent)


def reconcile(readings, audit, expected, compare):
    """Both readers must cover the same missing keys before checking reference values."""
    original, checked = _index(readings, HEADER), _index(audit, AUDIT)
    if not expected or expected.keys() != original.keys() or original.keys() != checked.keys():
        raise ValueError("Check missing and extra readings")
    compared = []
    for key, (doc, prior, pages) in expected.items():
        row, java = original[key], checked[key]
        if (row["prior"] != prior or row["year"] != doc["year"] or java["year"] != row["year"]
                or row["status"] != java["status"]):
            raise ValueError("Wrong prior, period or evidence status")
        values = _values(row, pages)
        pair = tuple(format(x, "f") for x in values) if values else ("", "")
        if (java["amount"], java["step"]) != pair:
            raise ValueError("Printed amount or precision disagrees with Java")
        compared.append((doc, key[1], values, row["status"]))
    fields = defaultdict(Counter)
    details = []
    for doc, field, values, status in compared:
        outcome = compare(doc, field, *values) if values else status
        fields[field][outcome] += 1
        details.append(dict(sha256=doc["sha256"], field=field, outcome=outcome))
    return dict(documents=len({key[0] for key in expected}), fields=fields, review=details)


def public_counts(result, fingerprints, remaining):
    labels = {"same", "scope", "caption"}
    if (not PUBLISHED.items() <= fingerprints.items() or result["documents"] != 28
            or set(remaining) != set(FIELDS)
            or set(result["fields"]) != set(FIELDS) or sum(remaining.values()) != 109):
        raise ValueError("Unexpected statement page study")
    fields = {}
    for key in FIELDS:
        row = result["fields"][key]
        if (set(row) - labels or any(type(n) is not int or n < 0 for n in row.values())
                or sum(row.values()) != remaining[key]):
            raise ValueError("Review the new statement page outcomes")
        fields[key] = {label: row.get(label, 0) for label in labels}
    return {"documents": result["documents"], "fields": fields}
