"""Trace the original issuer and filing dates behind fixed US pair outcomes."""
from collections import defaultdict
import csv
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from io import StringIO
import json
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from ..collection import sec_bulk
from ..processing.sec_index import columns
from . import edgar_check, profit_inputs, profit_pairs, sec_links

CLOCK = ZoneInfo("America/New_York")
FORMS = {"10-K", "10-K/A", "10-KT", "20-F", "40-F", "NT 10-K", "15-12B", "15-12G", "15-15D", "25", "25-NSE"}
TAGS = {t:v for t,v in edgar_check.BY_TAG.items() if v in ("profit","assets")}
REASONS = ("known", "missing", "outside_window", "ambiguous", "non_xbrl", "conflict", "neither", "profit", "assets", "nonpositive")


@dataclass(frozen=True)
class Result:
    reason: str
    ratio: int | None = None


@dataclass(frozen=True)
class Member:
    may: Result
    august: Result
    flags: int
    accession: str

    def line(self, cik):
        def encode(r):
            return r.reason+"|"+("null" if r.ratio is None else str(r.ratio))
        return "|".join((cik, encode(self.may), encode(self.august), str(self.flags), self.accession))


def histories(archive, issuers, stop):
    """Use even unlinked pages under a matched issuer. No successor assumption."""
    rows = defaultdict(dict)
    owners, expected, seen = set(), set(), set()
    for info in archive.infolist():
        m = sec_links.FILE.fullmatch(info.filename)
        if not m or m[1] not in issuers:
            continue
        if stop.exists():
            raise InterruptedError("Stop requested")
        cik = m[1]
        if info.filename in seen:
            raise ValueError("Repeated archive entry")
        seen.add(info.filename)
        company = sec_bulk.load(archive, info.filename)
        block = columns(company, cik)
        if ("filings" in company) != (not m[2]):
            raise ValueError("Invalid archive member")
        if "filings" in company:
            owners.add(cik)
            for extra in company["filings"]["files"]:
                name = extra["name"]
                if name in expected or not name.startswith(f"CIK{cik}-") or not sec_links.FILE.fullmatch(name):
                    raise ValueError("Invalid history link")
                expected.add(name)
        ledger = rows[cik]
        for i, form in enumerate(block["form"]):
            if form not in FORMS:
                continue
            accession = block["accessionNumber"][i]
            release = tuple(block[k][i] for k in sec_links.FIELDS)
            if ledger.setdefault(accession, release) != release:
                raise ValueError("Conflicting filing history")
    if owners != issuers or not expected <= seen:
        raise ValueError("Incomplete issuer history")
    return rows


def flags(history, year):
    start, end, limit = date(year,1,1), date(year,12,31), date(year+1,5,31)
    notes = set()
    for form,day,filed,accepted in history.values():
        arrival = datetime.fromisoformat(accepted)
        if arrival.tzinfo is None:
            raise ValueError("Undated acceptance")
        first = date.fromisoformat(filed)
        second = arrival.astimezone(CLOCK).date()
        if not start <= min(first,second) <= max(first,second) <= limit:
            continue
        if form in ("15-12B","15-12G","15-15D"):
            notes.add(1)
        elif form in ("25","25-NSE"):
            notes.add(2)
        elif form == "NT 10-K" and day == end.isoformat():
            notes.add(4)
        elif form in ("10-K","10-KT","20-F","40-F") and day:
            close = date.fromisoformat(day)
            if abs((close-end).days) <= 90 and close < min(first,second):
                if form in ("20-F","40-F"):
                    notes.add(16)
                elif form == "10-KT" or close != end:
                    notes.add(8)
    return sum(notes)


def check_calendar(filings, history, year):
    indexed = {r["accession"]:(r["form"], r["filed"], datetime.fromisoformat(r["accepted"])) for r in filings}
    retained = {a:(form, filed, datetime.fromisoformat(accepted))
                for a,(form,day,filed,accepted) in history.items()
                if form in ("10-K","10-K/A") and day == f"{year}-12-31"}
    if len(indexed) != len(filings) or indexed != retained:
        raise ValueError("Inconsistent original calendar filings")


def measure(amounts, conflicts):
    income, assets = amounts.get("profit"), amounts.get("assets")
    if {"PROFIT","ASSETS"}.intersection(conflicts):
        return Result("conflict")
    if income is None and assets is None:
        return Result("neither")
    if income is None:
        return Result("profit")
    if assets is None:
        return Result("assets")
    if assets <= 0:
        return Result("nonpositive")
    return Result("known",profit_pairs.units(float(income/assets)))


def resolve(status, filing, facts, year, panel):
    if status != "original":
        return Result(status)
    values, conflicts = edgar_check.facts_for_year(facts.get(filing["accession"], []),year,filing,TAGS)
    if panel is not None:
        for k in ("assets","profit"):
            original = Decimal(panel[k]) if panel[k] else None
            if (original != values.get(k)
                    or (k.upper() in conflicts) != (k.upper() in panel["conflicts"].split("|"))):
                raise ValueError("Stored target changed")
    return measure(values, conflicts)


def filtered(path, digest, targets, key, industries=None):
    raw = profit_inputs.frozen(path, digest)
    stream = csv.DictReader(StringIO(raw, newline=""), strict=True)
    if not stream.fieldnames or len(set(stream.fieldnames)) != len(stream.fieldnames):
        raise ValueError("Missing or repeated columns")
    for row in stream:
        if None in row or None in row.values() or row["audit"] != "verified":
            raise ValueError("Invalid stored observation")
        slot = row["cik"], int(row[key][:4])
        if industries is not None and industries.setdefault(row["cik"],row["sic"]) != row["sic"]:
            raise ValueError("Inconsistent industry across the index")
        if slot in targets:
            yield slot,row


def observations(index, panel, folder, targets, pins, stop):
    """Compare retained amounts with EdgarTools. The later window never changes a May observation."""
    issuers = {c for c,_ in targets}
    annual, industries = defaultdict(list), {}
    for k,r in filtered(index, pins["index.csv"], targets, "report", industries):
        annual[k].append(r)
    grid = {}
    years = defaultdict(list)
    for k,r in filtered(panel, pins["panel.csv"], targets, "year"):
        if k in grid:
            raise ValueError("Repeated target")
        grid[k] = r
        years[k[0]].append(k[1])
    if grid.keys() != targets:
        raise ValueError("Missing stored observation")
    paths = {name:sec_bulk.checked(folder,prefix,name,expected_digest=pins[name+".zip"])
             for prefix,name in (("bulkdata","submissions"),("xbrl","companyfacts"))}
    received = json.loads((folder/"companyfacts.meta").read_bytes())["received_at"]
    with ZipFile(paths["submissions"]) as z:
        records = histories(z,issuers,stop)
    result = {}
    with ZipFile(paths["companyfacts"]) as z:
        if len(z.infolist()) != len(z.NameToInfo):
            raise ValueError("Duplicate Companyfacts entry")
        for cik in sorted(issuers):
            if stop.exists():
                raise InterruptedError("Stop requested")
            facts = None
            for year in sorted(years[cik]):
                slot = cik,year
                rows, stored, history = annual[slot],grid[slot],records[cik]
                check_calendar(rows,history,year)
                edgar_check.match_year(stored,rows,year,industries[cik],"verified",received)
                status = stored["status"]
                late = status == "outside_window"
                after, filing, _ = edgar_check.original(rows, year, through_august=late)
                if after == "original" and facts is None:
                    name = f"CIK{cik}.json"
                    if not 0 < z.getinfo(name).file_size <= 64*1024**2:
                        raise ValueError("Invalid facts member")
                    facts = edgar_check.parse_facts(z.read(name),cik,TAGS,allow_no_gaap=True,through_august=True)
                final = resolve(after,filing,facts,year,None if late else stored)
                may = Result(status) if late else final
                result[slot] = Member(may,final,flags(history,year),filing["accession"] if filing else "")
    return result
