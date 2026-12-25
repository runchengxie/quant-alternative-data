"""Compare five consolidated annual fields with private Tushare exports."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from .benchmarks.run import sample
from .benchmarks.score import completed
from .income_check import classify, index_income

FIELDS = {
    "net_profit": ("income", "n_income"),
    "rd_expenses": ("income", "rd_exp"),
    "total_assets": ("balancesheet", "total_assets"),
    "total_liabilities": ("balancesheet", "total_liab"),
    "ocf_net": ("cashflow", "n_cashflow_act"),
}


def load_indexes(folder):
    indexes = {}
    for name, field in FIELDS.values():
        if name not in indexes:
            with (folder / f"{name}.csv").open(newline="") as f:
                rows = csv.DictReader(f)
                required = {"ts_code", "end_date", "ann_date", "f_ann_date", "report_type", "update_flag"}
                required.update(k for table, k in FIELDS.values() if table == name)
                if not required.issubset(rows.fieldnames or []):
                    raise ValueError(f"Incomplete {name} export")
                indexes[name] = index_income(rows)
    return indexes


def compare_field(doc, row, index, field):
    if row.get("error"):
        return "reader_error", []
    if row.get("value") is None:
        return "missing", []
    status, flags = classify(doc, row["value"], index, field=field)
    if not row.get("page"):
        flags.append("no_page")
    return status, flags


def audit(scan, folder):
    docs = sample(scan)
    rows = completed(folder, docs, ("statements",))["statements"]
    indexes = load_indexes(folder)
    results = {}
    review = []
    for name, (table, field) in FIELDS.items():
        counts = Counter()
        flags = Counter()
        for doc, record in zip(docs[:len(rows)], rows, strict=True):
            row = record if "error" in record else record["value"][name]
            status, markers = compare_field(doc, row, indexes[table], field)
            counts[status] += 1
            flags.update(markers)
            if (status != "type1" or "f_ann_date" not in markers
                    or "conflicting_type1" in markers or "no_page" in markers):
                review.append(dict(sha256=doc["sha256"], field=name, page=row.get("page"),
                                   outcome=status, flags=markers))
        results[name] = dict(outcomes=counts, flags=flags)
    return dict(total=len(docs), processed=len(rows), complete=len(rows) == len(docs),
                fields=results, review=review)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scan", type=Path, help="Fixed filing snapshot")
    parser.add_argument("experiment", type=Path, help="Private statement chunks and three CSV exports")
    args = parser.parse_args()
    print(json.dumps(audit(args.scan, args.experiment), indent=2))


if __name__ == "__main__":
    main()
