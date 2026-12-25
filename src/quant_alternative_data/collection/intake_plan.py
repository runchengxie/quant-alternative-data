"""Build an offline query plan from a year-end proxy, never a filing denominator."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
import json
from pathlib import Path
import re

from ..research.cn_rd.holdout import frozen_sample, load_protocol

# Reviewed BSE rows 242, 236 and 39 only. See docs/annual-review.md.
BSE_PREVIOUS = {"920185": "835185", "920368": "835368", "920982": "832982"}
REVIEW = {"review_versions", "review_code", "no_index_match"}
COVERED = {"candidate_in_registry", "candidate_outside_registry"}


def report_code(code, announcement_day):
    """Expected source code for these three listings during the 2024–25 review."""
    if announcement_day < date(2025, 10, 9):
        return BSE_PREVIOUS.get(code, code)
    return code


def plan(rows, stocks, excluded):
    """Combine FY2024 backfill and FY2025 follow-up, retaining unresolved cases."""
    lookup = defaultdict(set)
    other = set()
    for item in stocks:
        if item["category"] == "A股":
            lookup[item["code"]].add(item["orgId"])
        else:
            other.add(item["code"])
    protected = {org for c in excluded for org in lookup.get(c, ())}
    seen, tasks = set(), {}
    for row in rows:
        year, code, status = row["year"], row["code"], row["status"]
        if year not in ("2024", "2025"):
            continue
        if not re.fullmatch("[0-9]{6}", code) or (code, year) in seen:
            raise ValueError("Invalid or duplicate security year")
        seen.add((code, year))
        if year == "2024":
            if status in COVERED:
                continue
            if status not in REVIEW | {"not_queried"}:
                raise ValueError("Unknown FY2024 status")
        elif status != "window_incomplete":
            raise ValueError("Expected an incomplete FY2025 window")
        task = tasks.setdefault(code, dict(code=code, fy24=False, fy25=False, review=False))
        if year == "2025":
            task["fy25"] = True
        elif status in REVIEW:
            task["review"] = True
        else:
            task["fy24"] = True

    counts = Counter(org for code in tasks for org in lookup[code])
    jobs, blocked = [], {}
    for code, task in sorted(tasks.items()):
        values = lookup[code]
        org = next(iter(values)) if len(values) == 1 else None
        if code in excluded or values & protected:
            blocked[code] = "excluded"
        elif not values:
            blocked[code] = "other_category" if code in other else "missing"
        elif not isinstance(org, str) or not re.fullmatch("[A-Za-z0-9]{1,32}", org):
            blocked[code] = "ambiguous"
        elif counts[org] > 1:
            blocked[code] = "shared_org"
        else:
            start = "2016-01-01" if task["fy24"] else "2026-01-01"
            jobs.append(dict(task, org=org, start=start))
    return dict(jobs=jobs, blocked=blocked)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gaps", type=Path)
    parser.add_argument("stocks", type=Path)
    args = parser.parse_args()
    with args.gaps.open(encoding="utf-8-sig", newline="") as stream:
        result = plan(csv.DictReader(stream), json.loads(args.stocks.read_bytes())["stockList"],
                      set(frozen_sample(load_protocol())))
    print(json.dumps(result, ensure_ascii=False))
