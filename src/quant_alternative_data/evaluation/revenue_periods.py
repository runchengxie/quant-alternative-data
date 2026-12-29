"""Resolve remaining paired revenue readings without replacing prior decisions."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from hashlib import sha256, sha512
from pathlib import Path

from ..storage import git_marker
from . import period_columns
from . import revenue_continuations as join
from . import revenue_pages as pages
from . import revenue_pairs as pairs
from . import revenue_rows as rows
from .archive_growth import digest
from .income_check import index_income

BASES = ("years", "repeated", "relative")
MANIFEST = ["code", "year", "group", "sha256", "layout_sha256", "pages"]


def load(job, previous, results, proof, excluded):
    data = pairs.inputs(job, proof, excluded)
    original, _ = join.original(data, previous, proof)
    checked = join.locked(results / "pairs.json", proof["pairs"])
    readings = join.locked(results / "readings.json", proof["readings"])
    summary = join.locked(results / "summary.json", proof["summary"])
    counts = [summary[g]["checked"]["numeric"] for g in ("original", "inspected", "remaining")]
    if [sum(group) for group in counts] != [779, 5, 79] or sum(group[2] for group in counts) != 36:
        raise ValueError("Changed earlier sample")
    complete = {r["code"] for r in checked if r["both"] and r["numeric"] in join.OUTCOMES}
    failed = [r for r in original if r["numeric"] == "unreadable" and r["code"] not in complete]
    if (
        len(complete) != 863
        or len(failed) != 86
        or sum(r["numeric"] == "multi_version" for r in original) != 1
    ):
        raise ValueError("Expected original 950 securities including all 86 unresolved pairs")
    controls = set()
    by_hash = pairs.unique([d for r in failed for d in r["documents"]], "sha256")
    for k, doc in by_hash.items():
        old = readings.get(k)
        if old and join.use(old["initial"], doc["outcome"], old["alternate"]):
            controls.add(k)
    receipts = [r for r in data["receipts"] if r["sha256"] in by_hash]
    if len(receipts) != 172 or any(r["status"] != "saved" for r in receipts) or len(controls) != 29:
        raise ValueError("Different layouts or earlier independent readings")
    return data, failed, receipts, controls, readings


def manifest(receipts, output):
    private(output)
    with output.open("x", encoding="ascii", newline="") as stream:
        w = csv.DictWriter(stream, MANIFEST, lineterminator="\n")
        w.writeheader()
        for row in receipts:
            w.writerow({k: ("income" if k == "group" else row[k]) for k in MANIFEST})


def candidates(columns, proof, receipts):
    audit = pairs.pinned(columns, proof["columns"])
    index = {}
    for row, source in zip(audit, receipts, strict=True):
        mode = row.pop("basis")
        key = source["sha256"]
        if mode in BASES and row["status"] == "candidate":
            w = {"sha256": key, "first": int(row["title_page"]), "last": int(row["page"])}
            if w["last"] - w["first"] not in (0, 1) or mode == "relative" and w["first"] != w["last"]:
                raise ValueError("Unexpected annual period span")
        elif (mode, row["status"]) in {("unresolved", "row"), ("multiple", "repeated")}:
            w = {"sha256": key, "first": 0, "last": 0}
        else:
            raise ValueError("Unknown fiscal basis")
        value = rows.java_result(row, source, window=w)
        if (value is None) != (mode not in BASES):
            raise ValueError("Missing or unexpected amount")
        index[key] = (mode, value, w)
    return index


def intervals(data, readings, index):
    docs = pairs.unique(data["universe"], "sha256")
    return [
        (docs[k], w)
        for k, (_, value, w) in sorted(index.items())
        if value is not None and readings.get(k, {}).get("interval") != w
    ]


def extract(entries, archive, runtime, jar, out, resume):
    if (
        jar.resolve() != jar
        or not jar.is_file()
        or sha512(jar.read_bytes()).hexdigest() != pages.PDFBOX
        or runtime.resolve() != runtime
    ):
        raise ValueError("Expected pinned PDFBox distribution and canonical Java runtime")
    identity = {
        "reader": pages.PDFBOX,
        "java": digest(runtime / "bin/java"),
        "modules": digest(runtime / "lib/modules"),
        "script": digest(Path(pages.__file__)),
        "intervals": sha256(json.dumps([w for _, w in entries], sort_keys=True).encode()).hexdigest(),
    }
    return pages.run(entries, archive, out, runtime, jar, identity, resume)


def inspect(doc, receipt, index, folder, page):
    mode, value, interval = index
    if value is None:
        return "unresolved"
    if page["status"] != "ok":
        return "reader_error"
    body = pairs.read_page_data(folder, receipt)
    start, end = interval["first"], interval["last"]
    text = "\n".join(body[start - 1 : end])
    result = []
    for text_source in (text, page["text"]):
        other, amount = period_columns.alternate(text_source, int(doc["year"]), start != end)
        status = join.grade(value, amount, "ok")
        if amount is not None and other != mode:
            return "conflict"
        result.append(status)
    if "conflict" in result:
        return "conflict"
    if result[0] != "agree":
        return "layout_only"
    return "agree" if result[1] == "agree" else "second_missing"


def verify(frozen, index, extended, saved, old_box, new_box, proof):
    data, failed, receipts, controls, readings = frozen
    docs = pairs.unique([r for p in failed for r in p["documents"]], "sha256")
    extra = pairs.unique(pairs.pinned(extended / "extra-saved.csv", proof["extra-saved"]), "sha256")
    old = join.locked(old_box / "complete.json", proof["complete"])
    new = join.locked(new_box / "complete.json", proof["windows"])
    if set(new) != {r["sha256"] for r, _ in intervals(data, readings, index)}:
        raise ValueError("Changed set of new statement windows")
    decisions, values = {}, {}
    for source in receipts:
        key = source["sha256"]
        if any((p / "STOP").exists() for p in (extended, saved, old_box, new_box)):
            raise InterruptedError("Paused before completing verification")
        mode, amount, w = index[key]
        status = "unresolved"
        if amount is not None:
            box, seal = (new_box, new) if key in new else (old_box, old)
            check = join.checked_page(box, w, seal[key])
            status = inspect(docs[key], source, index[key], saved, check)
        known = key in controls
        if known:
            verified = rows.java_result(extra[key], source, window=readings[key]["interval"])
            if not verified or amount and join.grade(verified, amount, "ok") != "agree":
                raise ValueError("Different amount on a control")
            values[key] = verified
        elif status == "agree":
            values[key] = amount
        decisions[key] = {"control": known, "status": status, "basis": mode}
    return decisions, values


def evaluate(data, failed, decisions, values):
    refs = index_income(data["references"])
    master = {r["ts_code"][:6]: r for r in data["listings"]}
    if len(master) != len(data["listings"]):
        raise ValueError("Ambiguous listing")
    names = defaultdict(list)
    for r in data["names"]:
        names[r["ts_code"][:6]].append(r)
    for previous in failed:
        code, docs = previous["code"], previous["documents"]
        keys = [doc["sha256"] for doc in docs]
        sides = sum(k in values for k in keys)
        if sides < 2:
            yield sides, "incomplete", previous, previous
            continue
        # A prior positive control retains its original explicit dates, even
        # when the new reader could not locate it or used a different header.
        added = [decisions[k]["basis"] for k in keys if not decisions[k]["control"]]
        if not added:
            raise ValueError("A completed pair cannot re-enter the extension")
        group = max(added, key=BASES.index)
        cells = [values[k] for k in keys]
        docs = [
            doc | {"currency": rows.confirmed_currency(cell, doc["issuer"]), "outcome": "agree"}
            for doc, cell in zip(docs, cells, strict=True)
        ]
        common = master[code], names[code], refs
        target = pairs.classify(docs, cells, *common)
        yield sides, group, target, join.sensitivity(target, docs, cells, *common)


def summarize(decisions, evaluated):
    """Export fixed integer counts only. Each newly completed pair enters one group."""
    reports = ("agree", "unresolved", "reader_error", "layout_only", "second_missing", "conflict")

    def tally(control):
        records = [r for r in decisions.values() if r["control"] == control]
        counts = Counter(r["status"] for r in records)
        if counts.keys() - set(reports):
            raise ValueError("Unrecognized reader outcome")
        valid = Counter(r["basis"] for r in records if r["status"] == "agree")
        if valid.keys() - set(BASES):
            raise ValueError("Unrecognized annual header")
        return {name: counts[name] for name in reports} | {b: valid[b] for b in BASES}

    def tables(basis):
        cohort = [r for r in evaluated if r[1] == basis]
        baseline = join.table([r for _, _, r, _ in cohort])
        dated = join.table([r for _, _, _, r in cohort])
        if sum(baseline["numeric"]) != len(cohort) or baseline["numeric"] != dated["numeric"]:
            raise ValueError("Inconsistent revenue pair")
        return {"baseline": baseline, "dated": dated}

    initial = {k: [0, 0, 0] for k in ("row", "year_labels", "split", "other")}
    for n, _, pair, _ in evaluated:
        labels = [doc["java"]["status"] for doc in pair["documents"]]
        if len(labels) != 2 or n not in (0, 1, 2):
            raise ValueError("Expected a pair of annual reports")
        group = "split" if "split_page" in labels else "other"
        if labels[0] == labels[1] and labels[0] in ("row", "year_labels"):
            group = labels[0]
        initial[group][n] += 1
    sides = [sum(n == i for n, *_ in evaluated) for i in range(3)]
    known, added = tally(True), tally(False)
    if (
        len(evaluated) * 2 != len(decisions)
        or sum(sides) != len(evaluated)
        or sides[1] + 2 * sides[2] != sum(r["control"] for r in decisions.values()) + added["agree"]
        or any((n == 2) != (group in BASES) for n, group, *_ in evaluated)
    ):
        raise ValueError("Mismatch between individual readings and pairs")
    return dict(
        sides=sides, initial=initial, controls=known, additional=added, **{b: tables(b) for b in BASES}
    )


def private(output):
    if (
        output.exists()
        or output.is_symlink()
        or output != output.resolve()
        or any(git_marker(p) for p in output.parents)
    ):
        raise ValueError("Use a new absolute private path outside Git")


def review(frozen, index, extended, saved, old_box, new_box, output, proof):
    private(output)
    data, failed = frozen[:2]
    decisions, values = verify(frozen, index, extended, saved, old_box, new_box, proof)
    evaluated = list(evaluate(data, failed, decisions, values))
    summary = summarize(decisions, evaluated)
    output.mkdir(mode=0o700)
    pairs.save(output, "readings.json", decisions)
    pairs.save(
        output,
        "pairs.json",
        [
            {
                "sides": n,
                "group": g,
                "code": r["code"],
                "numeric": r["numeric"],
                "reference": r["reference"],
                "dated": d["reference"],
                "screened": r["screened"],
                "dated_screened": d["screened"],
            }
            for n, g, r, d in evaluated
        ],
    )
    pairs.save(output, "summary.json", summary)
    return summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest="action", required=True)
    for action, paths in (
        ("manifest", ()),
        ("pages", ("columns", "archive", "runtime", "pdfbox")),
        ("review", ("columns", "extended", "saved", "old_box", "new_box")),
    ):
        sub = cmd.add_parser(action)
        for key in ("job", "previous", "results", *paths, "output"):
            sub.add_argument(key, type=Path)
        if action == "pages":
            sub.add_argument("--resume", action="store_true")
    args = cli.parse_args()
    from ..paths import REVENUE_CONTINUATIONS, REVENUE_PAIRS, REVENUE_PERIODS
    from ..research.cn_rd.holdout import frozen_sample, load_protocol

    proof = {}
    for source in (REVENUE_PAIRS, REVENUE_CONTINUATIONS, REVENUE_PERIODS):
        proof.update(json.loads(source.read_bytes()))
    frozen = load(args.job, args.previous, args.results, proof, set(frozen_sample(load_protocol())))
    if args.action == "manifest":
        manifest(frozen[2], args.output)
        if digest(args.output) != proof["manifest"]:
            raise ValueError("Unexpected manifest. Do not run the Java audit.")
        return
    index = candidates(args.columns, proof, frozen[2])
    if args.action == "pages":
        todo = intervals(frozen[0], frozen[4], index)
        print(extract(todo, args.archive, args.runtime, args.pdfbox, args.output, args.resume))
        return
    summary = review(frozen, index, args.extended, args.saved, args.old_box, args.new_box, args.output, proof)
    print("export const periods = " + json.dumps(summary, separators=(",", ":")) + ";")


if __name__ == "__main__":
    main()
