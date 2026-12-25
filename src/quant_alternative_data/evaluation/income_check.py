"""Check annual CNY revenue against a private Tushare income export, offline."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import re

from .benchmarks.run import sample
from .benchmarks.score import completed, matches, read, supplement


def cents(value):
    number = Decimal(str(value))
    if not number.is_finite():
        raise ValueError("Invalid revenue")
    return number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def index_income(rows):
    index = defaultdict(list)
    for r in rows:
        if r["report_type"] not in {"1", "4", "5"}:
            continue
        code, exchange = r["ts_code"].split(".")
        if not re.fullmatch(r"[0-9]{6}", code) or exchange not in {"SH", "SZ", "BJ"}:
            raise ValueError("Invalid security identifier")
        index[code, r["end_date"]].append(r)
    return index


def classify(doc, value, index, step="0.01", *, field="revenue"):
    rows = index.get((doc["code"], doc["year"] + "1231"), [])
    if len({r["ts_code"] for r in rows}) > 1:
        return "ambiguous_security", []
    usable = [r for r in rows if r[field]]
    if not usable:
        return "no_" + field, []
    amount = cents(value)
    hits = [r for r in usable if cents(r[field]) == amount]
    flags = []
    current = {cents(r[field]) for r in usable if r["report_type"] == "1"}
    if len(current) > 1:
        flags.append("conflicting_type1")
    if not hits:
        for r in usable:
            if r["report_type"] == "4":
                continue
            if step != "0.01" and matches(r[field], amount, step):
                flags.append("rounded")
                break
        if field == "revenue" and any(r.get("total_revenue") and cents(r["total_revenue"]) == amount
               and r["report_type"] != "4" for r in rows):
            flags.append("total_only")
        return "different", flags
    date = re.search(r"/finalpage/(\d{4}-\d{2}-\d{2})/", doc["url"])
    original = [r for r in hits if r["report_type"] in {"1", "5"}]
    if not original:
        return "comparative_only", flags
    for key in ("ann_date", "f_ann_date"):
        if date and any(r[key] == date[1].replace("-", "") for r in original):
            flags.append(key)
    if any(r["update_flag"] == "1" for r in original):
        flags.append("updated_match")
    types = {r["report_type"] for r in original}
    return ("both" if len(types) == 2 else "type" + next(iter(types))), flags


def summarize(pairs, index):
    outcomes, flags = Counter(), Counter()
    for doc, result in pairs:
        if result.get("value") is None:
            status = "missing"
        elif result.get("field") != "revenue":
            status = "other_field"
        else:
            status, markers = classify(doc, result["value"], index, result.get("step", "0.01"))
            flags.update(markers)
        outcomes[status] += 1
    return dict(n=outcomes.total(), outcomes=dict(outcomes), flags=dict(flags))


def reviewed_steps(path, refs):
    steps = {}
    if path:
        with path.open(newline="") as f:
            for row in csv.DictReader(f):
                key = row["sha256"]
                ref = refs[key]
                if (key in steps or ref["status"] != "candidate" or str(ref["page"]) != row["page"]
                        or row["step"] not in {"10", "100"}):
                    raise ValueError("Invalid or duplicate precision review")
                steps[key] = row["step"]
    return steps


def review_leads(leads, index):
    for doc, result in leads:
        status, markers = classify(doc, result["value"], index)
        if ("f_ann_date" not in markers or "conflicting_type1" in markers
                or status in {"type5", "both"}):
            yield dict(sha256=doc["sha256"], page=result["page"], outcome=status, flags=markers)


def audit(scan, experiment, income, precision=None):
    docs = sample(scan)
    with income.open(newline="") as f:
        reader = csv.DictReader(f)
        required = {"ts_code", "end_date", "ann_date", "f_ann_date", "report_type", "update_flag", "revenue"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Incomplete income export")
        index = index_income(reader)
    refs = {r["sha256"]: r for r in read(scan/"extended.jsonl")}
    steps = reviewed_steps(precision, refs)
    candidates = [(d, dict(value=refs[d["sha256"]]["revenue"], field="revenue",
                           step=steps.get(d["sha256"], "0.01")))
                  for d in docs if d["group"] == "candidate"]
    if any(refs[d["sha256"]]["currency"] != "CNY" for d, _ in candidates):
        raise ValueError("Expected CNY")
    results = completed(experiment, docs)
    n = min(map(len, results.values()))
    leads = [(docs[i], results["moqian"][i]) for i in range(n)
             if supplement(*(results[t][i] for t in ("local", "ashare", "moqian"))) == "lead"]
    return dict(total=len(docs), common=n, complete=n == len(docs),
                candidates=summarize(candidates, index), leads=summarize(leads, index),
                review_leads=list(review_leads(leads, index)),
                common_tools={t: summarize(zip(docs[:n], rows[:n], strict=True), index)
                              for t, rows in results.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("scan", "experiment", "income"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--precision", type=Path, help="Reviewed summary CSV with sha256,page,step")
    args = parser.parse_args()
    print(json.dumps(audit(args.scan, args.experiment, args.income, args.precision), indent=2))


if __name__ == "__main__":
    main()
