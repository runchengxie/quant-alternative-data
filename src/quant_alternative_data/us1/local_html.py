"""Check already archived pilot filings with the optional EdgarTools parser."""
import argparse
import hashlib
import json
from pathlib import Path

from .pilot import load


def inspect(directory, sources, parser):
    result = []
    for source in sources:
        basename = source["url"].rsplit("/", 1)[1]
        matches = list(directory.rglob(basename))
        if len(matches) != 1 or not matches[0].resolve().is_relative_to(directory.resolve()):
            raise ValueError(f"Expected one local copy: {basename}")
        raw = matches[0].read_bytes()
        if hashlib.sha256(raw).hexdigest() != source["sha256"]:
            raise ValueError(f"Hash mismatch: {basename}")
        doc = parser().parse(raw)
        text = doc.text().lower()
        result.append(dict(id=source["id"], tables=len(doc.tables), characters=len(text),
                           inventory_mentioned="inventory" in text or "inventories" in text))
    return result


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("directory", type=Path)
    folder = args.parse_args().directory
    from edgar.documents import HTMLParser
    print(json.dumps(inspect(folder, load()["sources"], HTMLParser), indent=2))
