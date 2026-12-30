"""Count original 10-K accessions across all retained submission files. No amounts or ownership inference."""
from collections import defaultdict
import csv
from datetime import date, datetime
from hashlib import file_digest, sha256
import re
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from ..collection import sec_bulk
from ..processing import sec_index
from .audit_values import signature

FILE = re.compile(r"CIK([0-9]{10})(-submissions-[0-9]+)?\.json")
FIELDS = ("form", "reportDate", "filingDate", "acceptanceDateTime")
EASTERN = ZoneInfo("America/New_York")
PLACEHOLDER = "34ce53d7a045adf69febfc1b1e864ca1fb0733b7230d35ef84c5f310f77d46fd"


def event(rows):
    """A second issuer must agree on the actual original, including both clocks."""
    if len({cik for cik, *_ in rows}) < 2:
        return None
    metadata = {tuple(r[1:]) for r in rows}
    if len(metadata) != 1:
        return None
    form, report, filed, accepted = metadata.pop()
    if (form != "10-K" or not sec_index.DAY.fullmatch(report)
            or not sec_index.DAY.fullmatch(filed) or not sec_index.ACCEPTED.fullmatch(accepted)):
        return None
    try:
        close = date.fromisoformat(report)
        filing = date.fromisoformat(filed)
        acceptance = datetime.fromisoformat(accepted).astimezone(EASTERN).date()
    except (ValueError, OverflowError):
        return None
    return max(filing, acceptance) if min(filing, acceptance) > close else None


def scan(archive, targets, *, stop=None, progress=None):
    """Include old pages even when a submission directory misstates its date range."""
    if not targets or len(archive.NameToInfo) != len(archive.infolist()):
        raise ValueError("No targets or duplicate archive member")
    pages, expected = set(), set()
    hits = []
    other = 0
    for i, info in enumerate(archive.infolist()):
        if i % 1000 == 0 and stop is not None and stop.exists():
            raise InterruptedError("Stopped by operator")
        if progress and i and i % 100_000 == 0:
            progress(i)
        name = info.filename
        if name == "placeholder.txt" and info.file_size == 16 and sha256(archive.read(info)).hexdigest() == PLACEHOLDER:
            other += 1
            continue
        found = FILE.fullmatch(name)
        if not found:
            raise ValueError("Unexpected submission filename")
        cik, history = found.groups()
        payload = sec_bulk.load(archive, name)
        if bool(history) == ("filings" in payload):
            raise ValueError("Wrong SEC file type")
        block = sec_index.columns(payload, cik)
        if history:
            pages.add(name)
        else:
            for reference in payload["filings"]["files"]:
                page = reference["name"]
                if not FILE.fullmatch(page) or not page.startswith("CIK"+cik+"-") or page in expected:
                    raise ValueError("Invalid history reference")
                expected.add(page)
        for j, accession in enumerate(block["accessionNumber"]):
            if accession not in targets:
                continue
            data = (cik, *(block[key][j] for key in FIELDS))
            if any(type(x) is not str or "\n" in x or "|" in x for x in data):
                raise ValueError("Invalid submission metadata")
            hits.append((name if history else None, accession, data))
    if expected - pages:
        raise ValueError(f"Missing referenced pages: {len(expected-pages)}")
    # A historical file can precede its directory in the ZIP. Wait for all references.
    matches = defaultdict(set)
    duplicates = 0
    for page, acc, data in hits:
        if page is None or page in expected:
            duplicates += data in matches[acc]
            matches[acc].add(data)
    orphans = [(a,r) for p,a,r in hits if p and p not in expected]
    if any(a not in matches for a,r in orphans):
        raise ValueError("Unlisted page is the only copy of a study filing")
    if matches.keys() != targets:
        raise ValueError("Missing study filing")
    unique = [a for a,r in orphans if r not in matches[a]]
    counts = dict(files=len(archive.infolist()), companies=len(archive.infolist())-len(pages)-other, other=other,
                  pages=len(pages), orphan=len(pages-expected), missing=0, duplicates=duplicates,
                  orphan_repeats=len(orphans)-len(unique), orphan_unique=len(unique))
    return counts, {a:sorted(m) for a,m in matches.items()}, set(unique)


def checked(path, digest):
    if path.resolve() != path or not path.is_file():
        raise ValueError("Expected a canonical local file")
    with path.open("rb") as source:
        if file_digest(source, "sha256").hexdigest() != digest:
            raise ValueError("Unexpected study snapshot")
    return path


def anchor_sets(index, coverage):
    """Keep the matched asset records and candidate 10-K indices as two separate scopes."""
    candidates, assets = defaultdict(set), defaultdict(set)
    for path, field, value, result in ((index,"form","10-K",candidates), (coverage,"state","matched",assets)):
        with path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f, strict=True):
                if r[field] == value:
                    result[r["accession"]].add(r["cik"])
    return candidates, assets


def replay(folder, index, coverage, pins, *, stop=None, progress=None):
    candidates, assets = anchor_sets(checked(index, pins["index.csv"]), checked(coverage, pins["coverage.csv"]))
    path = sec_bulk.checked(folder, "bulkdata", "submissions", expected_digest=pins["submissions.zip"])
    with ZipFile(path) as archive:
        counts, evidence, unresolved = scan(archive, candidates.keys() | assets.keys(), stop=stop, progress=progress)
    for scope in (candidates, assets):
        if any(owners - {r[0] for r in evidence[a]} for a, owners in scope.items()):
            raise ValueError("Missing candidate or matched issuer")
    counts["digest"] = signature("|".join([a,*r]) for a, rows in evidence.items() for r in rows)
    counts["unlisted"] = signature(unresolved)
    return counts, evidence, unresolved
