"""Reproduce the disclosure coverage audit from local, unmodified PDFs."""
import argparse
import csv
import hashlib
from pathlib import Path
import subprocess
from collections import Counter

INDEX = Path(__file__).parent / "studies" / "filings.csv"


def flags(text):
    compact = "".join(text.split())
    return {
        "investment": "研发投入" in compact,
        "progress": "项目进展" in compact,
        "heading": "主要研发项目名称项目目的项目进展" in compact,
    }


def audit(directory):
    counts = Counter()
    with INDEX.open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            path = directory / (row["url"].split("/")[-1].lower())
            if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError(f"Different PDF for {path.name}")
            text = subprocess.check_output(
                ["pdftotext", "-layout", "-enc", "UTF-8", str(path), "-"],
                encoding="utf-8",
            )
            for field, value in flags(text).items():
                if str(int(value)) != row[field]:
                    raise ValueError(f"Mismatch for {path.name}, {field}")
                counts[field] += value
            counts["reports"] += 1
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(dict(audit(parser.parse_args().directory)))
