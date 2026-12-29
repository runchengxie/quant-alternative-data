"""Prepare independent offline readings of group revenue notes, costs and assets."""
import argparse
from hashlib import sha256, sha512
import json
from pathlib import Path
import re

from . import revenue_pages as pages, revenue_pairs as pairs
from .archive_growth import digest

PARTS = ("development", "evaluation")
KINDS = ("notes", "costs", "assets")
FIXED = ("universe", "receipts", "baseline-saved", "baseline-fresh")
METRICS = ("revenue", "cost", "prior_revenue", "prior_cost")
COLUMNS = ("sha256", "layout_sha256", "status", "scope_page", "scope_line", "note_page", "title_line",
           "main_page", "main_line", "other_page", "other_line", "total_page", "total_line",
           "currency", "cost_page", "cost_line",
           *(prefix + key for prefix in ("main_", "other_", "") for key in METRICS))
BLOCKS = {"scope_or_title", "header", "missing_row", "multiple", "sum", "format",
          "statement", "cost_row", "cost", "revenue"}


def phase(code):
    if not re.fullmatch("[0-9]{6}", code):
        raise ValueError("Expected a six-digit issuer code")
    return PARTS[sha256(("qad-profit-v1|" + code).encode()).digest()[0] >= 64]


def coordinate(value):
    if not re.fullmatch("[1-9][0-9]{0,6}", value):
        raise ValueError("Invalid page or line")
    return int(value)


def windows(row, receipt, sales, assets):
    """Use physical coordinates only. Do not choose pages by matching amounts."""
    if any(row[k] != receipt[k] for k in ("sha256", "layout_sha256")):
        raise ValueError("Wrong source or layout")
    if row["status"] in BLOCKS:
        if any(row[k] for k in COLUMNS[3:]):
            raise ValueError("Partial results on a rejected note")
        return {}
    if row["status"] != "candidate" or row["currency"] not in ("unit_only", "CNY"):
        raise ValueError("Unknown note result")
    limit = coordinate(receipt["pages"])

    def interval(start, end, maximum):
        if not (1 <= start <= end <= limit and end - start <= maximum):
            raise ValueError("Page interval out of range")
        return dict(sha256=row["sha256"], first=start, last=end)

    def point(label, line=None):
        return coordinate(row[label + "_page"]), coordinate(row[(line or label) + "_line"])

    title = point("note", "title")
    cost = point("cost")
    total = point("total")
    if not point("scope") < title < point("main") < point("other") < total:
        raise ValueError("Business lines in the wrong order")
    out = {"notes": interval(title[0], total[0], 1)}
    if (sales["status"], sales["columns"], sales["scale"]) != ("candidate", "2", "0"):
        raise ValueError("No matching revenue reading")
    revenue = coordinate(sales["page"]), coordinate(sales["line"])
    start = coordinate(sales["heading_page"])
    if not (start <= revenue[0] and revenue < cost < point("scope")):
        raise ValueError("Invalid order of statement and note")
    cost_window = interval(start, cost[0], 1)
    # Reuse the frozen income statement windows except where cost starts on the next page.
    if cost[0] > revenue[0]:
        out["costs"] = cost_window
    if (assets["status"], assets["columns"], assets["scale"]) == ("candidate", "2", "0"):
        out["assets"] = interval(coordinate(assets["heading_page"]), coordinate(assets["page"]), 3)
    return out


def reports(job, scan, part, proof, excluded):
    docs = pairs.unique(pairs.pinned(job / "universe.csv", proof["universe"]), "sha256")
    receipts = pairs.unique(pairs.pinned(job / "receipts.csv", proof["receipts"]), "sha256")
    pairs.groups(docs, receipts)
    if part not in PARTS or any(r["code"] in excluded for r in docs.values()):
        raise ValueError("Invalid cohort or reserved issuer")
    results = {}
    for group in ("saved", "fresh"):
        selected = [k for k, r in receipts.items() if r["status"] == group and phase(r["code"]) == part]
        if not selected:
            continue
        key = "baseline-" + group
        baseline = pairs.pinned(job / (key + ".csv"), proof[key])
        statement = {}
        for field in ("revenue", "total_assets"):
            statement[field] = pairs.unique([r for r in baseline if r["field"] == field], "sha256")
        records = pairs.pinned(scan / f"note-{group}.csv", proof[part][group])
        if [r["sha256"] for r in records] != selected:
            raise ValueError("Changed receipt order or cohort")
        for row in records:
            k = row["sha256"]
            receipt = receipts[k]
            sales, assets = (statement[f][k] for f in ("revenue", "total_assets"))
            if (tuple(row) != COLUMNS or None in row.values()
                    or not receipt["layout_sha256"] == sales["layout_sha256"] == assets["layout_sha256"]):
                raise ValueError("Invalid columns or inconsistent layout")
            results[k] = dict(doc=docs[k], receipt=receipt, note=row, assets=assets, sales=sales,
                              windows=windows(row, receipt, sales, assets))
    expected = {k for k, r in receipts.items() if r["status"] != "multi_version" and phase(r["code"]) == part}
    if not results or set(results) != expected:
        raise ValueError("Missing business note results")
    return results


def run(records, root, output, runtime, jar, proof, part, kind, resume=False):
    if (kind not in KINDS or part not in PARTS or runtime.resolve() != runtime or jar.resolve() != jar
            or not jar.is_file() or sha512(jar.read_bytes()).hexdigest() != pages.PDFBOX):
        raise ValueError("Expected the verified PDFBox reader, canonical paths and known settings")
    identity = dict(reader=pages.PDFBOX, script=digest(Path(pages.__file__)), selection=digest(Path(__file__)),
                    java=digest(runtime / "bin/java"), modules=digest(runtime / "lib/modules"),
                    cohort=part, kind=kind, inputs={k: proof[k] for k in (*FIXED, part)})
    entries = [(r["doc"], r["windows"][kind]) for r in records.values() if kind in r["windows"]]
    return pages.run(entries, root, output, runtime, jar, identity, resume)


def hashes():
    from ..paths import REVENUE_PAIRS, REVENUE_CONTINUATIONS, GROSS_PROFIT
    return (json.loads(REVENUE_PAIRS.read_bytes()) | json.loads(REVENUE_CONTINUATIONS.read_bytes())
            | json.loads(GROSS_PROFIT.read_bytes()))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("root", "job", "scan", "output", "runtime", "jar"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--part", choices=PARTS, required=True)
    cli.add_argument("--kind", choices=KINDS, required=True)
    cli.add_argument("--resume", action="store_true")
    args = cli.parse_args()
    from ..research.cn_rd.holdout import load_protocol, frozen_sample

    proof = hashes()
    records = reports(args.job, args.scan, args.part, proof, set(frozen_sample(load_protocol())))
    print(run(records, args.root, args.output, args.runtime, args.jar, proof, args.part, args.kind, args.resume))


if __name__ == "__main__":
    main()
