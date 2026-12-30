"""Cross-check an offline SEC panel against EdgarTools without fetching data."""
from collections import defaultdict
import csv
from datetime import date, datetime
from decimal import Decimal
import hashlib
import json
from zoneinfo import ZoneInfo

from src.quant_alternative_data.processing.sec_index import normalize_cik

WINDOW = range(2015, 2026)
CONCEPTS = {
    "revenue": {"Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"},
    "assets": {"Assets"},
    "profit": {"NetIncomeLoss"},
    "ocf": {"NetCashProvidedByUsedInOperatingActivities"},
    "rd": {"ResearchAndDevelopmentExpense"},
}
BY_TAG = {"us-gaap:"+name: k for k, tags in CONCEPTS.items() for name in tags}

# Unmodified XBRL signs. The operating cash study reverses the two asset increases later.
CASH_TAGS = {
    "us-gaap:IncreaseDecreaseInInventories": "inventory",
    "us-gaap:IncreaseDecreaseInAccountsReceivable": "receivables",
    "us-gaap:IncreaseDecreaseInAccountsPayable": "payables",
}


def facts_for_year(facts, year, filing, by_tag=BY_TAG):
    """Select the amount at the original accession, never a later comparative."""
    found = defaultdict(set)
    for f in facts:
        key = by_tag.get(f.concept)
        if not key or f.unit != "USD" or f.form_type != "10-K" or f.accession != filing["accession"]:
            continue
        if f.fiscal_year != year or f.fiscal_period != "FY" or f.period_end != date(year, 12, 31):
            continue
        if f.filing_date != date.fromisoformat(filing["filed"]):
            continue
        expected = None if key == "assets" else date(year, 1, 1)
        if f.period_start != expected or f.numeric_value is None:
            continue
        value = Decimal(str(f.numeric_value))
        if not value.is_finite():
            raise ValueError("Non-finite fact")
        found[key].add(value)
    return {key: next(iter(v)) if len(v) == 1 else None for key, v in found.items()}, {
        key.upper() for key, v in found.items() if len(v) > 1}


def original(rows, year, *, through_august=False):
    cutoff = date(year+1, 8 if through_august else 5, 31)

    def available(row):
        accepted = datetime.fromisoformat(row["accepted"])
        if not accepted.tzinfo:
            raise ValueError("Missing acceptance time zone")
        local = accepted.astimezone(ZoneInfo("America/New_York")).date()
        return (date(year, 12, 31) < date.fromisoformat(row["filed"]) <= cutoff
                and date(year, 12, 31) < local <= cutoff)

    reports = [r for r in rows if r["form"] == "10-K"]
    amendments = sum(r["form"] == "10-K/A" and available(r) for r in rows)
    valid = [r for r in reports if available(r)]
    if len(valid) != 1:
        status = "ambiguous" if valid else "outside_window" if reports else "missing"
        return status, None, amendments
    return "original" if valid[0]["xbrl"] == "1" else "non_xbrl", valid[0], amendments


def read_company(folder, cik, by_tag=BY_TAG):
    name = f"CIK{cik}.json"
    meta = json.loads((folder/(name+".meta")).read_bytes())
    raw = (folder/name).read_bytes()
    if (meta["url"] != "https://data.sec.gov/api/xbrl/companyfacts/"+name
            or len(raw) != meta["bytes"] or hashlib.sha256(raw).hexdigest() != meta["sha256"]):
        raise ValueError(f"Invalid receipt for {cik}")
    return parse_facts(raw, cik, by_tag), meta["received_at"]


def parse_facts(raw, cik, by_tag, *, allow_no_gaap=False, through_august=False):
    data = json.loads(raw)
    if normalize_cik(data["cik"]) != cik:
        raise ValueError("Wrong Companyfacts CIK")
    # The bulk ZIP also contains empty and metadata-only filings. A missing
    # taxonomy is not a set of zero-valued cash adjustments.
    if allow_no_gaap and isinstance(data.get("facts"), dict) and "us-gaap" not in data["facts"]:
        return defaultdict(list)
    from edgar.entity.parser import EntityFactsParser
    facts = EntityFactsParser.parse_company_facts(data)
    if facts is None:
        raise ValueError("Could not parse Companyfacts")
    # Group once per company. The per-year filing window is enforced separately.
    by_accession = defaultdict(list)
    cutoff = date(2026, 8 if through_august else 5, 31)
    for f in facts.query().by_form_type("10-K").as_of(cutoff).execute():
        if f.concept in by_tag:
            by_accession[f.accession].append(f)
    return by_accession


def match_year(r, filings, year, sic, audit, received):
    status, document, amendments = original(filings, year)
    if (r["status"], r["amendments"], r["sic"], r["audit"], r["received"]) != (
            status, str(amendments), sic, audit, received):
        raise ValueError(f"Status or receipt mismatch for {r['cik']}/{year}")
    doc = document or {}
    if (any(r[k] != doc.get(k, "") for k in ("accession", "filed"))
            or (document and datetime.fromisoformat(r["accepted"]) != datetime.fromisoformat(doc["accepted"]))
            or (not document and r["accepted"])):
        raise ValueError("Accession mismatch")
    return document if status == "original" else None


def check(index, folder, panel, by_tag=BY_TAG, *, window=WINDOW, read=read_company):
    concepts = set(by_tag.values())
    from importlib.metadata import version
    inputs, enrolled, actual = defaultdict(list), {}, {}
    with index.open(encoding="utf-8", newline="") as source:
        for r in csv.DictReader(source):
            key = (r["cik"], int(r["report"][:4]))
            inputs[key].append(r)
            info = (r["sic"], r["audit"])
            if enrolled.setdefault(key[0], info) != info:
                raise ValueError("Inconsistent issuer")
    with panel.open(encoding="utf-8", newline="") as source:
        for r in csv.DictReader(source):
            key = (r["cik"], int(r["year"]))
            if key in actual:
                raise ValueError("Duplicate output")
            actual[key] = r
    if not enrolled or set(actual) != {(c, y) for c in enrolled for y in window}:
        raise ValueError("Changed cohort or missing observations")
    matched = 0
    for cik, (sic, audit) in enrolled.items():
        company, received = read(folder, cik, by_tag)
        for year in window:
            r = actual[cik, year]
            document = match_year(r, inputs[cik, year], year, sic, audit, received)
            values, conflicts = ({}, set())
            if document:
                values, conflicts = facts_for_year(company[r["accession"]], year, document, by_tag)
            if set(filter(None, r["conflicts"].split("|"))) != conflicts:
                raise ValueError(f"Unreconciled conflict for {cik}/{year}")
            for key in concepts:
                if values.get(key) != (Decimal(r[key]) if r[key] else None):
                    raise ValueError(f"Amount mismatch for {key} at {cik}/{year}")
                matched += int(bool(r[key]))
    return dict(edgartools=version("edgartools"), firms=len(enrolled), checks=len(actual)*len(concepts),
                populated=matched, observations=len(actual), panel_sha256=hashlib.sha256(panel.read_bytes()).hexdigest())
