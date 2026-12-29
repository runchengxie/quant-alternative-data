"""Reproduce the issuer split for the offline Java business-note scan."""
import argparse
import csv
from io import StringIO
from hashlib import sha256
from pathlib import Path

from ..storage import git_marker
from . import business_pages as pages, revenue_pairs as pairs
from .statement_recovery import MANIFEST


def split(receipts, source, group):
    expected = [k for k, r in receipts.items() if r["status"] == group]
    if [r["sha256"] for r in source] != expected:
        raise ValueError("Changed order or coverage of layouts")
    result = {part: [] for part in pages.PARTS}
    for row in source:
        receipt = receipts[row["sha256"]]
        if list(row) != MANIFEST or any(row[k] != receipt[k] for k in MANIFEST if k != "group"):
            raise ValueError("Layout and annual report differ")
        result[pages.phase(row["code"])].append(row)
    return result


def write(job, output, proof, excluded):
    if output.exists() or output != output.resolve() or any(git_marker(p) for p in output.parents):
        raise ValueError("Use a new absolute private directory outside Git")
    docs = pairs.unique(pairs.pinned(job / "universe.csv", proof["universe"]), "sha256")
    receipts = pairs.unique(pairs.pinned(job / "receipts.csv", proof["receipts"]), "sha256")
    pairs.groups(docs, receipts)
    if any(r["code"] in excluded or r["status"] not in {"saved", "fresh", "multi_version"}
           for r in receipts.values()):
        raise ValueError("Reserved or unexpected receipt")
    files = {}
    for group in ("saved", "fresh"):
        source = pairs.pinned(job / (group + ".csv"), proof["source"][group])
        for part, rows in split(receipts, source, group).items():
            if rows:
                out = StringIO(newline="")
                writer = csv.DictWriter(out, MANIFEST)
                writer.writeheader()
                writer.writerows(rows)
                files[part + "-" + group] = out.getvalue().encode()
    if {key: sha256(body).hexdigest() for key, body in files.items()} != proof["layouts"]:
        raise ValueError("The issuer split does not reproduce the approved layout lists")
    output.mkdir(mode=0o700)
    for key, body in files.items():
        with (output / (key + ".csv")).open("xb") as stream:
            stream.write(body)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("job", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    from ..research.cn_rd.holdout import frozen_sample, load_protocol

    write(args.job, args.output, pages.hashes(), set(frozen_sample(load_protocol())))


if __name__ == "__main__":
    main()
