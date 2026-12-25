"""Prepare CNINFO query candidates, never a historical issuer mapping."""
import argparse
import csv
from collections import Counter, defaultdict
import json
from pathlib import Path
import re


def plan(members, directory, completed=()):
    lookup = defaultdict(set)
    for row in directory:
        if row["category"] == "A股":
            lookup[row["code"]].add(row["orgId"])
    months = defaultdict(set)
    for row in members:
        symbol, day = row["security"], row["as_of"]
        if not re.fullmatch(r"[0-9]{6}\.(SH|SZ|BJ)", symbol) or not re.fullmatch(r"[0-9]{8}", day):
            raise ValueError("Unexpected member")
        if day[:6] in months[symbol]:
            raise ValueError("Duplicate security month")
        months[symbol].add(day[:6])
    counts = Counter(k[:6] for k in months)
    for symbol in sorted(months, key=lambda k: (-len(months[k]), k)):
        code = symbol[:6]
        values = lookup[code]
        org = next(iter(values)) if len(values) == 1 else ""
        if not values:
            state = "unmapped"
        elif counts[code] != 1 or not isinstance(org, str) or not re.fullmatch("[A-Za-z0-9]{1,32}", org):
            state, org = "ambiguous", ""
        elif (code, org) in completed:
            state = "pilot"
        else:
            state = "query"
        yield symbol, len(months[symbol]), org, state


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("diagnostic", "stocks", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--pilot", type=Path)
    args = cli.parse_args()
    directory = json.loads(args.stocks.read_bytes())["stockList"]
    completed = set()
    if args.pilot:
        from .cn_collect import build_form, collect
        from datetime import date

        class Offline:
            def open(self, *args, **kwargs):
                raise ValueError("Unexpected network request")

        for item in args.pilot.glob("*/complete.json"):
            form = json.loads(item.with_name("request.json").read_bytes())["form"]
            code, org = form["stock"].split(",")
            expected = build_form(code, org, date(2016, 1, 1), date(2025, 12, 31))
            if code != item.parent.name or form != expected:
                raise ValueError("Wrong pilot scope")
            collect(form, item.parent, opener=Offline())
            completed.add((code, org))
    with args.diagnostic.open(encoding="utf-8", newline="") as stream:
        rows = list(plan(csv.DictReader(stream), directory, completed))
    args.output.mkdir()
    with (args.output / "coverage.csv").open("x", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(("security", "months", "org_id", "status"))
        writer.writerows(rows)
    with (args.output / "issuers.txt").open("x", encoding="ascii") as out:
        for symbol, _, org, state in rows:
            if state == "query":
                print(symbol[:6], org, file=out)
    print(json.dumps(Counter(row[-1] for row in rows)))
