"""Check the frozen revenue pairs on a second PDF engine, keeping extensions separate."""
import argparse
from collections import defaultdict
from datetime import date
import json
from hashlib import sha256
from pathlib import Path

from ..storage import git_marker
from . import revenue_pages as pages, revenue_pairs as pairs, revenue_rows as rows
from .archive_growth import digest
from .income_check import index_income
from .statement_recovery import published

OUTCOMES = ("equal", "rounded", "different")
CELLS = ("amount", "step", "prior", "prior_step", "scale", "currency")
SCREENS = ("numeric", "currency", "issuer", "stable", "screened", "retrieved")


def grade(java, alternate, status):
    if status != "ok":
        return status
    if java and alternate:
        return "agree" if all(getattr(java, k) == getattr(alternate, k) for k in CELLS) else "conflict"
    if java or alternate:
        return "java_only" if java else "pdfbox_only"
    return "neither"


def use(initial, agreement, second):
    return second == "agree" and (initial == "split_page" or initial == "candidate" and agreement == "agree")


def by_day(index, security, documents):
    """Only suppress later type 1 values of this instrument in the sensitivity.

    Ambiguous instruments, earlier, undated and conflicting same-day records
    still block the check. The dated comparative remains a separate record.
    """
    def later(stamp, day):
        if not stamp:
            return False
        if len(stamp) != 8 or not stamp.isdigit():
            raise ValueError("Invalid reference date")
        return date.fromisoformat(stamp) > date.fromisoformat(day)

    dated = {}
    for doc in documents:
        day = published(doc)
        key = security[:6], doc["year"] + "1231"
        dated[key] = [r for r in index.get(key, [])
                      if not (r["ts_code"] == security and r["report_type"] == "1"
                              and later(r["f_ann_date"], day))]
    return dated


def checked_page(folder, interval, expected):
    path = folder / (interval["sha256"] + ".json")
    row = pages.verified(interval, path)
    if digest(path) != expected:
        raise ValueError("Different page content")
    return row


def locked(path, expected, lines=False):
    if path.is_symlink() or not path.is_file() or digest(path) != expected:
        raise ValueError("Missing or changed file " + path.name)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("File changed while reading")
    return [json.loads(line) for line in raw.splitlines()] if lines else json.loads(raw)


def original(data, previous, proof):
    old = locked(previous / "review.jsonl", proof["review"], lines=True)
    sample = locked(previous / "sample.json", proof["sample"])
    frozen = pairs.groups(pairs.unique(data["universe"], "sha256"), pairs.unique(data["receipts"], "sha256"))
    if set(pairs.unique(old, "code")) != set(frozen) or pairs.sample(old) != sample:
        raise ValueError("Incomplete first review or different initial draw")
    for pair in old:
        keys = frozen[pair["code"]]
        if len(keys) == 2:
            if [d["sha256"] for d in pair["documents"]] != keys:
                raise ValueError("Changed document pair")
        elif pair["numeric"] != "multi_version" or pair["versions"] != keys:
            raise ValueError("Ambiguous pair must remain blocked")
    return old, set(sample["unreadable"])


def confirm(data, previous, entries, extended, box, proof):
    docs = pairs.unique([d for r in previous for d in r.get("documents", ())], "sha256")
    receipts = pairs.unique(data["receipts"], "sha256")
    extra = []
    for group in ("saved", "fresh"):
        name = "extra-" + group
        rows_in = pairs.pinned(extended / (name + ".csv"), proof[name])
        if [r["sha256"] for r in rows_in] != [r["sha256"] for r in data["receipts"] if r["status"] == group]:
            raise ValueError("Changed order of Java results")
        extra.extend(rows_in)
    java = pairs.unique(extra, "sha256")
    if set(docs) != set(java):
        raise ValueError("Incomplete Java results")
    for k, d in docs.items():
        row = java[k]
        if (set(row) != rows.JAVA_FIELDS | {"title_page", "years_page"}
                or any(row[f] != d["java"][f] for f in ("sha256", "layout_sha256"))
                or d["java"]["status"] != "split_page"
                and {field: row[field] for field in rows.JAVA_FIELDS} != d["java"]
                or row["status"] != "candidate" and (row["title_page"] or row["years_page"])):
            raise ValueError("Cross-page option changed another field or report")

    identity = box / "inputs.json"
    if identity.is_symlink() or not identity.is_file():
        raise ValueError("Missing reader manifest")
    meta = json.loads(identity.read_bytes())
    sources = ("universe", "receipts", "baseline-saved", "baseline-fresh", "columns-saved", "columns-fresh")
    if (meta["reader"] != pages.PDFBOX or meta["script"] != digest(Path(pages.__file__))
            or meta["inputs"] != {k: proof[k] for k in sources}):
        raise ValueError("Reader or input mismatch")
    committed = locked(box / "complete.json", proof["complete"])
    if set(committed) != {d["sha256"] for d, _ in entries} or len(committed) != len(entries):
        raise ValueError("Unexpected PDFBox manifest")
    audit, readings = {}, {}
    for doc, interval in entries:
        k = doc["sha256"]
        if (box / "STOP").exists():
            raise InterruptedError("Stopped before completing the review")
        checked = checked_page(box, interval, committed[k])
        other = rows.independent([checked["text"]], int(doc["year"]))
        value = rows.java_result(java[k], receipts[k], window=interval)
        label = docs[k]["java"]["status"]
        match = grade(value, other, checked["status"])
        audit[k] = dict(initial=label, java=java[k]["status"], alternate=match, interval=interval)
        if use(label, docs[k]["outcome"], match):
            readings[k] = value
    return readings, audit


def sensitivity(target, documents, values, master, names, refs):
    dates = by_day(refs, master["ts_code"], documents)
    local = pairs.classify(documents, values, master, names, dates)
    if local["numeric"] != target["numeric"] or target["screened"] and not local["screened"]:
        raise ValueError("Scope or amounts changed in the date comparison")
    return local


def evaluate(data, previous, sample, readings):
    """Partition by the frozen result before any second-engine comparison."""
    refs = index_income(data["references"])
    receipts = pairs.unique(data["receipts"], "sha256")
    master = {r["ts_code"][:6]: r for r in data["listings"]}
    if len(master) != len(data["listings"]):
        raise ValueError("Ambiguous listing")
    names = defaultdict(list)
    for r in data["names"]:
        names[r["ts_code"][:6]].append(r)
    for r in previous:
        code = r["code"]
        if r["numeric"] == "multi_version":
            continue
        docs = r["documents"]
        audited = [readings.get(d["sha256"]) for d in docs]
        common = master[code], names[code], refs
        if r["numeric"] in OUTCOMES:
            values = [rows.java_result(d["java"], receipts[d["sha256"]]) for d in docs]
            if pairs.classify(docs, values, *common) != r or any(
                    b and a != b for a, b in zip(values, audited, strict=True)):
                raise ValueError("Cannot reproduce the original comparison")
            target, group = r, "original"
        elif any(d["java"]["status"] == "split_page" for d in docs):
            group = "inspected" if code in sample else "remaining"
            if not all(audited):
                yield group, False, r, r
                continue
            docs = [d | dict(currency=rows.confirmed_currency(v, d["issuer"]), outcome="agree")
                    for d, v in zip(docs, audited, strict=True)]
            values = audited
            target = pairs.classify(docs, values, *common)
        else:
            continue
        yield group, all(audited), target, sensitivity(target, docs, values, *common)


def table(records):
    counts = pairs.totals(records)
    return {stage: [counts[stage][outcome] for outcome in OUTCOMES] for stage in SCREENS}


def summarize(audit, evaluated):
    """Only the fixed counts below are eligible for export."""
    def reports(kind):
        items = [r for r in audit.values() if r["initial"] == kind]
        categories = ("agree", "java_only", "pdfbox_only", "conflict", "neither",
                      "reader_error", "oversize", "timeout")
        counts = [sum(r["alternate"] == name for r in items) for name in categories]
        if sum(counts) != len(items):
            raise ValueError("Unknown reader status")
        return dict(zip(categories, counts, strict=True))

    def cohort(group):
        records = [t for t in evaluated if t[0] == group]
        full = [r for _, _, r, _ in records]
        dates = [d for _, _, _, d in records]
        return dict(eligible=len(full), baseline=table(full),
                    checked=table([r for _, ok, r, _ in records if ok]),
                    dated=table(dates),
                    conflicts=sum("conflicting_reference" in r["reference"] for r in full),
                    without_conflict=sum("conflicting_reference" in r["reference"] and
                                 "conflicting_reference" not in d["reference"]
                                 for r, d in zip(full, dates, strict=True)))

    return dict(single=reports("candidate"), split=reports("split_page"),
                **{group: cohort(group) for group in ("original", "inspected", "remaining")})


def review(job, columns, previous, extended, box, output, proof, excluded):
    if output.exists() or output != output.resolve() or any(git_marker(p) for p in output.parents):
        raise ValueError("Use a new absolute private directory outside Git")
    data = pairs.inputs(job, proof, excluded)
    old, sample = original(data, previous, proof)
    entries = pages.select(job, columns, proof, excluded)
    readings, audit = confirm(data, old, entries, extended, box, proof)
    evaluated = list(evaluate(data, old, sample, readings))
    summary = summarize(audit, evaluated)
    output.mkdir(mode=0o700)
    pairs.save(output, "readings.json", audit)
    pairs.save(output, "pairs.json", [
        dict(group=g, both=ok, code=r["code"], numeric=r["numeric"], reference=r["reference"],
             dated=d["reference"], screened=r["screened"], dated_screened=d["screened"])
        for g, ok, r, d in evaluated])
    pairs.save(output, "summary.json", summary)
    return summary


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("job", "columns", "previous", "extended", "box", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    from ..paths import REVENUE_PAIRS, REVENUE_CONTINUATIONS
    from ..research.cn_rd.holdout import frozen_sample, load_protocol

    proof = json.loads(REVENUE_PAIRS.read_bytes()) | json.loads(REVENUE_CONTINUATIONS.read_bytes())
    summary = review(**vars(args), proof=proof, excluded=set(frozen_sample(load_protocol())))
    print("export const continuations = " + json.dumps(summary, separators=(",", ":")) + ";")


if __name__ == "__main__":
    main()
