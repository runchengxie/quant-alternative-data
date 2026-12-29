"""Replay the dated R&D locator study outside Git. Local sealed inputs only."""

import argparse
import json
from collections import Counter
from pathlib import Path

from ..paths import RD_COVERAGE
from . import rd_coverage, rd_review, rd_text
from . import rd_inventory as archive
from .archive_growth import digest
from .revenue_continuations import locked
from .revenue_pairs import pinned, unique


def write(output, name, result):
    with (output / name).open("x", encoding="utf8") as f:
        json.dump(result, f, sort_keys=True, indent=2)
        f.write("\n")
    return digest(output / name)


def validate(docs, source, folder, readings, out, proof, valid):
    records = unique(pinned(readings, proof["java"][source]), "sha256")
    path = out / (source + ".jsonl")
    with path.open("x", encoding="utf8") as stream:
        for row in rd_text.scan(docs, source, folder / "layout", records, valid, out / "STOP"):
            stream.write(json.dumps(row, sort_keys=True) + "\n")
    if digest(path) != proof["checked"][source]:
        raise ValueError("Unreconciled archived readings")


def verify(pieces, expected):
    docs = unique(pieces, "sha256")
    eligible = {key: d for key, d in expected.items() if d["group"] != "versions"}
    if docs.keys() != eligible.keys():
        raise ValueError("All eligible reports must stay in the panel")
    for key, d in eligible.items():
        # A successful extraction may consist solely of whitespace and page breaks.
        original = dict(d, status="blank") if d["status"] == "ok" and docs[key]["status"] == "blank" else d
        if not original.items() <= docs[key].items():
            raise ValueError("Report identity or receipt changed")
    return [docs[key] for key in eligible]


def report(private, expected, reference, manifest, output, proof):
    pieces = []
    for source in archive.GROUPS:
        pieces.extend(locked(private / (source + ".jsonl"), proof["checked"][source], lines=True))
    rows = verify(pieces, expected)
    rd_coverage.assign(rows, reference, manifest, proof)
    archive.fresh(output)
    sample = rd_review.draw(rows)
    rd_review.template(output / "review.csv", sample)
    write(output, "cells.json", rd_coverage.confidential_cells(rows))
    write(output, "reports.json", rows)
    write(output, "versions.json", [d for d in expected.values() if d["group"] == "versions"])
    signature = write(output, "sample.json", sample)
    if signature != proof["draw"]:
        raise ValueError("Review selection changed")
    summary = rd_coverage.summarize(rows)
    summary["draw"] = {
        "reports": len(sample),
        "pages": sum(d["pages"] for d in sample),
        "strata": dict(Counter(d["stratum"] for d in sample)),
    }
    return write(output, "counts.json", summary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("subset", "manifests", "verify", "report"):
        sub = commands.add_parser(action)
        for arg in ("root", "base", "saved", "linked"):
            sub.add_argument(arg, type=Path)
        if action != "subset":
            sub.add_argument("missing", type=Path)
        if action in ("verify", "report"):
            sub.add_argument("input", type=Path)
        if action == "report":
            sub.add_argument("reference", type=Path)
            sub.add_argument("snapshots", type=Path)
        sub.add_argument("output", type=Path)
    review = commands.add_parser("score", help="Require completed adjudicated page labels")
    review.add_argument("sample", type=Path)
    review.add_argument("labels", type=Path)
    publish = commands.add_parser("counts", help="Print the aggregate chart module")
    publish.add_argument("source", type=Path)
    args = parser.parse_args()
    proof = json.loads(RD_COVERAGE.read_bytes())
    if args.action == "counts":
        from .rd_public import render

        print(render(args.source, proof), end="")
        return
    if args.action == "score":
        sample = locked(args.sample, proof["draw"])
        print(json.dumps(rd_review.score(sample, rd_review.manual(args.labels, sample))))
        return
    docs, raw, checks, pending = archive.frame(
        args.root, args.base, args.saved, args.linked, proof, getattr(args, "missing", None)
    )
    if args.action == "subset":
        archive.subset(args.output, raw, checks, pending, proof)
    elif args.action == "manifests":
        archive.fresh(args.output)
        for source in archive.GROUPS:
            file = args.output / (source + ".csv")
            archive.manifest(docs, source, file)
            if digest(file) != proof["manifests"][source]:
                raise ValueError("Changed Java input")
    elif args.action == "verify":
        from stdnum.cn.uscc import is_valid

        archive.fresh(args.output)
        locations = {"saved": args.saved, "linked": args.linked / "fresh", "missing": args.missing}
        for source, folder in locations.items():
            validate(docs, source, folder, args.input / (source + "-read.csv"), args.output, proof, is_valid)
    else:
        print(report(args.input, docs, args.reference, args.snapshots, args.output, proof))


if __name__ == "__main__":
    main()
