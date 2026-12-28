"""Check a second pass over revenue components against the original layout and reference rows."""
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
import re
from unicodedata import normalize

from .income_check import cents

HEADER = ["sha256", "layout_sha256", "status", "page", "scale", "total_line", "total",
          "revenue_line", "revenue", "interest", "premium", "fees"]
SKIPPED = {"other_layout", "main_business", "no_total", "empty_revenue", "ambiguous", "unbalanced"}
LABELS = ("其中:营业收入", "利息收入", "已赚保费", "手续费及佣金收入")
PRINTED = re.compile(r"(?<!\S)(?:[-+]?|\()(?:\d{1,3}(?:,\d{3})+|\d+)\.\d{2}\)?(?=\s|$)")
NOTE = re.compile(r"\d{1,3}|\([一二三四五六七八九十百0-9]{1,5}\)|(?:[一二三四五六七八九十]{1,3}、){1,2}\d{1,3}")
TOTAL = re.compile(r"(?:一、)?营业总收入((?:[一二三四五六七八九十]{1,3}、){1,2}\d{1,3}(?:\(\d{1,3}\))?)?")


def _compact(text):
    return "".join(text.split())


def _value(match, scale):
    s = match.group()
    if s.startswith("(") != s.endswith(")"):
        raise ValueError("Incomplete signed amount")
    raw = "-" + s[1:-1] if s.startswith("(") else s
    return Decimal(raw.replace(",", "")).scaleb(scale)


def _number(value):
    if not re.fullmatch(r"-?[0-9]{1,22}(?:\.[0-9]{1,2})?", value):
        raise ValueError("Invalid component amount")
    return Decimal(value)


def _position(row, field, limit):
    if not re.fullmatch(r"[1-9][0-9]{0,6}", row[field]) or int(row[field]) > limit:
        raise ValueError("Invalid component coordinate")
    return int(row[field]) - 1


def validate(row, base, folder):
    """Verified totals are anchors, never replacements for a missing line."""
    if None in row or None in row.values() or any(
            row[k] != base[k] for k in HEADER[:2]):
        raise ValueError("Incomplete or out-of-order component receipt")
    if row["status"] in SKIPPED:
        if any(row[k] for k in HEADER[3:]):
            raise ValueError("Data on an unconfirmed component row")
        return None
    if (row["status"] != "balanced" or base["status"] != "candidate" or base["columns"] != "2"
            or not (row["page"] == base["page"] == base["heading_page"])
            or row["scale"] != base["scale"] or row["total_line"] != base["line"]
            or _number(row["total"]) != _number(base["amount"])):
        raise ValueError("Unverified consolidated total")
    source = folder / "layout" / (row["sha256"] + ".txt")
    if source.is_symlink() or source.parent.is_symlink():
        raise ValueError("Unexpected source link")
    data = source.read_bytes()
    if sha256(data).hexdigest() != row["layout_sha256"] or not data.endswith(b"\f"):
        raise ValueError("Changed source")
    pages = data.decode().split("\f")[:-1]
    lines = [normalize("NFKC", line).replace("−", "-")
             for line in pages[_position(row, "page", len(pages))].split("\n")]
    start = _position(row, "total_line", len(lines))
    block = [j for j in range(start + 1, min(start + 13, len(lines))) if lines[j].strip()][:5]
    if (len(block) != 5 or block[0] != _position(row, "revenue_line", len(lines))
            or not _compact(lines[block[-1]]).startswith("二、营业总成本")):
        raise ValueError("Unexpected income statement lines")
    notes = False
    for j in range(start, max(start - 13, -1), -1):
        title = _compact(lines[j])
        if "\t" in lines[j]:
            raise ValueError("Unstable header positions")
        if "附注" in title or "注释号" in title:
            notes = True
        if "合并利润表" in title or "合并损益表" in title:
            break
    scale = int(row["scale"])
    pair = list(PRINTED.finditer(lines[start]))
    if (len(pair) != 2 or _value(pair[0], scale) != _number(row["total"])
            or lines[start][pair[1].end():].strip() or lines[start][pair[0].end():pair[1].start()].strip()
            or pair[1].end() - pair[0].end() < 6):
        raise ValueError("Missing amount anchors")
    _value(pair[1], scale)
    title = TOTAL.fullmatch(_compact(lines[start][:pair[0].start()]))
    if not title or (title[1] and not notes):
        raise ValueError("Wrong total label or note")
    amounts = {}
    for j, label, field in zip(block[:4], LABELS, HEADER[8:], strict=True):
        line = lines[j]
        if "\t" in line:
            raise ValueError("Unstable component positions")
        if not row[field] and field != "revenue" and _compact(line) == label:
            continue
        values = list(PRINTED.finditer(line))
        if (len(values) not in (1, 2) or line[values[-1].end():].strip()
                or any(abs(v.end() - a.end()) > 1 for v, a in zip(values, pair))
                or _value(values[0], scale) != _number(row[field])):
            raise ValueError("Printed amount or column mismatch")
        title = _compact(line[:values[0].start()])
        if len(values) == 2:
            _value(values[1], scale)
            if line[values[0].end():values[1].start()].strip():
                raise ValueError("Text between amount columns")
        if not (title == label or notes and title.startswith(label) and NOTE.fullmatch(title[len(label):])):
            raise ValueError("Wrong component label")
        amounts[field] = _number(row[field])
    if sum(amounts.values()) != _number(row["total"]):
        raise ValueError("Amounts do not reconcile")
    return amounts["revenue"], _number(row["total"])


def _same_row(records, day, observed):
    if len({r["ts_code"] for r in records}) != 1:
        return False
    current = [r for r in records if r["report_type"] == "1"]
    for name, value in zip(("revenue", "total_revenue"), observed, strict=True):
        if {cents(r[name]) for r in current if r[name]} != {value}:
            return False
    return any(r["f_ann_date"] == day and r["revenue"] and r["total_revenue"] for r in current)


def assess(path, folder, rows, readings, index, published):
    """Check every receipt. Count each original gap once, including unusable layouts."""
    earlier = {(doc["sha256"], field): state for doc, field, _, state in rows}
    earlier.update({(doc["sha256"], field): state for doc, field, _, state in readings})
    totals = [(doc, row) for doc, field, row, _ in rows if field == "total_revenue"]
    if path.is_symlink() or len({doc["sha256"] for doc, _ in totals}) != len(totals):
        raise ValueError("Invalid component inputs")
    queue, crosscheck = Counter(), Counter()
    with path.open(newline="", encoding="utf-8") as stream:
        parts = csv.DictReader(stream)
        if parts.fieldnames != HEADER:
            raise ValueError("Wrong component header")
        for (doc, total), row in zip(totals, parts, strict=True):
            values = validate(row, total, folder)
            state = row["status"]
            if values is not None:
                records = index.get((doc["code"], doc["year"] + "1231"), [])
                ok = _same_row(records, published(doc), values)
                state = "confirmed" if ok else "reference_check"
                crosscheck[state] += 1
            key = doc["sha256"]
            if (doc["group"] in {"both", "income"} and earlier[key, "revenue"] != "same"
                    and earlier[key, "total_revenue"] == "same"):
                queue[state] += 1
    return {"queue": queue, "crosscheck": crosscheck}
