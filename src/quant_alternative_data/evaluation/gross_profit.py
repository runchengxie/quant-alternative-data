"""Audit two dated annual reports and compare total and main-business gross profit."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import json
from pathlib import Path

from ..storage import git_marker
from . import business_pages as pages, business_reference as reference, business_rows as rows
from . import gross_signal as signal, revenue_continuations as cc, revenue_pairs as pairs, revenue_rows as rr
from .statement_recovery import monetary, published

STEPS = ("java", "assets", "confirmation", "currency", "identity", "listing", "dates", "included")


@dataclass(frozen=True)
class Read:
    status: str
    currency: bool = False
    accounts: signal.Accounts | None = None
    now: tuple = ()
    prior: tuple = ()
    cells: tuple = ()


def reading(doc, note, asset, detail, income, capital):
    """Re-read cells before using any amount from the external reference."""
    if capital is None:
        return Read("assets_unavailable")
    year = int(doc["year"])
    amounts = tuple(rr.money(note[k], 0) for k in pages.COLUMNS[-12:])
    second = rows.note(detail, year)
    if second is None:
        return Read("note_missing")
    if second != (amounts, note["currency"] == "CNY"):
        return Read("note_conflict")
    statement = rows.income(income, year)
    if statement is None:
        return Read("income_missing")
    if statement[0] != amounts[-4:]:
        return Read("income_conflict")
    balance = rows.assets(capital, year)
    if balance is None:
        return Read("assets_missing")
    if balance[0] != monetary(asset):
        return Read("assets_conflict")
    if balance[0][0] <= 0:
        return Read("assets_nonpositive")
    currency = all((second[1], statement[1], balance[1])) or rr.unique(doc["issuer"], "glossary") == "CNY"
    fen = tuple(int(n * 100) for n, _ in amounts)
    now, prior = fen[:2] + fen[4:6], fen[2:4] + fen[6:8]
    accounts = signal.Accounts(now[0] - now[1], now[2] - now[3], int(balance[0][0] * 100))
    return Read("confirmed", currency, accounts, now, prior, (amounts[8], amounts[9], balance[0]))


def limit(pair, reports):
    if len(reports) != 2 or [d["year"] for d in pair["documents"]] != ["2024", "2025"]:
        raise ValueError("Require FY2024 and FY2025 in order")
    if any(r.status in pages.BLOCKS for r in reports):
        return "java"
    if any(r.status == "assets_unavailable" for r in reports):
        return "assets"
    if any(r.status != "confirmed" for r in reports):
        return "confirmation"
    if not all(r.currency for r in reports):
        return "currency"
    if pair["identity"] not in {"registration", "name_only"}:
        return "identity"
    if not pair["listed"] or pair["renamed"]:
        return "listing"
    for doc in pair["documents"]:
        year = int(doc["year"]) + 1
        if not f"{year}0101" <= published(doc) <= f"{year}0531":
            return "dates"
    return "included"


def strict(pair, external):
    return external and pair["identity"] == "registration" and pair["capture"] == ["retrieved", "retrieved"]


def manifest(folder, expected, keys):
    committed = cc.locked(folder / "complete.json", expected)
    if set(committed) != set(keys):
        raise ValueError("Unexpected or missing PDFBox receipt")
    return committed


def confirm(records, docs, box, previous_pages, proof, part):
    if set(records) != set(docs):
        raise ValueError("Mismatched annual sample")
    original = cc.locked(previous_pages / "complete.json", proof["complete"])
    checked = {}
    for kind in pages.KINDS:
        expected = {k for k, r in records.items() if kind in r["windows"]}
        checked[kind] = manifest(box / kind, proof["windows"][part][kind], expected)
    for k, r in records.items():
        if (box / "STOP").exists():
            raise InterruptedError("Stopped before completing business review")
        if any(r["doc"][key] != docs[k][key] for key in ("year", "url", "sha256")):
            raise ValueError("Document details differ from the frozen pair")
        if not r["windows"]:
            yield k, Read(r["note"]["status"])
            continue
        texts = {kind: cc.checked_page(box / kind, window, checked[kind][k])["text"]
                 for kind, window in r["windows"].items()}
        if "costs" not in texts:
            window = dict(sha256=k, first=int(r["sales"]["heading_page"]), last=int(r["sales"]["page"]))
            texts["costs"] = cc.checked_page(previous_pages, window, original[k])["text"]
        yield k, reading(docs[k], r["note"], r["assets"], texts["notes"], texts["costs"], texts.get("assets"))


def evaluate(old, reports, listings, industries, indexes):
    """Classify each exclusion once. Restrict the reference check to eligible pairs."""
    for pair in old:
        code = pair["code"]
        docs = pair["documents"]
        reads = [reports[d["sha256"]] for d in docs]
        status = limit(pair, reads)
        record = dict(code=code, status=status, documents=[d["sha256"] for d in docs])
        if status == "included":
            security = listings[code]
            matches = [reference.matched(security, d, r.cells, indexes) for d, r in zip(docs, reads, strict=True)]
            a, b = reads
            values = signal.Pair(a.accounts, b.accounts, industries.get(security), a.now == b.prior,
                                 strict(pair, all(matches)))
            record.update(observation=asdict(values), registration=pair["identity"] == "registration",
                          receipts=pair["capture"] == ["retrieved", "retrieved"], external=matches)
            yield record, values
        else:
            yield record, None


def summarize(reports, evaluated):
    records = [r for r, _ in evaluated]
    chosen = [r for r in records if r["status"] == "included"]
    values = [v for _, v in evaluated if v is not None]
    stages = Counter(r["status"] for r in records)
    if (not records or set(stages) - set(STEPS) or len(chosen) != len(values)
            or len(reports) != 2 * len(records) or len({r["code"] for r in records}) != len(records)):
        raise ValueError("Inconsistent paired counts")
    checks = dict(registration=sum(r["registration"] for r in chosen),
                  receipts=sum(r["receipts"] for r in chosen), external=sum(all(r["external"]) for r in chosen))
    return dict(n=len(records), readings=dict(sorted(Counter(r.status for r in reports.values()).items())),
                exclusions={s: stages[s] for s in STEPS}, checks=checks, estimates=signal.summarize(values))


def review(job, previous, scan, box, previous_pages, root, snapshots, output, part, proof, excluded):
    if output.exists() or output != output.resolve() or any(git_marker(p) for p in output.parents):
        raise ValueError("Use a new absolute private directory outside Git")
    data = pairs.inputs(job, proof, excluded)
    original, _ = cc.original(data, previous, proof)
    old = [r for r in original if r["numeric"] != "multi_version" and pages.phase(r["code"]) == part]
    docs = pairs.unique([d for r in old for d in r["documents"]], "sha256")
    records = pages.reports(job, scan, part, proof, excluded)
    reports = dict(confirm(records, docs, box, previous_pages, proof, part))
    listings = pairs.unique([dict(code=r["ts_code"][:6], security=r["ts_code"]) for r in data["listings"]], "code")
    symbols = {r["code"]: listings[r["code"]]["security"] for r in old}
    industries, indexes = reference.references(root, snapshots, proof, set(symbols.values()))
    evaluated = list(evaluate(old, reports, symbols, industries, indexes))
    result = summarize(reports, evaluated)
    output.mkdir(mode=0o700)
    pairs.save(output, "readings.json", {k: dict(status=v.status, currency=v.currency, now=v.now, prior=v.prior)
                                        for k, v in reports.items()})
    pairs.save(output, "pairs.json", [r for r, _ in evaluated])
    pairs.save(output, "summary.json", result)
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("job", "previous", "scan", "box", "previous_pages", "root", "snapshots", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--part", choices=pages.PARTS, required=True)
    args = cli.parse_args()
    from ..research.cn_rd.holdout import frozen_sample, load_protocol

    result = review(**vars(args), proof=pages.hashes(), excluded=set(frozen_sample(load_protocol())))
    print("export const " + args.part + " = " + json.dumps(result, allow_nan=False, separators=(",", ":")) + ";")


if __name__ == "__main__":
    main()
