"""Reconcile two vintages of FY2024 operating revenue on the frozen FY2024–25 pairs."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path

from ..storage import git_marker
from .archive_growth import digest, read
from .benchmarks.score import matches
from .income_check import index_income
from . import revenue_rows as rows
from .statement_recovery import compare as reference_check, published


def unique(data, key):
    index = {r[key]: r for r in data}
    if len(data) != len(index) or "" in index:
        raise ValueError("Repeated or missing key")
    return index


def pinned(path, expected):
    if path.is_symlink() or not path.is_file() or digest(path) != expected:
        raise ValueError("Unexpected input " + path.name)
    result = read(path)
    if digest(path) != expected:
        raise ValueError("Changed input " + path.name)
    return result


def inputs(folder, proof, excluded):
    keys = ("universe", "receipts", "capture", "listings", "names", "references")
    records = {key: pinned(folder / (key + ".csv"), proof[key]) for key in keys}
    if any(r["code"] in excluded for r in records["universe"]):
        raise ValueError("Reserved code in the annual sample")
    return records


def groups(docs, receipts):
    if set(docs) != set(receipts):
        raise ValueError("Incomplete receipt set")
    pairs = defaultdict(list)
    for key, doc in docs.items():
        r = receipts[key]
        if (doc["year"] not in ("2024", "2025") or
                any(doc[k] != r[k] for k in ("year", "code", "id"))):
            raise ValueError("Conflicting filing identity")
        pairs[doc["code"]].append(key)
    for keys in pairs.values():
        if {docs[k]["year"] for k in keys} != {"2024", "2025"}:
            raise ValueError("Pair missing a year")
        keys.sort(key=lambda k: docs[k]["year"])
        for k in keys:
            if (len(keys) > 2) != (receipts[k]["status"] == "multi_version"):
                raise ValueError("All versions of an ambiguous pair must be withheld")
    return pairs


def verify_capture(doc, r, seen):
    if (any(doc[k] != seen[k] for k in ("code", "year", "sha256"))
            or published(doc) != seen["url_day"].replace("-", "")
            or r["retrieved"] != seen["retrieved"]):
        raise ValueError("Date or receipt mismatch")
    taken, other = seen["retrieved"], seen["other_first_seen"]
    expected = "retrieved" if taken else "seen_only" if other else "no_receipt"
    if expected != seen["evidence"] or taken and other:
        raise ValueError("Inconsistent capture evidence")
    processed = datetime.fromisoformat(r["processed"])
    if processed.tzinfo is None or processed != datetime.fromisoformat(seen["processed_utc"]):
        raise ValueError("Missing or conflicting layout timestamp")
    if taken or other:
        instant = datetime.fromisoformat(taken or other)
        if instant.tzinfo is None or instant > processed:
            raise ValueError("Invalid archive chronology")


def read_page_data(folder, receipt):
    path = folder / (receipt["sha256"] + ".txt")
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 64 * 1024**2:
        raise ValueError("Expected a bounded layout")
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != receipt["layout_sha256"] or not raw.endswith(b"\f"):
        raise ValueError("Changed layout")
    pages = raw.decode("utf-8").split("\f")[:-1]
    if len(pages) != int(receipt["pages"]):
        raise ValueError("Wrong page count")
    return pages


def inspect(doc, receipt, capture, java, folder, valid):
    verify_capture(doc, receipt, capture)
    pages = read_page_data(folder, receipt)
    a = rows.java_result(java, receipt)
    b = rows.independent(pages, int(doc["year"]))
    who = rows.profile(pages, doc["code"], valid)
    if a and b:
        outcome = "agree" if a == b else "conflict"
    elif a or b:
        outcome = "java_only" if a else "python_only"
    else:
        outcome = "neither"
    return dict(sha256=doc["sha256"], url=doc["url"], year=doc["year"], capture=capture,
                issuer=who, java=java, python=asdict(b) if b else None, outcome=outcome,
                currency=bool(a and rows.confirmed_currency(a, who))), a


def classify(documents, readings, master, names, references):
    left, right = documents
    code = master["ts_code"][:6]
    start, end = published(left), published(right)
    identity = rows.identity(left["issuer"], right["issuer"], code, master["fullname"])
    if any((r["ts_code"] != master["ts_code"]) for r in names) or start >= end:
        raise ValueError("Wrong security or date order")
    renamed = any(start < r["start_date"] <= end for r in names)
    listed = master["list_date"] <= "20241231" and (not master["delist_date"] or master["delist_date"] >= end)
    review = rows.unique(right["issuer"], "adjustment") or "unknown"
    pair = dict(code=code, identity=identity, renamed=renamed, listed=listed,
                capture=sorted(d["capture"]["evidence"] for d in documents),
                adjustment=review, numeric="unreadable", reference=[], comparable_currency=False,
                screened=False, documents=documents)
    if not all(d["outcome"] == "agree" for d in documents):
        return pair
    # Compare the same fiscal period. The year printed beside the current column
    # identifies the later document, never the period being compared.
    pair["numeric"] = rows.compare(*readings)
    pair["comparable_currency"] = all(d["currency"] for d in documents)
    checks = [reference_check(dict(d, code=code), "revenue", r.amount, r.step, references)
              for d, r in zip(documents, readings, strict=True)]
    # Type 4 is the comparative shown at the later publication date. Keep it
    # separate from type 1 even when they have the same amount.
    target = (code, "20241231")
    prior = [r for r in references.get(target, []) if r["report_type"] == "4"
             and r["f_ann_date"] == end and r["ts_code"] == master["ts_code"]]
    if any(r["ts_code"] != master["ts_code"] for d in documents
           for r in references.get((code, d["year"] + "1231"), [])):
        checks.append("security_mismatch")
    elif not prior:
        checks.append("no_dated_prior")
    else:
        aligned = all(r["revenue"] and matches(r["revenue"], readings[1].prior, readings[1].prior_step)
                      for r in prior)
        checks.append("same_precision" if aligned else "different_prior")
    pair["reference"] = checks
    pair["screened"] = (identity == "registration" and not renamed and listed and pair["comparable_currency"]
                        and all(c in {"same", "rounded", "same_precision"} for c in checks))
    return pair


def totals(pairs):
    def count(records, key):
        return dict(sorted(Counter(r[key] for r in records).items()))

    def outcomes(subset):
        return {key: sum(r["numeric"] == key for r in subset)
                for key in ("equal", "rounded", "different")}

    eligible = [r for r in pairs if r["numeric"] != "multi_version"]
    located = [r for r in eligible if r["numeric"] != "unreadable"]
    money = [r for r in located if r["comparable_currency"]]
    issued = [r for r in money if r["identity"] == "registration"]
    stable = [r for r in issued if r["listed"] and not r["renamed"]]
    checked = [r for r in stable if r["screened"]]
    received = [r for r in checked if r["capture"] == ["retrieved", "retrieved"]]
    docs = [d for r in eligible for d in r["documents"]]
    return {
        "pairs": len(pairs), "single": len(eligible), "reports": len(docs),
        "readers": count(docs, "outcome"), "java": count([d["java"] for d in docs], "status"),
        "capture": count([d["capture"] for d in docs], "evidence"),
        "identity": count(eligible, "identity"), "numeric": outcomes(located),
        "currency": outcomes(money), "issuer": outcomes(issued), "stable": outcomes(stable),
        "screened": outcomes(checked), "retrieved": outcomes(received),
        "adjustment": {key: count([r for r in located if r["numeric"] == key], "adjustment")
                       for key in ("equal", "rounded", "different")},
    }


def public_counts(summary):
    """Serialize only counts in a fixed order, never table cells or issuer-level flags."""
    def n(value):
        if type(value) is not int or not 0 <= value <= summary["pairs"] <= 950:
            raise ValueError("Invalid pair count")
        return value

    stages = {}
    ceiling = (summary["single"],) * 3
    for stage in ("numeric", "currency", "issuer", "stable", "screened", "retrieved"):
        values = [n(summary[stage][k]) for k in ("equal", "rounded", "different")]
        if sum(values) > summary["single"] or any(x > y for x, y in zip(values, ceiling, strict=True)):
            raise ValueError("Non-nested evidence counts")
        stages[stage] = values
        ceiling = values
    prompts = {}
    for i, key in enumerate(("equal", "rounded", "different")):
        values = [n(summary["adjustment"][key].get(k, 0)) for k in ("yes", "no", "unknown")]
        if sum(values) != stages["numeric"][i]:
            raise ValueError("Inconsistent adjustment counts")
        prompts[key] = values
    counts = dict(pairs=n(summary["pairs"]), single=n(summary["single"]), stages=stages, prompt=prompts)
    return "export const pairStudy = " + json.dumps(counts, separators=(",", ":")) + ";"


def sample(pairs):
    by_outcome = defaultdict(list)
    for r in pairs:
        score = sha256(("qad-cn-202412-replay-v1|" + r["code"]).encode()).hexdigest()
        by_outcome[r["numeric"]].append((score, r["code"]))
    return {outcome: [code for _, code in sorted(codes)[:8]]
            for outcome, codes in sorted(by_outcome.items())}


def evaluate(data, java, layouts, valid, stop):
    docs = unique(data["universe"], "sha256")
    receipts = unique(data["receipts"], "sha256")
    capture = unique(data["capture"], "sha256")
    pairs = groups(docs, receipts)
    singles = {k for keys in pairs.values() if len(keys) == 2 for k in keys}
    if set(java) != singles or set(capture) != singles:
        raise ValueError("Unexpected report or missing result")
    master = unique(data["listings"], "ts_code")
    by_code = {k[:6]: v for k, v in master.items()}
    if set(by_code) != {docs[k]["code"] for k in singles} or len(by_code) != len(master):
        raise ValueError("Ambiguous listing")
    names = defaultdict(list)
    for row in data["names"]:
        names[row["ts_code"][:6]].append(row)
    refs = index_income(data["references"])
    for code, keys in sorted(pairs.items()):
        if stop.exists():
            raise InterruptedError("Paused before completing revenue review")
        if len(keys) != 2:
            yield dict(code=code, numeric="multi_version", versions=keys)
            continue
        documents, readings = zip(*(inspect(docs[k], receipts[k], capture[k], java[k],
                                             layouts[receipts[k]["status"]], valid) for k in keys))
        yield classify(documents, readings, by_code[code], names[code], refs)


def save(folder, name, result):
    with (folder / name).open("x", encoding="utf-8") as fh:
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True), file=fh)


def review(folder, saved, columns, output, proof, excluded, valid):
    if output.exists() or any(git_marker(p) for p in output.resolve().parents):
        raise ValueError("Use a new private directory outside Git")
    data = inputs(folder, proof, excluded)
    layouts = {"saved": saved, "fresh": folder / "fresh" / "layout"}
    records = []
    for group in layouts:
        key = f"columns-{group}"
        rows_in = pinned(columns / (key + ".csv"), proof[key])
        if [r["sha256"] for r in rows_in] != [r["sha256"] for r in data["receipts"] if r["status"] == group]:
            raise ValueError("Unexpected column order")
        records.extend(rows_in)
    output.mkdir(mode=0o700)
    results = []
    with (output / "review.jsonl").open("x", encoding="utf-8") as fh:
        for pair in evaluate(data, unique(records, "sha256"), layouts, valid, folder / "STOP"):
            print(json.dumps(pair, ensure_ascii=False, default=str, sort_keys=True), file=fh)
            results.append(pair)
    save(output, "sample.json", sample(results))
    summary = totals(results)
    save(output, "summary.json", summary)
    return summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("folder", "saved_layout", "columns", "output"):
        cli.add_argument(arg, type=Path)
    args = cli.parse_args()
    from stdnum.cn.uscc import is_valid

    from ..paths import REVENUE_PAIRS
    from ..research.cn_rd.holdout import frozen_sample, load_protocol

    summary = review(args.folder, args.saved_layout, args.columns, args.output,
                     json.loads(REVENUE_PAIRS.read_bytes()), set(frozen_sample(load_protocol())), is_valid)
    print(public_counts(summary))


if __name__ == "__main__":
    main()
