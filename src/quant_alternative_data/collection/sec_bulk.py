"""Match annual USD assets to original 10-K accessions inside two retained SEC bulk ZIPs."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

from ..storage import git_marker

try:
    import orjson
except ImportError:
    orjson = None

BASE = "https://www.sec.gov/Archives/edgar/daily-index/"
WINDOW = range(2016, 2026)


def checked(folder, prefix, name, *, expected_digest=None):
    path = folder / (name + ".zip")
    info = json.loads((folder / (name + ".meta")).read_text())
    if path.is_symlink() or not path.is_file() or path.stat().st_size != info["bytes"]:
        raise ValueError("Invalid bulk archive")
    with path.open("rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    if (digest != info["sha256"] or (expected_digest is not None and digest != expected_digest)
            or info["url"] != BASE + prefix + "/" + path.name
            or datetime.fromisoformat(info["received_at"]).tzinfo is None):
        raise ValueError("Invalid bulk receipt")
    return path


def load(archive, name):
    if archive.getinfo(name).file_size > 64 * 1024**2:
        raise ValueError("Oversized JSON entry")
    return (orjson or json).loads(archive.read(name))


def filings(block):
    fields = ("accessionNumber", "reportDate", "filingDate", "form")
    for acc, end, filed, form in zip(*(block[k] for k in fields), strict=True):
        if form == "10-K" and end and end[:4].isdigit() and int(end[:4]) in WINDOW:
            if not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", acc):
                raise ValueError("Unexpected accession")
            if date.fromisoformat(end) < date.fromisoformat(filed):
                yield acc, end, filed


def join(originals, facts):
    # Never use a later comparative or a restatement to fill a missing original.
    by_year = defaultdict(set)
    for key in originals:
        by_year[key[1][:4]].add(key)
    amounts = defaultdict(set)
    for x in facts:
        if x.get("form") == "10-K" and not x.get("start") and type(x.get("val")) in (int, float):
            amounts[x["accn"], x["end"], x["filed"]].add(x["val"])
    for year, choices in sorted(by_year.items()):
        for key in sorted(choices):
            values = amounts[key]
            state = ("multiple" if len(choices) != 1 else "missing" if not values else
                     "conflict" if len(values) != 1 else "nonpositive" if min(values) <= 0 else "matched")
            yield (*key, state)


def scan(sub, facts, writer, out):
    counts = Counter()
    years = Counter()
    used = set()
    names = [i.filename for i in facts.infolist() if re.fullmatch(r"CIK[0-9]{10}\.json", i.filename)]
    if len(set(names)) != len(names) or not names:
        raise ValueError("Duplicate or empty facts directory")
    for i, name in enumerate(names):
        if (out / "STOP").exists():
            raise InterruptedError("Stopped by operator")
        cik = name[3:13]
        if name not in sub.NameToInfo:
            counts["missing_index"] += 1
            continue
        index = load(sub, name)
        if str(index.get("cik", "")).zfill(10) != cik:
            counts["index_review"] += 1
            continue
        records = index["filings"]
        originals = set(filings(records["recent"]))
        for page in records["files"]:
            if page["filingTo"] < "2016-01-01":
                continue
            if not re.fullmatch("CIK" + cik + r"-submissions-[0-9]+\.json", page["name"]):
                raise ValueError("Unexpected history file")
            originals.update(filings(load(sub, page["name"])))
        if not originals:
            counts["no_annual"] += 1
            continue
        payload = load(facts, name)
        if str(payload.get("cik", "")).zfill(10) != cik:
            counts["identity_review"] += 1
            for acc, end, filed in sorted(originals):
                writer.writerow((cik, acc, end, filed, "identity_review"))
            continue
        assets = payload["facts"].get("us-gaap", {}).get("Assets", {}).get("units", {}).get("USD", [])
        for acc, end, filed, state in join(originals, assets):
            counts[state] += 1
            if state == "matched":
                years[cik] += 1
                used.add(acc)
            writer.writerow((cik, acc, end, filed, state))
        if i % 500 == 0:
            print(i, len(names), len(years), flush=True)
    return dict(entries=len(names), counts=dict(counts), issuers=len(years), accessions=len(used),
                years=dict(sorted(Counter(years.values()).items())))


def run(folder, out):
    if not out.is_absolute() or out.resolve() != out or any(git_marker(p) for p in (out, *out.parents)):
        raise ValueError("Use a new absolute output outside Git")
    subs = checked(folder, "bulkdata", "submissions")
    facts = checked(folder, "xbrl", "companyfacts")
    out.mkdir(mode=0o700)
    with ZipFile(subs) as s, ZipFile(facts) as f, (out / "coverage.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["cik", "accession", "end", "filed", "state"])
        result = scan(s, f, writer, out)
    with (out / "summary.json").open("x") as stream:
        json.dump(result, stream, indent=2)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.folder, args.output)))


if __name__ == "__main__":
    main()
