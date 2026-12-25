"""Inspect a private parser comparison without executing third-party code."""
import argparse
import json
from pathlib import Path

from .score import read, snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scan", type=Path, help="Private snapshot folder with registry.csv and extended.jsonl")
    parser.add_argument("experiment", type=Path, help="Folder with completed chunks and checked.txt")
    args = parser.parse_args()
    from .run import sample
    ref = {r["sha256"]:r for r in read(args.scan/"extended.jsonl")}
    print(json.dumps(snapshot(args.experiment, sample(args.scan), ref), indent=2))


if __name__ == "__main__":
    main()
