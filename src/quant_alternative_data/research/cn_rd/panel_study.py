"""Reproduce the development sample from hash-verified PDFs using pdftotext."""
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess

from ...paths import ARTIFACTS
from ...processing.annual_change import compare

SOURCES = ARTIFACTS / "studies/cn-expansion-sources.csv"


def summarize(rows):
    result = {}
    for year in (2024, 2025):
        group = [row for row in rows if row["year"] == year and row["status"] == "ok"]
        if len(group) != 30 or len({row["code"] for row in group}) != 30:
            raise ValueError("Incomplete comparison, do not publish")
        result[year] = {"median_similarity": median(row["similarity"] for row in group)}
        for key in ("rd", "inventory", "supplier_concentration"):
            values = [row["change_per_10000"][key] for row in group]
            result[year][key] = dict(up=sum(x > 0 for x in values), down=sum(x < 0 for x in values),
                                     flat=values.count(0), median_change=median(values))
    return result


def study(directory):
    with SOURCES.open(encoding="utf-8", newline="") as stream:
        sources = {row["sha256"]: row for row in csv.DictReader(stream)}
    originals = {}
    for path in directory.glob("*.pdf"):
        digest = sha256(path.read_bytes()).hexdigest()
        source = sources.pop(digest, None)
        if source is None:
            raise ValueError("Unexpected or duplicate PDF")
        if source["version"] == "original":
            originals[source["code"], int(source["year"])] = (path, digest)
    if sources or len(originals) != 90:
        raise ValueError("Need the complete 93-file archive")

    def text(code, year):
        path, digest = originals[code, year]
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Source changed")
        return subprocess.run(["pdftotext", "-enc", "UTF-8", "-", "-"], input=raw,
                              stdout=subprocess.PIPE, timeout=90, check=True).stdout.decode("utf-8")

    rows = []
    for code in sorted({c for c, _ in originals}):
        old = text(code, 2023)
        for year in (2024, 2025):
            new = text(code, year)
            rows.append(dict(code=code, year=year, **compare(old, new)))
            old = new
    return summarize(rows)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2))
