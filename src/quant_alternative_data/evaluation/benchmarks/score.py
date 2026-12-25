"""Compare current revenue at disclosed precision. Never infer truth from agreement."""
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
from statistics import median

TOOLS = ("local", "docling", "ashare", "moqian")


def matches(number, expected, step):
    step = Decimal(step)
    if step <= 0:
        raise ValueError("Nonpositive precision")
    value = Decimal(str(number))
    return value.is_finite() and (value / step).quantize(Decimal(1), rounding=ROUND_HALF_UP) * step == Decimal(expected)


def check_order(rows, expected):
    keys = [r["sha256"] for r in rows]
    if keys != expected or len(set(keys)) != len(keys):
        raise ValueError("Wrong, duplicate or incomplete sample")


def read(path):
    with path.open() as f:
        return list(map(json.loads, f))


def pilot(folder, sample):
    gold = []
    for row, line in zip(sample[:40], (folder/"checked.txt").read_text().splitlines(), strict=True):
        code, year, page, value, *step = line.split()
        if (code, year) != (row["code"], row["year"]):
            raise ValueError("Wrong reference")
        gold.append((int(page), value, step[0] if step else "0.01"))
    result = {}
    for tool in TOOLS:
        rows = read(folder / f"{tool}.pilot.jsonl")
        check_order(rows, [r["sha256"] for r in sample[:40]])
        counts = Counter()
        for r, (page, value, step) in zip(rows, gold, strict=True):
            if r.get("value") is None:
                counts["errors" if "error" in r else "missing"] += 1
                continue
            counts["returned"] += 1
            counts["match"] += int(matches(r["value"], value, step))
            counts["page"] += int(bool(r.get("page")))
            counts["same_summary_page"] += int(r.get("page") == page)
        repeats = []
        for run in ("repeat1", "repeat2", "pilot"):
            repeat = read(folder / f"{tool}.{run}.jsonl")[:4]
            check_order(repeat, [r["sha256"] for r in sample[:4]])
            repeats.append(round(sum(r["seconds"] for r in repeat), 2))
        counts["repeat_seconds"] = repeats
        counts["median_seconds"] = round(median(r["seconds"] for r in rows), 3)
        counts["peak_mib"] = round(max(max(r["rss_kib"], r["child_kib"]) for r in rows)/1024)
        result[tool] = dict(counts)
    return result


def compare(rows, reference):
    counts = Counter()
    for r in rows:
        other = reference[r["sha256"]]
        if r.get("value") is None:
            counts["error" if "error" in r else "missing"] += 1
        else:
            counts["returned"] += 1
            counts["with_page"] += int(bool(r.get("page")))
            if other.get("status") != "candidate":
                counts["new_unverified"] += 1
            else:
                counts["overlap"] += 1
                if Decimal(str(r["value"])) == Decimal(other["revenue"]):
                    counts["same_cents"] += 1
                else:
                    counts["different"] += 1
    return dict(counts)


def supplement(local, ashare, moqian):
    """Produce review leads only. Never replace a value or promote an unsupported page."""
    if len({r["sha256"] for r in (local, ashare, moqian)}) != 1:
        raise ValueError("Unmatched document")
    if local.get("value") is not None:
        return "original"
    if local.get("error") or not moqian.get("page") or moqian.get("field") != "revenue":
        return "review"
    a, b = ashare.get("value"), moqian.get("value")
    if a is None or b is None:
        return "review"
    x, y = Decimal(str(a)), Decimal(str(b))
    return "lead" if x.is_finite() and x > 0 and x == y else "review"


def triage(results, n, start=0):
    return dict(Counter(supplement(*triple) for triple in zip(
        results["local"][start:n], results["ashare"][start:n], results["moqian"][start:n], strict=True)))


def completed(folder, sample, tools=TOOLS):
    results = {}
    for tool in tools:
        rows = []
        for suffix in ["pilot", *range(40, len(sample), 50)]:
            path = folder / f"{tool}.{suffix}.jsonl"
            if not path.exists():
                break
            part = read(path)
            expected = 40 if suffix == "pilot" else min(len(sample)-suffix, 50)
            if len(part) != expected or any(r["tool"] != tool for r in part):
                raise ValueError(f"Invalid chunk {path.name}")
            rows.extend(part)
        check_order(rows, [r["sha256"] for r in sample[:len(rows)]])
        results[tool] = rows
    return results


def snapshot(folder, sample, reference):
    results = completed(folder, sample)
    n = min(map(len, results.values()))
    return dict(total=len(sample), complete=n == len(sample), common=n,
                processed={k:len(v) for k,v in results.items()},
                review_queue=triage(results,n),
                outside_pilot=dict(n=max(0, n-40), review_queue=triage(results,n,40),
                                   by_tool={k:compare(v[40:n],reference) for k,v in results.items()}),
                on_common={k:compare(v[:n],reference) for k,v in results.items()},
                checked_pilot=pilot(folder,sample) if n >= 40 else None)
