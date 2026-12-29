"""After scoring, account for the full paired mean without deleting large observations."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from . import business_pages, gross_signal as signal
from .revenue_continuations import locked


def contributions(gains):
    n = len(gains)
    if n == 0:
        raise ValueError("No paired differences")
    cutoff = sorted(map(abs, gains), reverse=True)[(n-1)//10]
    largest = [v for v in gains if abs(v) >= cutoff]
    other = [v for v in gains if abs(v) < cutoff]
    total = sum(map(abs, gains))
    # Both contributions use the original denominator. Include all boundary ties.
    return dict(n=n, large=len(largest),
                share=round(float(100*sum(map(abs, largest))/total),6) if total else None,
                first=round(float(sum(largest)/n),6), rest=round(float(sum(other)/n),6))


def describe(pairs):
    gains, groups = [], defaultdict(list)
    for pair in pairs:
        a, b, y = signal.point(pair)
        gains.append(abs(a-y)-abs(b-y))
        if pair.industry:
            groups[pair.industry].append((a,b,y))
    qualified = [rows for rows in groups.values() if len(rows)>=3]
    n = sum(map(len,qualified))
    same = None
    if n>=50 and len(qualified)>=10:
        same = 0
        for rows in qualified:
            a, b, _ = zip(*rows, strict=True)
            same += sum(x==y for x,y in zip(signal.midrank(a),signal.midrank(b),strict=True))
    return contributions(gains) | dict(same_rank=same)


def inspect(panel, part, proof):
    records = locked(panel, proof[part])
    pairs = []
    for record in records:
        if business_pages.phase(record["code"])!=part:
            raise ValueError("Different sample")
        if record["status"] == "included":
            obs = record["observation"]
            pairs.append(signal.Pair(**(obs | {yr:signal.Accounts(**obs[yr]) for yr in ("earlier","later")})))
    return describe(pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path, help="Private pairs.json from gross-profit")
    parser.add_argument("--part", choices=business_pages.PARTS, required=True)
    args = parser.parse_args()
    data = inspect(args.panel, args.part, business_pages.hashes()["influence"])
    print("export const "+args.part+" = "+json.dumps(data,allow_nan=False,separators=(",",":"))+";")


if __name__ == "__main__":
    main()
