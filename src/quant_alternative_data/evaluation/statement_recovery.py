"""Replay the unresolved development layouts, keeping related accounting fields separate."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import subprocess

from ..storage import git_marker
from .benchmarks.run import sample
from .benchmarks.score import completed, matches, supplement
from .income_check import cents, index_income
from . import revenue_parts, statement_pages
from .statement_check import FIELDS, load_indexes


GROUPS = {"both": 62, "income": 181, "statements": 8}
COLUMNS = {"revenue": ("report", "revenue"), **FIELDS, "total_revenue": ("report", "total_revenue")}
MANIFEST = ["code", "year", "group", "sha256", "layout_sha256", "pages"]
DETAILS = ["page", "line", "heading_page", "columns", "scale", "amount", "step"]
RESULT = ["sha256", "layout_sha256", "field", "status", *DETAILS]
VISUAL = ["sha256", "year", "field", "page", "basis", "currency", "scale", "amount", "step"]
ABSENT = {"empty_text", "no_heading", "period", "unit", "columns", "row", "conflict"}


def published(doc):
    match = re.fullmatch(r"https?://static\.cninfo\.com\.cn/finalpage/(\d{4}-\d{2}-\d{2})/\d+\.[pP][dD][fF]",
                         doc["url"])
    if not match:
        raise ValueError("Missing CNINFO publication date")
    return date.fromisoformat(match[1]).strftime("%Y%m%d")


def selected(scan, benchmark, statements):
    """Rebuild the queue from full earlier batches, without looking at reference amounts."""
    docs = sample(scan)
    if len({(d["code"], d["year"]) for d in docs}) != len(docs):
        raise ValueError("Multiple versions in the single-document sample")
    results = completed(benchmark, docs)
    reports = completed(statements, docs, ("statements",))["statements"]
    if any(len(rows) != len(docs) for rows in [*results.values(), reports]):
        raise ValueError("Incomplete earlier benchmark")
    blocks = {name: [] for name in GROUPS}
    for i, doc in enumerate(docs):
        if doc["group"] not in {"candidate", "needs_review"}:
            raise ValueError("Unexpected scan status")
        published(doc)
        lead = supplement(*(results[t][i] for t in ("local", "ashare", "moqian")))
        income = doc["group"] != "candidate" and lead != "lead"
        error = bool(reports[i].get("error"))
        if not (income or error):
            continue
        group = "both" if income and error else "income" if income else "statements"
        blocks[group].append(dict(doc, group=group))
    if {k: len(v) for k, v in blocks.items()} != GROUPS:
        raise ValueError("Unexpected development strata")
    return [doc for block in blocks.values() for doc in sorted(block, key=lambda d: d["sha256"])]


def extract(root, doc):
    relative = Path(doc["path"])
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Invalid archive path")
    path = (root / relative).resolve(strict=True)
    if path != root / relative or not path.is_file():
        raise ValueError("Outside archive")
    data = path.read_bytes()
    if sha256(data).hexdigest() != doc["sha256"]:
        raise ValueError("Changed original")
    command = [
        "bwrap", "--unshare-all", "--new-session", "--die-with-parent", "--clearenv",
        "--setenv", "PATH", "/usr/bin", "--setenv", "HOME", "/tmp", "--tmpfs", "/tmp",
        "--ro-bind", "/usr", "/usr", "--symlink", "usr/lib", "/lib",
        "--symlink", "usr/lib", "/lib64", "--symlink", "usr/bin", "/bin", "--chdir", "/tmp",
        "/usr/bin/pdftotext", "-layout", "-enc", "UTF-8", "-", "-",
    ]
    text = subprocess.run(command, input=data, capture_output=True, timeout=55, check=True).stdout
    if not text.endswith(b"\f"):
        raise ValueError("Layout requires page separators")
    return text


def receipt(doc, text):
    return {k: doc[k] for k in MANIFEST[:4]} | {
        "layout_sha256": sha256(text).hexdigest(), "pages": str(text.count(b"\f"))}


def layout_file(folder, doc):
    key = doc["sha256"]
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("Invalid PDF identifier")
    return folder / "layout" / (key + ".txt")


def prepare(docs, archive, folder, verify=False):
    if folder.is_symlink() or (folder / "layout").is_symlink() or (folder / "layouts.csv").is_symlink():
        raise ValueError("Unexpected layout symlink")
    folder = folder.resolve()
    if any(git_marker(p) for p in [folder, *folder.parents]):
        raise ValueError("Use a private output directory outside Git")
    root = archive.resolve(strict=True)
    if not verify:
        folder.mkdir(mode=0o700)
        (folder / "layout").mkdir(mode=0o700)
    manifest = folder / "layouts.csv"
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=MANIFEST)
    writer.writeheader()
    for doc in docs:
        if (folder / "STOP").exists():
            raise InterruptedError("Stopped before completing layout check")
        dest = layout_file(folder, doc)
        text = extract(root, doc)
        if verify:
            if dest.is_symlink() or dest.read_bytes() != text:
                raise ValueError("Changed layout")
        else:
            with dest.open("xb") as target:
                target.write(text)
        writer.writerow(receipt(doc, text))
    encoded = buf.getvalue().encode()
    if verify:
        if manifest.read_bytes() != encoded:
            raise ValueError("Layout receipts differ")
    else:
        with manifest.open("xb") as target:
            target.write(encoded)
    return {"documents": len(docs), "manifest": sha256(encoded).hexdigest(), "replayed": verify}


def reference(doc, field, index):
    rows = index.get((doc["code"], doc["year"] + "1231"), [])
    if len({r["ts_code"] for r in rows}) > 1:
        return "ambiguous_security", []
    column = COLUMNS[field][1]
    current = [r for r in rows if r["report_type"] == "1" and r[column]]
    if not current:
        return "no_reference", []
    if len({cents(r[column]) for r in current}) != 1:
        return "conflicting_reference", []
    publication = published(doc)
    dated = [r[column] for r in current if r["f_ann_date"] == publication]
    return ("dated" if dated else "different_date"), dated


def compare(doc, field, amount, step, index):
    """Match amount and actual announcement on one unambiguous consolidated record."""
    reason, dated = reference(doc, field, index)
    if not dated:
        return reason
    if any(cents(x) == amount for x in dated):
        return "same"
    if any(matches(x, amount, step) for x in dated):
        return "rounded"
    if field == "rd_expenses" and amount and any(matches(x, -amount, step) for x in dated):
        return "opposite_sign"
    return "different_amount"


def monetary(row):
    if row["scale"] not in {"0", "3", "4", "6"} or any(
            not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,21})(?:\.[0-9]{1,2})?", row[key]) for key in ("amount", "step")):
        raise ValueError("Invalid currency amount or scale")
    amount, step = Decimal(row["amount"]), Decimal(row["step"])
    unit = Decimal(10) ** int(row["scale"])
    if step not in (unit, unit / 10, unit / 100) or amount % step:
        raise ValueError("Invalid currency precision")
    return amount, step


def validate(row, field, record, pages):
    if not row or None in row or None in row.values() or row["field"] != field or any(
            row[key] != record[key] for key in ("sha256", "layout_sha256")):
        raise ValueError("Missing, malformed or out-of-order Java result")
    if row["status"] in ABSENT:
        if any(row[key] for key in DETAILS):
            raise ValueError("Amount or location attached to failure")
        return
    if row["status"] != "candidate":
        raise ValueError("Unknown reader status")
    if any(not re.fullmatch(r"[1-9][0-9]{0,6}", row[k]) for k in DETAILS[:4]):
        raise ValueError("Invalid coordinate")
    page, line, start, columns = (int(row[k]) for k in DETAILS[:4])
    if not (1 <= start <= page <= len(pages) and page - start <= 3 and columns in (2, 4)):
        raise ValueError("Invalid page or column")
    lines = pages[page - 1].split("\n")
    if line > len(lines) or not lines[line - 1].strip():
        raise ValueError("Invalid line")
    return monetary(row)


def verified_rows(docs, folder, candidate, indexes):
    if any(p.is_symlink() for p in [folder, folder / "layout", folder / "layouts.csv", candidate]):
        raise ValueError("Unexpected layout symlink")
    with (folder / "layouts.csv").open(newline="") as a, candidate.open(newline="") as b:
        manifest, results = csv.DictReader(a), csv.DictReader(b)
        if manifest.fieldnames != MANIFEST or results.fieldnames != RESULT:
            raise ValueError("Wrong CSV columns")
        for doc, record in zip(docs, manifest, strict=True):
            source = layout_file(folder, doc)
            if source.is_symlink():
                raise ValueError("Unexpected layout symlink")
            text = source.read_bytes()
            if not text.endswith(b"\f") or receipt(doc, text) != record:
                raise ValueError("Unmatched layout receipt")
            pages = text.decode().split("\f")[:-1]
            for field, (table, _) in COLUMNS.items():
                row = next(results, None)
                value = validate(row, field, record, pages)
                outcome = compare(doc, field, *value, indexes[table]) if value else row["status"]
                yield doc, field, row, outcome
        if next(results, None) is not None:
            raise ValueError("Extra Java result")


def relevant(group, field):
    primary = "income" if field in {"revenue", "total_revenue"} else "statements"
    return group in ("both", primary)


def visual_rows(path, docs, folder, indexes):
    """Treat direct page readings as a different method. Never fill the Java results."""
    by_id = {d["sha256"]: d for d in docs}
    pages = {}
    with (folder / "layouts.csv").open(newline="") as source:
        for receipt_row in csv.DictReader(source):
            pages[receipt_row["sha256"]] = int(receipt_row["pages"])
    if path.is_symlink():
        raise ValueError("Unexpected visual receipt link")
    with path.open(newline="") as source:
        readings = csv.DictReader(source)
        if readings.fieldnames != VISUAL:
            raise ValueError("Wrong visual columns")
        for row in readings:
            doc = by_id.get(row["sha256"])
            field = row["field"]
            if (not doc or None in row or None in row.values() or field not in COLUMNS
                    or not relevant(doc["group"], field) or doc["year"] != row["year"]
                    or row["currency"] != "CNY" or row["basis"] != "consolidated"
                    or not re.fullmatch(r"[1-9]\d{0,4}", row["page"])
                    or int(row["page"]) > pages[doc["sha256"]]):
                raise ValueError("Unmatched visual reading")
            table, _ = COLUMNS[field]
            yield doc, field, row, compare(doc, field, *monetary(row), indexes[table])


def summary(rows, readings=(), detailed=False):
    counts = {g: defaultdict(Counter) for g in GROUPS}
    outcomes, visual = {}, {}
    review = []
    groups = {}
    for doc, field, row, outcome in rows:
        key = doc["sha256"], field
        group = doc["group"]
        if key in outcomes or groups.setdefault(key[0], group) != group or field not in COLUMNS:
            raise ValueError("Duplicate or inconsistent result")
        outcomes[key] = outcome
        counts[group][field][outcome] += 1
        if detailed and outcome != "same" and relevant(group, field):
            review.append(dict(sha256=key[0], field=field, page=row["page"], outcome=outcome))
    if Counter(groups.values()) != GROUPS:
        raise ValueError("Missing documents")
    for group, n in GROUPS.items():
        if any(counts[group][f].total() != n for f in COLUMNS):
            raise ValueError("Missing fields")
    queue = {f: sum((counts[g][f] for g in GROUPS if relevant(g, f)), Counter()) for f in COLUMNS}
    checks = defaultdict(Counter)
    for doc, field, row, outcome in readings:
        key = doc["sha256"], field
        if key in visual or outcomes.get(key) not in {"empty_text", "no_heading"}:
            raise ValueError("Visual reading would replace an existing result")
        visual[key] = outcome
        checks[field][outcome] += 1
    # Each of the original 243 reports contributes once. A different accounting
    # field stays in its own category even if the two monetary amounts are equal.
    partition = Counter()
    for key, group in groups.items():
        if not relevant(group, "revenue"):
            continue
        for statuses, field, label in ((outcomes, "revenue", "java"),
                                       (visual, "revenue", "visual"),
                                       (outcomes, "total_revenue", "total_java"),
                                       (visual, "total_revenue", "total_visual")):
            if statuses.get((key, field)) == "same":
                partition[label] += 1
                break
        else:
            partition[outcomes[key, "revenue"]] += 1
    result = dict(documents=len(groups), original_gaps=queue, by_group=counts,
                  revenue_partition=partition, visual=checks, visual_documents=len({r[0] for r in visual}))
    if detailed:
        for row in review:
            outcome = visual.get((row["sha256"], row["field"]))
            if outcome:
                row["visual"] = outcome
        result["review"] = review
    return result


def run(args):
    docs = selected(args.scan, args.benchmark, args.statements)
    if args.action == "prepare":
        return prepare(docs, args.archive, args.folder, args.verify)
    indexes = load_indexes(args.statements)
    with (args.benchmark / "income.csv").open(newline="") as source:
        reader = csv.DictReader(source)
        required = {"ts_code", "end_date", "f_ann_date", "report_type", "revenue", "total_revenue"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Incomplete income export")
        indexes["report"] = index_income(reader)
    files = {"manifest": args.folder / "layouts.csv", "candidates": args.candidates,
             "revenue_export": args.benchmark / "income.csv",
             **{k: args.statements / (k + ".csv") for k in ("income", "balancesheet", "cashflow")}}
    readings = ()
    if args.visual:
        files["visual"] = args.visual
        readings = visual_rows(args.visual, docs, args.folder, indexes)
    rows = list(verified_rows(docs, args.folder, args.candidates, indexes))
    readings = list(readings)
    result = summary(rows, readings, args.details)
    if args.parts:
        if not args.visual:
            raise ValueError("The component comparison requires the original visual readings")
        files["parts"] = args.parts
        result["revenue_parts"] = revenue_parts.assess(
            args.parts, args.folder, rows, readings, indexes["report"], published)
    result["reference"] = {
        field: Counter(reference(d, field, indexes[table])[0] for d in docs if relevant(d["group"], field))
        for field, (table, _) in COLUMNS.items()
    }
    result["fingerprints"] = {key: sha256(p.read_bytes()).hexdigest() for key, p in files.items()}
    if args.check_pages:
        if not args.visual:
            raise ValueError("The follow-up requires the original visual readings")
        paths = dict(zip(("readings", "page_check"), args.check_pages, strict=True))
        if any(not path.is_file() or path.is_symlink() for path in paths.values()):
            raise ValueError("Missing or linked follow-up")
        payload = {key: path.read_bytes() for key, path in paths.items()}
        result["fingerprints"].update({key: sha256(data).hexdigest() for key, data in payload.items()})
        with files["manifest"].open(newline="") as source:
            pages = {r["sha256"]: int(r["pages"]) for r in csv.DictReader(source)}

        def available(doc, field):
            return reference(doc, field, indexes[FIELDS[field][0]])[0] != "no_reference"

        def reconcile(doc, field, amount, step):
            return compare(doc, field, amount, step, indexes[FIELDS[field][0]])

        expected = statement_pages.pending(rows, readings, pages, available)
        follow = statement_pages.reconcile(payload["readings"], payload["page_check"], expected, reconcile)
        if not args.details:
            del follow["review"]
        result["follow_up"] = follow
    return result


def page_module(result):
    """Publish counts for the fixed development experiment, never private receipt fields."""
    partition = result["revenue_partition"]
    cases = {k: partition.get(k, 0) for k in ("java", "visual", "total_java", "total_visual",
                                       "no_heading", "different_date")}
    if sum(cases.values()) != GROUPS["both"] + GROUPS["income"]:
        raise ValueError("Review new categories before publishing")
    if result["visual_documents"] != 17 or not cases["visual"] or not cases["total_visual"]:
        raise ValueError("Missing page readings")
    fields = {}
    for field in FIELDS:
        row = result["original_gaps"][field]
        readings = result["visual"].get(field, {})
        fields[field] = {"java": row.get("same", 0), "visual": readings.get("same", 0),
                         "opposite": row.get("opposite_sign", 0) + readings.get("opposite_sign", 0),
                         "unavailable": result["reference"][field].get("no_reference", 0)}
    data = {"revenue": cases, "statements": GROUPS["both"] + GROUPS["statements"], "fields": fields}
    options = ""
    if "revenue_parts" in result:
        queue = result["revenue_parts"]["queue"]
        total = cases["total_java"] + cases["total_visual"]
        if (set(queue) - revenue_parts.SKIPPED - {"confirmed", "reference_check"}
                or any(type(n) is not int or n < 0 for n in queue.values())
                or sum(queue.values()) != total):
            raise ValueError("Incomplete component comparison")
        data["parts"] = {"checked": total, "confirmed": queue.get("confirmed", 0)}
        options = " --parts PARTS.csv"
    if "follow_up" in result:
        if "parts" not in data:
            raise ValueError("Publishing the follow-up requires --parts")
        remaining = {k: data["statements"] - sum(v.values()) for k, v in fields.items()}
        data["followUp"] = statement_pages.public_counts(result["follow_up"], result["fingerprints"], remaining)
        options += " --check-pages READINGS.csv CHECK.csv"
    return f"// Reviewed development counts. Rebuild with statement-recovery compare{options} --page.\n" + \
           "export const counts = " + json.dumps(data, indent=2, sort_keys=True) + ";"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("prepare", "compare"):
        cmd = commands.add_parser(name)
        cmd.add_argument("scan", type=Path, help="Fixed 1,900-document development scan")
        cmd.add_argument("benchmark", type=Path, help="Completed four-reader benchmark")
        cmd.add_argument("statements", type=Path, help="Completed three-statement check")
        cmd.add_argument("folder", type=Path, help="Private text and layout receipts")
        if name == "prepare":
            cmd.add_argument("archive", type=Path, help="PDF archive root")
            cmd.add_argument("--verify", action="store_true", help="Re-extract and compare existing files")
        else:
            cmd.add_argument("candidates", type=Path, help="Complete Java output CSV")
            cmd.add_argument("--visual", type=Path, help="Separate private page readings for unlocated tables")
            cmd.add_argument("--parts", type=Path,
                             help="Second-pass Java revenue components, requires --visual")
            cmd.add_argument("--check-pages", nargs=2, type=Path, metavar=("READINGS", "CHECK"),
                             help="Separate follow-up readings and their Java check, requires --visual and also --parts with --page")
            output = cmd.add_mutually_exclusive_group()
            output.add_argument("--details", action="store_true", help="Include private review queue")
            output.add_argument("--page", action="store_true", help="Print reviewed public counts module")
    args = parser.parse_args()
    result = run(args)
    if args.action == "compare" and args.page:
        print(page_module(result))
    else:
        print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
