"""Flatten one SEC submissions JSON file into 10-K, 10-Q and 8-K filing records, offline.

`parse` accepts the main file (`filings.recent`) or a historical page (columns at the top
level). It reads one file: older filings listed in `filings.files` are not included, and
conflicts between files are not checked. Historical pages carry no CIK, so the caller's CIK
cannot be confirmed there.

Values are kept exactly as given, with only `cik` padded to 10 digits. An empty report date
or primary document stays "". `acceptance_datetime` is the SEC's own text: it is not converted
and does not say when a filing became available to trade on.
"""
from datetime import date, datetime
import json
import re

FORMS = frozenset(("10-K", "10-K/A", "10-Q", "10-Q/A", "8-K", "8-K/A"))
FIELDS = {"accession_number": "accessionNumber", "form": "form", "filing_date": "filingDate",
          "report_date": "reportDate", "acceptance_datetime": "acceptanceDateTime",
          "primary_document": "primaryDocument"}
ACCESSION = re.compile(r"[0-9]{10}-[0-9]{2}-[0-9]{6}")
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
ACCEPTED = re.compile(DAY.pattern + r"T[0-9]{2}:[0-9]{2}:[0-9]{2}(\.[0-9]{1,6})?Z")
# Relative path; every part starts with a letter, digit or underscore, so "..", "" and "/x" fail.
PATH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*(/[A-Za-z0-9_][A-Za-z0-9._-]*)*")


def normalize_cik(value):
    text = str(value) if type(value) is int else value
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]{1,10}", text) or not int(text):
        raise ValueError(f"invalid CIK {value!r}")
    return text.zfill(10)


def _columns(payload, cik):
    """Return the columnar block after checking its owner and that all lengths agree."""
    if not isinstance(payload, dict):
        raise ValueError("payload must be a JSON object")
    if ("filings" in payload) == ("accessionNumber" in payload):
        raise ValueError("expected either a main submissions file or a historical page")
    if "filings" in payload and "cik" not in payload:
        raise ValueError("main submissions file has no cik")
    if "cik" in payload and normalize_cik(payload["cik"]) != cik:
        raise ValueError(f"payload belongs to CIK {payload['cik']!r}, not {cik}")
    block = payload
    if "filings" in payload:
        filings = payload["filings"]
        block = filings.get("recent") if isinstance(filings, dict) else None
        if not isinstance(block, dict):
            raise ValueError("filings.recent must be an object")
    block = {name: column for name, column in block.items() if name != "cik"}
    if missing := set(FIELDS.values()) - set(block):
        raise ValueError(f"missing columns: {', '.join(sorted(missing))}")
    if not all(isinstance(column, list) for column in block.values()):
        raise ValueError("every column must be a list")
    if len({len(column) for column in block.values()}) != 1:
        raise ValueError("columns differ in length")
    return block


def _check(row):
    """Validate one row of a wanted form."""
    dates = [row["filingDate"]] + ([row["reportDate"]] if row["reportDate"] else [])
    if not all(DAY.fullmatch(d) for d in dates):
        raise ValueError("dates must be YYYY-MM-DD")
    for value in dates:
        date.fromisoformat(value)
    if not ACCEPTED.fullmatch(row["acceptanceDateTime"]):
        raise ValueError("invalid acceptanceDateTime")
    datetime.fromisoformat(row["acceptanceDateTime"])
    if row["primaryDocument"] and not PATH.fullmatch(row["primaryDocument"]):
        raise ValueError("invalid primaryDocument path")


def parse(payload, cik):
    """Return flat records sorted by acceptance time, then accession number.

    `payload` is JSON text, bytes or the decoded object. Amendments are separate records.
    Rows identical in every column are merged; one accession number with differing rows, or
    any malformed data, raises ValueError. Other forms, including 10-KT and 10-K405, are
    skipped after their accession number and text fields are checked.
    """
    cik = normalize_cik(cik)
    if isinstance(payload, (str, bytes)):
        payload = json.loads(payload)
    block, rows = _columns(payload, cik), {}
    for number, values in enumerate(zip(*block.values()), 1):
        row = dict(zip(block, values))
        try:
            if not all(isinstance(row[name], str) for name in FIELDS.values()):
                raise ValueError("required values must be text")
            accession, form = row["accessionNumber"], row["form"]
            if not ACCESSION.fullmatch(accession):
                raise ValueError(f"invalid accession number {accession!r}")
            if not form or (form not in FORMS and form.strip().upper() in FORMS):
                raise ValueError(f"invalid form {form!r}")
            if rows.setdefault(accession, row) != row:
                raise ValueError(f"conflicting rows for {accession}")
            if form in FORMS:
                _check(row)
        except ValueError as error:
            raise ValueError(f"row {number}: {error}") from None
    records = [{"cik": cik} | {name: row[source] for name, source in FIELDS.items()}
               for row in rows.values() if row["form"] in FORMS]
    return sorted(records, key=lambda r: (datetime.fromisoformat(r["acceptance_datetime"]),
                                          r["accession_number"]))
