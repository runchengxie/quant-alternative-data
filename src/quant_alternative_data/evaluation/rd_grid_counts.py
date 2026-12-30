"""Measure agreement between two mechanical tests, preserving missing reports and pages."""

import json
from collections import Counter
from hashlib import sha256

from .rd_review import score
from .rd_text import locate

PAGE_KINDS = ("blank", "no_heading", "no_grid", "grid_miss", "found")
BASIC = {"page", "status", "context"}
POSITION = {"table", "header", "row", "name", "description"}


def positive(n):
    return type(n) is int and n > 0


def match(doc, receipt, reader):
    if not positive(receipt["pages"]) or any(
        receipt[key] != value
        for key, value in {"reader": reader, "sha256": doc["sha256"], "pages": int(doc["pages"])}.items()
    ):
        raise ValueError("Grid identity changed")
    status = receipt["status"]
    if status != "ok":
        if status not in {"timeout", "error"} or "checks" in receipt:
            raise ValueError("Inconsistent grid failure receipt")
        return {"failed": True, "witness": False, "uncertain": True, "same": False, "new_format": False}
    checks = receipt["checks"]
    if set(receipt) != {"sha256", "pages", "reader", "status", "checks"}:
        raise ValueError("Unexpected grid fields")
    if not checks or len(checks) != int(doc["pages"]):
        raise ValueError("Incomplete PDFium index")
    witnesses = set()
    uncertain = False
    for i, page in enumerate(checks, 1):
        kind = page["status"]
        if (
            kind not in PAGE_KINDS
            or type(page["context"]) is not bool
            or not positive(page["page"])
            or page["page"] != i
        ):
            raise ValueError("Malformed page or wrong page order")
        keys = BASIC.copy()
        if kind in {"no_grid", "grid_miss", "found"}:
            keys.add("tables")
            n = page["tables"]
            if type(n) is not int or (n != 0 if kind == "no_grid" else n <= 0):
                raise ValueError("Inconsistent table count")
        if kind == "found":
            keys.update(POSITION)
            if (
                not page["context"]
                or not all(positive(page[k]) for k in POSITION)
                or page["table"] > page["tables"]
                or page["header"] >= page["row"]
                or page["name"] == page["description"]
            ):
                raise ValueError("Invalid row witness")
            witnesses.add(i)
        if set(page) != keys:
            raise ValueError("Page includes unexpected evidence")
        if kind == "blank" and page["context"]:
            raise ValueError("Blank page with R&D text")
        uncertain |= kind == "blank"
    return {
        "failed": False,
        "witness": bool(witnesses),
        "uncertain": uncertain and not witnesses,
        "same": bool({doc["heading_page"], doc["nearby_page"]} & witnesses),
        "new_format": doc["outlook_page"] in witnesses,
    }


def cells(sample, observations):
    """Count documents with an observed grid in each original outcome."""
    result = {}
    for hit, name in ((True, "selected"), (False, "other")):
        rows = [observations[d["sample"]] for d in sample if d["positive"] == hit]
        result[name] = {
            "reports": len(rows),
            **{k: sum(r[k] for r in rows) for k in ("witness", "same", "new_format", "uncertain", "failed")},
        }
    rates = score(sample, {k: d["witness"] for k, d in observations.items()})
    # Report any program failures separately. Do not estimate rates as if
    # those documents had produced a negative result.
    if any(d["failed"] for d in observations.values()):
        return result
    result["grid_given_selected"] = [rates["precision"], *rates["precision_bounds"]]
    result["selected_given_grid"] = [rates["recall"], *rates["recall_bounds"]]
    return result


def encoded(row):
    return json.dumps(row, sort_keys=True, separators=(",", ":")).encode() + b"\n"


def grids(docs, sample, records, reader):
    rows = {}
    states = Counter()
    signature = sha256()
    strata = {}
    for d in sample:
        key = d["sample"]
        doc = docs[d["sha256"]]
        if d["pages"] != int(doc["pages"]) or key in rows or d["sha256"] != doc["sha256"]:
            raise ValueError("Changed review input")
        check = records[key]
        rows[key] = match(doc, check, reader)
        counts = strata.setdefault(d["stratum"], [0, 0, 0, 0])
        counts[0] += 1
        for i, name in enumerate(("witness", "uncertain", "new_format"), 1):
            counts[i] += rows[key][name]
        signature.update(encoded(check))
        for page in check.get("checks", []):
            states[page["status"]] += 1
        if check["status"] != "ok":
            states["failed"] += int(doc["pages"])
    if set(records) != set(rows):
        raise ValueError("Unrequested grid receipts")
    return {
        "outcomes": cells(sample, rows),
        "strata": strata,
        "pages": {k: states[k] for k in (*PAGE_KINDS, "failed")},
        "digest": signature.hexdigest(),
    }


def image_text(doc, records, worker):
    if doc["status"] != "blank" or len(records) != int(doc["pages"]):
        raise ValueError("Unexpected OCR input or missing page")
    pages = []
    for i, r in enumerate(records, 1):
        if (
            set(r) != {"sha256", "engine", "page", "text", "status", "chars"}
            or r["sha256"] != doc["sha256"]
            or r["engine"] != worker
            or not positive(r["page"])
            or r["page"] != i
        ):
            raise ValueError("Changed OCR identity")
        text = r["text"]
        if text is None:
            if r["status"] not in {"engine", "timeout"}:
                raise ValueError("Missing failed page status")
        elif not isinstance(text, str) or r["status"] != ("ok" if text.strip() else "empty"):
            raise ValueError("Text and OCR status disagree")
        if type(r["chars"]) is not int or r["chars"] != len("".join((text or "").split())):
            raise ValueError("Inconsistent OCR text length")
        pages.append(text if r["status"] == "ok" else None)
    return pages


def image_counts(docs, records, worker):
    blanks = sorted(k for k, d in docs.items() if d["status"] == "blank")
    if set(records) != set(blanks) or not blanks:
        raise ValueError("Include every blank document exactly once")
    status = Counter()
    signature = sha256()
    stats = Counter()
    for key in blanks:
        pages = image_text(docs[key], records[key], worker)
        for r in records[key]:
            status[r["status"]] += 1
            stats["thin"] += r["status"] == "ok" and r["chars"] < 40
            signature.update(encoded({k: v for k, v in r.items() if k != "engine"}))
        # Prevent the original whitespace rule from bridging across unread pages.
        sample = locate([p if p else "\ufffd" for p in pages])
        stats["any_text"] += any(pages)
        stats["partial"] += any(p is None for p in pages)
        stats["expense"] += sample["expense"]
        stats["literal"] += bool(sample["heading_page"])
        stats["original"] += bool(sample["heading_page"] or sample["nearby_page"])
        stats["other"] += bool(sample["outlook_page"])
    return {
        "documents": len(blanks),
        "pages": {k: status[k] for k in ("ok", "empty", "timeout", "engine")},
        **{k: stats[k] for k in ("thin", "any_text", "partial", "expense", "literal", "original", "other")},
        "digest": signature.hexdigest(),
    }
