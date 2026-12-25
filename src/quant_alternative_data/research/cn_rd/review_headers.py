"""Check candidate page locations and compare three text rules on the pilot."""
import argparse
from collections import Counter
import csv
import re
from pathlib import Path
import hashlib
import subprocess

from .audit_filings import INDEX, flags


def candidate_page(text):
    for number, page in enumerate(text.split("\f"), 1):
        compact = "".join(page.split())
        for match in re.finditer("项目目的|研发目的", compact):
            nearby = compact[max(0, match.start()-40):match.end()+40]
            if "主要研发" in nearby and "拟达到" in nearby:
                return number
    return None


def review(directory):
    with INDEX.with_name("exceptions.csv").open(encoding="utf-8") as stream:
        labels = {(r["code"], r["year"]): r for r in csv.DictReader(stream)}
    counts = Counter()
    with INDEX.open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            pdf = directory / row["url"].split("/")[-1].lower()
            if hashlib.sha256(pdf.read_bytes()).hexdigest() != row["sha256"]:
                raise ValueError(pdf.name)
            text = subprocess.check_output(
                ["pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-"], encoding="utf-8")
            result = flags(text)
            page = candidate_page(text)
            for key in ("heading", "progress"):
                if int(result[key]) != int(row[key]):
                    raise ValueError((pdf.name, key))
                counts[key] += int(result[key])
            counts["nearby"] += int(page is not None)
            counts["union"] += int(result["heading"] or page is not None)
            if result["heading"]:
                continue
            label = labels.pop((row["code"], row["year"]))
            target = label["table_page"]
            expected = int(target) if target else None
            if page != expected:
                raise ValueError((pdf.name, page, expected))
            counts["misses"] += 1
            counts["added"] += int(page is not None)
    if labels:
        raise ValueError("Unmatched review rows")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(dict(review(parser.parse_args().directory)))
