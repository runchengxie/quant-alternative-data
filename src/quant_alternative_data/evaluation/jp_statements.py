"""Cross-read a small fixed EDINET pilot. Do not import the optional reader for other tasks."""

import csv
import re
from collections import Counter
from hashlib import sha256
from importlib.metadata import version

TARGETS = {
    "assets": ("Assets", "Instant"),
    "profit": ("ProfitLoss", "Duration"),
    "cash": ("NetCashProvidedByUsedInOperatingActivities", "Duration"),
}
COLUMNS = [
    "doc",
    "standard",
    "consolidated",
    "assets",
    "assets_decimals",
    "profit",
    "profit_decimals",
    "cash",
    "cash_decimals",
]


def statement(report, entries):
    """Accept repeated equal figures only within one fact, date, precision and scope."""
    if len(entries) != 1:
        raise ValueError("Expected one public document")
    name, raw = entries[0]["filename"], entries[0]["data"]
    if f"_{report['issuer']}-" not in name or f"_{report['end']}_" not in name:
        raise ValueError("Unexpected instance name")
    dei = {}
    for r in raw:
        field = r["要素ID"]
        if (
            r["コンテキストID"] == "FilingDateInstant"
            and field.startswith("jpdei_cor:")
            and field.endswith("DEI")
        ):
            key = field.split(":")[1][:-3]
            if key in dei or r["instant"] != report["filed"]:
                raise ValueError("Duplicate or mistimed filing identity")
            dei[key] = None if r["nil"] else r["値"]
    if (
        dei["EDINETCode"] != report["issuer"]
        or dei["CurrentFiscalYearEndDate"] != report["end"]
        or dei["CurrentFiscalYearStartDate"] != report["start"]
        or dei["AmendmentFlag"] != "false"
    ):
        raise ValueError("Wrong issuer, reporting period or version")
    standard = dei["AccountingStandards"]
    group = dei["WhetherConsolidatedFinancialStatementsArePrepared"]
    if standard not in ("Japan GAAP", "US GAAP", "IFRS") or group not in ("true", "false"):
        raise ValueError("Unknown reporting scope")
    suffix = "" if group == "true" else "_NonConsolidatedMember"
    result = {"doc": report["doc"], "standard": standard, "consolidated": group}
    repeats = Counter()
    for label, (concept, kind) in TARGETS.items():
        values = set()
        if standard == "Japan GAAP":
            for r in raw:
                if (
                    r["要素ID"] != "jppfs_cor:" + concept
                    or r["コンテキストID"] != "CurrentYear" + kind + suffix
                ):
                    continue
                same = (
                    r["instant"] == report["end"]
                    if kind == "Instant"
                    else r["period_start"] == report["start"] and r["period_end"] == report["end"]
                )
                if (
                    not same
                    or r["nil"]
                    or r["ユニットID"] != "JPY"
                    or not re.fullmatch(r"[+-]?[0-9]{1,30}", r["値"])
                    or not re.fullmatch(r"-?[0-9]{1,2}", r["decimals"] or "")
                ):
                    raise ValueError("Unexpected numeric scope")
                if label == "assets" and int(r["値"]) <= 0:
                    raise ValueError("Non-positive assets")
                repeats[label] += bool(values)
                values.add((str(int(r["値"])), r["decimals"]))
        if len(values) > 1:
            raise ValueError("Conflicting current facts")
        result[label], result[label + "_decimals"] = next(iter(values), ("", ""))
    return result, repeats


def compare(manifest, folder, audit):
    if version("edinet-tools") != "0.9.1":
        raise ValueError("Use the reviewed edinet-tools version")
    from edinet_tools.parsers.extraction import extract_rows_from_package

    reader = csv.DictReader(audit)
    if reader.fieldnames != COLUMNS:
        raise ValueError("Unexpected statement audit")
    counts, repeated = Counter(), Counter()
    for report, observed in zip(manifest, reader, strict=True):
        path = folder / (report["doc"] + ".zip")
        if path.is_symlink() or path.stat().st_size != report["size"]:
            raise ValueError("Unexpected package")
        blob = path.read_bytes()
        if sha256(blob).hexdigest() != report["sha256"]:
            raise ValueError("Different package")
        instance, inline = (
            statement(report, extract_rows_from_package(blob, source=method))
            for method in ("instance", "xbrl")
        )
        result, duplicates = instance
        if instance != inline or result != observed:
            raise ValueError("Statement mismatch")
        repeated.update(duplicates)
        counts[result["standard"]] += 1
        if result["standard"] == "Japan GAAP":
            counts["consolidated" if result["consolidated"] == "true" else "standalone"] += 1
            counts["complete"] += all(result[k] != "" for k in TARGETS)
            counts["facts"] += sum(result[k] != "" for k in TARGETS)
    return {
        "pairs": len(manifest),
        "issuers": len({m["issuer"] for m in manifest}),
        "first": min(m["filed"] for m in manifest),
        "last": max(m["filed"] for m in manifest),
        "domestic": counts["Japan GAAP"],
        "ifrs": counts["IFRS"],
        "us": counts["US GAAP"],
        "consolidated": counts["consolidated"],
        "standalone": counts["standalone"],
        "complete": counts["complete"],
        "facts": counts["facts"],
        "repeats": {k: repeated[k] for k in TARGETS},
    }
