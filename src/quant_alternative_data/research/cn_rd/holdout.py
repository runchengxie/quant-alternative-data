"""Check the CN1 holdout protocol, its sample manifest and the blinded review forms."""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re

from ...paths import ARTIFACTS, DEVELOPMENT_INDEX

FOLDER = ARTIFACTS / "cn1_holdout"
UNIVERSE = FOLDER / "universe.csv"
# The signed-off v1 protocol uses the original checkout names.
FROZEN_PATHS = {
    "studies/filings.csv": DEVELOPMENT_INDEX,
    "studies/exceptions.csv": ARTIFACTS / "studies/exceptions.csv",
    "audit_filings.py": FOLDER / "frozen/audit_filings.py.txt",
    "review_headers.py": FOLDER / "frozen/review_headers.py.txt",
}
PROTOCOL = FOLDER / "protocol.json"
CHINA = timezone(timedelta(hours=8))

MANIFEST_FIELDS = ["code", "year", "status", "revision", "url", "sha256", "public_date",
                   "observed_at", "missing_reason", "provenance", "protocol_sha256"]
FILE_FIELDS = ("revision", "url", "sha256", "public_date")
MISSING_REASONS = {"not_published", "delisted", "not_found", "access_failed", "unknown"}
FILING_URL = re.compile(
    r"https://static\.cninfo\.com\.cn/finalpage/(\d{4}-\d{2}-\d{2})/(\d+)\.PDF", re.ASCII)
SHA256 = re.compile(r"[0-9a-f]{64}")

REVIEW_FIELDS = ["sample_id", "sha256", "reviewer", "reviewed_at", "table_found",
                 "project_name", "item", "page", "stage", "delivery_evidence",
                 "delivery_page", "continuity", "note"]
ANSWERS = {"yes", "no", "unknown"}
STAGES = {"plan", "development", "validation", "customer_acceptance", "pilot_production",
          "award", "batch_delivery", "terminated", "unknown"}
CONTINUITY = {"same", "renamed", "no_followup", "unknown"}
PROJECT_FIELDS = ("project_name", "item", "page", "stage", "delivery_evidence",
                  "delivery_page", "continuity")


def digest(path):
    """Hash repository text with Git LF endings, including on Windows."""
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def read_csv(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != fields:
            raise ValueError(f"{path.name}: expected columns {fields}")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"{path.name}: malformed row")
    return rows


def write_csv(path, fields, rows):
    # "x" keeps a rerun from overwriting completed labels.
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def development_filings():
    with DEVELOPMENT_INDEX.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def load_protocol(path=PROTOCOL):
    """Load the protocol only while every file it depends on is unchanged."""
    protocol = json.loads(path.read_text(encoding="utf-8"))
    frozen = protocol["frozen_files"]
    if frozen.keys() != FROZEN_PATHS.keys() or protocol["universe"]["file"] != "cn1_holdout/universe.csv":
        raise ValueError("Changed frozen file list")
    changed = [name for name, expected in frozen.items() if digest(FROZEN_PATHS[name]) != expected]
    if digest(UNIVERSE) != protocol["universe"]["sha256"]:
        changed.append("universe.csv")
    # Only the package imports may differ from the hash-checked v1 sources.
    for name, original, replacement in (
        ("audit_filings.py", 'INDEX = Path(__file__).parent / "studies" / "filings.csv"',
         "from ...paths import DEVELOPMENT_INDEX as INDEX"),
        ("review_headers.py", "from audit_filings import INDEX, flags",
         "from .audit_filings import INDEX, flags"),
    ):
        source = FROZEN_PATHS[name].read_text(encoding="utf-8")
        if Path(__file__).with_name(name).read_text(encoding="utf-8") != source.replace(original, replacement, 1):
            changed.append(name)
    if changed:
        raise ValueError(f"Changed since the freeze: {changed}")
    issuers = protocol["development_issuers"]
    if len(issuers) != 20 or set(issuers) != {row["code"] for row in development_filings()}:
        raise ValueError("Expected the exact 20 development issuers")
    years = protocol["fiscal_years"]
    if len(years) != 3 or years != list(range(years[0], years[0] + 3)):
        raise ValueError("Expected three consecutive fiscal years")
    return protocol


def draw(protocol, universe):
    """Rank eligible issuers by a seeded hash. No replacement is allowed later."""
    codes = [row["code"] for row in universe]
    if len(set(codes)) != len(codes):
        raise ValueError("Duplicate issuer in the universe")
    excluded = set(protocol["development_issuers"]) | set(protocol["exposed_issuers"])
    eligible = [row["code"] for row in universe
                if row["industry_code"] == protocol["universe"]["industry_code"]
                and row["code"].startswith(tuple(protocol["code_prefixes"]))
                and row["code"] not in excluded]
    if len(eligible) < protocol["issuer_count"]:
        raise ValueError("Too few eligible issuers")
    ranked = sorted(eligible, key=lambda code: hashlib.sha256(
        f"{protocol['seed']}:{code}".encode()).hexdigest())
    return ranked[:protocol["issuer_count"]]


def frozen_sample(protocol):
    return draw(protocol, read_csv(UNIVERSE,
                                   ["code", "name", "industry_code"]))


def parse_time(value):
    """Return an aware time, or None when the value is invalid or lacks a zone."""
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.tzinfo and "T" in value else None


def parse_date(value):
    try:
        return date.fromisoformat(value) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) else None
    except ValueError:
        return None


def manifest_errors(rows, protocol, sample, protocol_sha256, now):
    """List every problem found. An empty list means the manifest is well formed."""
    errors = []
    excluded = set(protocol["development_issuers"]) | set(protocol["exposed_issuers"])
    years = {str(year) for year in protocol["fiscal_years"]}
    development = development_filings()
    known = {"url": {row["url"] for row in development},
             "sha256": {row["sha256"] for row in development}}
    slots = {}
    for number, row in enumerate(rows, 2):
        def fail(message):
            errors.append(f"line {number}: {message}")

        if any(value != value.strip() for value in row.values()):
            fail("surrounding whitespace")
        code, year = row["code"], row["year"]
        if code in excluded:
            fail(f"{code} is a development or exposed issuer")
        elif code not in sample:
            fail(f"{code} is not in the frozen draw")
        if year not in years:
            fail(f"{year} is outside the frozen fiscal years")
        slots.setdefault((code, year), []).append((number, row))
        if not row["provenance"]:
            fail("missing provenance")
        if row["protocol_sha256"] != protocol_sha256:
            fail("protocol_sha256 does not match")
        observed = parse_time(row["observed_at"])
        if observed is None:
            fail("observed_at needs an ISO time with a zone")
        elif observed > now:
            fail("observed_at is in the future")

        if row["status"] == "missing":
            if row["missing_reason"] not in MISSING_REASONS:
                fail("missing report needs a listed reason")
            if any(row[field] for field in FILE_FIELDS):
                fail("missing report must leave file fields blank")
            continue
        if row["status"] != "present":
            fail("status must be present or missing")
            continue
        if row["missing_reason"]:
            fail("present report cannot have a missing reason")
        if not re.fullmatch(r"[1-9][0-9]*", row["revision"]):
            fail("revision must be a positive integer")
        if not SHA256.fullmatch(row["sha256"]):
            fail("sha256 must be 64 lowercase hex digits")
        for field, values in known.items():
            if row[field] in values:
                fail(f"{field} belongs to a development filing")
        public = parse_date(row["public_date"])
        link = FILING_URL.fullmatch(row["url"])
        if public is None:
            fail("public_date must be YYYY-MM-DD")
        else:
            if year.isascii() and year.isdigit() and public.year <= int(year):
                fail("public_date precedes the end of the fiscal year")
            if observed is not None and observed.astimezone(CHINA).date() < public:
                fail("observed_at precedes public_date")
        if link is None:
            fail("url must be a CNINFO filing link")
        elif link[1] != row["public_date"]:
            fail("public_date differs from the date in the url")

    for field in ("url", "sha256"):
        counts = Counter(row[field] for row in rows if row[field])
        errors += [f"duplicate {field}: {value}" for value, count in counts.items() if count > 1]
    for code in sample:
        for year in sorted(years):
            if (code, year) not in slots:
                errors.append(f"{code} {year}: no row, record a missing report explicitly")
    for (code, year), entries in slots.items():
        states = {row["status"] for _, row in entries}
        if "missing" in states:
            if len(entries) > 1:
                errors.append(f"{code} {year}: missing slot has more than one row")
            continue
        if any(not re.fullmatch(r"[1-9][0-9]*", row["revision"]) for _, row in entries):
            continue
        ordered = sorted((int(row["revision"]), row["public_date"]) for _, row in entries)
        if [revision for revision, _ in ordered] != list(range(1, len(ordered) + 1)):
            errors.append(f"{code} {year}: revisions must run from 1 without gaps or duplicates")
        if [day for _, day in ordered] != sorted(day for _, day in ordered):
            errors.append(f"{code} {year}: a later revision has an earlier public_date")
    return errors


def sample_id(protocol, row):
    return hashlib.sha256(f"{protocol['seed']}:{row['sha256']}".encode()).hexdigest()[:12]


def review_targets(manifest, protocol):
    """Map opaque IDs to the original version of each report that is present."""
    return {sample_id(protocol, row): row for row in manifest
            if row["status"] == "present" and row["revision"] == "1"}


def blank_form(targets, slot):
    """One starter row per report. Order differs by slot and no issuer is shown."""
    order = sorted(targets, key=lambda key: hashlib.sha256(f"{slot}:{key}".encode()).hexdigest())
    return [dict.fromkeys(REVIEW_FIELDS, "") | {"sample_id": key,
                                               "sha256": targets[key]["sha256"]}
            for key in order]


def form_errors(rows, targets, now):
    """Check completed rows. Rows without a reviewer count as pending, not as errors."""
    errors = []
    reports = {}
    for number, row in enumerate(rows, 2):
        def fail(message):
            errors.append(f"line {number}: {message}")

        target = targets.get(row["sample_id"])
        if target is None or row["sha256"] != target["sha256"]:
            fail("sample_id and sha256 do not match the manifest")
            continue
        reports.setdefault(row["sample_id"], []).append(row)
        if not row["reviewer"].strip():
            if any(row[field] for field in REVIEW_FIELDS[3:]):
                fail("labels need a reviewer")
            continue
        reviewed = parse_time(row["reviewed_at"])
        observed = parse_time(target["observed_at"])
        if reviewed is None or reviewed > now or (observed and reviewed < observed):
            fail("reviewed_at needs a zoned time between observation and now")
        if row["table_found"] not in ANSWERS:
            fail("table_found must be yes, no or unknown")
        if row["table_found"] != "yes":
            if any(row[field] for field in PROJECT_FIELDS):
                fail("project labels need a located table")
            if not row["note"].strip():
                fail("explain why no table was located")
            continue
        if target["year"] == str(min(t["year"] for t in targets.values()
                                     if t["code"] == target["code"])) and row["continuity"] in {"same", "renamed"}:
            fail("first available report has no previous project to match")
        for field, allowed in (("stage", STAGES), ("delivery_evidence", ANSWERS),
                               ("continuity", CONTINUITY)):
            if row[field] not in allowed:
                fail(f"invalid {field}")
        if row["item"] and not re.fullmatch(r"[1-9][0-9]*", row["item"]):
            fail("item must be blank or a positive integer")
        if not row["project_name"].strip():
            fail("missing project_name")
        if not re.fullmatch(r"[1-9][0-9]*", row["page"]):
            fail("page must be a positive integer")
        cited = bool(re.fullmatch(r"[1-9][0-9]*", row["delivery_page"]))
        if row["delivery_evidence"] == "yes" and not cited:
            fail("delivery evidence needs a page")
        if row["delivery_evidence"] != "yes" and row["delivery_page"]:
            fail("delivery_page needs delivery evidence")
        if "unknown" in (row["stage"], row["delivery_evidence"], row["continuity"]) \
                and not row["note"].strip():
            fail("explain unknown labels in note")

    for key in targets:
        entries = reports.get(key, [])
        if not entries:
            errors.append(f"{key}: report is absent from the form")
        if len({row["table_found"] for row in entries}) > 1:
            errors.append(f"{key}: table_found differs between rows")
        projects = [(row["project_name"].strip(), row["item"].strip(), row["page"]) for row in entries]
        if len(set(projects)) < len(projects):
            errors.append(f"{key}: duplicate project row")
    if len({row["reviewer"].strip() for row in rows} - {""}) > 1:
        errors.append("a form must have one reviewer")
    return errors


def review_status(first, second, targets, now):
    """Report completeness. Different names alone cannot show that reviews were independent."""
    errors = [f"{slot}: {error}" for slot, rows in (("A", first), ("B", second))
              for error in form_errors(rows, targets, now)]
    names = [{row["reviewer"].strip().casefold() for row in rows} - {""}
             for rows in (first, second)]
    if names[0] & names[1]:
        errors.append("both forms name the same reviewer")
    pending = sum(not row["reviewer"].strip() for row in first + second)
    if errors:
        state = "invalid"
    elif pending or not targets:
        state = "pending_review"
    else:
        state = "complete_not_adjudicated"
    return {"state": state, "pending_rows": pending,
            "independence": "not_verified", "errors": errors}


def review_differences(first, second, targets, now):
    """Coordinator-only queue. Never infer consensus from incomplete forms."""
    status = review_status(first, second, targets, now)
    if status["state"] != "complete_not_adjudicated":
        return status | {"comparison": None}

    def index(rows):
        grouped = {key: {} for key in targets}
        for number, row in enumerate(rows, 2):
            key = (row["project_name"].strip(), row["item"], row["page"])
            grouped[row["sample_id"]][key] = (number, row)
        return grouped

    a, b = index(first), index(second)
    queue = []
    matched = 0
    both_absent = 0
    fields = ("stage", "delivery_evidence", "delivery_page", "continuity", "note")
    for sample in sorted(targets):
        left, right = a[sample], b[sample]
        table_a = next(iter(left.values()))[1]["table_found"]
        table_b = next(iter(right.values()))[1]["table_found"]
        if table_a != table_b or table_a == "unknown":
            queue.append({"sample_id": sample, "reason": "table_found" if table_a != table_b
                          else "table_unknown"})
            continue
        if table_a == "no":
            both_absent += 1
            if next(iter(left.values()))[1]["note"] != next(iter(right.values()))[1]["note"]:
                queue.append({"sample_id": sample, "reason": "absence_notes"})
            continue
        for key in sorted(left.keys() | right.keys()):
            line_a, row_a = left.get(key, (None, None))
            line_b, row_b = right.get(key, (None, None))
            reference = {"sample_id": sample, "row_a": line_a, "row_b": line_b}
            if row_a is None or row_b is None:
                queue.append(reference | {"reason": "unmatched_project"})
                continue
            matched += 1
            differences = [field for field in fields if row_a[field] != row_b[field]]
            if differences:
                queue.append(reference | {"reason": "labels", "fields": differences})
    return status | {"comparison": {"matched_projects": matched,
                                    "both_report_no_table": both_absent, "queue": queue}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("draw", help="print the frozen issuer list")
    for name in ("manifest", "forms", "reviews", "differences"):
        command = commands.add_parser(name)
        command.add_argument("manifest", type=Path)
        if name == "forms":
            command.add_argument("directory", type=Path)
        if name in {"reviews", "differences"}:
            command.add_argument("form_a", type=Path)
            command.add_argument("form_b", type=Path)
    args = parser.parse_args()

    protocol = load_protocol()
    sample = frozen_sample(protocol)
    if args.command == "draw":
        print(json.dumps({"protocol_sha256": digest(PROTOCOL), "issuers": sample,
                          "fiscal_years": protocol["fiscal_years"]}, indent=2))
        return
    now = datetime.now(timezone.utc)
    manifest = read_csv(args.manifest, MANIFEST_FIELDS)
    errors = manifest_errors(manifest, protocol, sample, digest(PROTOCOL), now)
    if errors:
        raise SystemExit("\n".join(errors))
    targets = review_targets(manifest, protocol)
    if args.command == "manifest":
        missing = sum(row["status"] == "missing" for row in manifest)
        print(f"Valid manifest: {len(targets)} reports, {missing} missing")
    elif args.command == "forms":
        for slot in "AB":
            write_csv(args.directory / f"review_{slot}.csv", REVIEW_FIELDS,
                      blank_form(targets, slot))
    else:
        check = review_differences if args.command == "differences" else review_status
        result = check(read_csv(args.form_a, REVIEW_FIELDS),
                       read_csv(args.form_b, REVIEW_FIELDS), targets, now)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if result["errors"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
