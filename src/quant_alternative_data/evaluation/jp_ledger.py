"""Reconcile a fixed offline EDINET list window with its receipts and 99-file pilot."""

import argparse
import csv
import json
import os
import re
from calendar import monthrange
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
from io import StringIO
from pathlib import Path

from ..paths import JAPAN_LEDGER
from ..storage import git_marker

START = date(2016, 12, 29)
END = date(2026, 12, 28)
YEARS = range(2016, 2026)
JST = timezone(timedelta(hours=9))
DOC = re.compile("[A-Z0-9]{8}")
COMPANY = re.compile("E[0-9]{5}")
SEC = re.compile("[A-Z0-9]{4}0")
PILOT = ("doc", "issuer", "start", "end", "filed", "size", "sha256")
COUNTS = ("days", "records", "originals", "amendments", "eligible", "edited", "withdrawn", "restricted")
LINKS = ("unresolved", "issuer", "earlier", "matched", "code_change", "ambiguous", "repeats", "affected")


def three_months(day):
    year, index = divmod(day.year * 12 + day.month + 2, 12)
    return date(year, index + 1, min(day.day, monthrange(year, index + 1)[1]))


def exact_day(text):
    day = date.fromisoformat(text)
    if day.isoformat() != text:
        raise ValueError("Expected a calendar date")
    return day


def read(path, limit=16 * 1024 * 1024):
    if (
        path.is_symlink()
        or not path.is_file()
        or path.absolute() != path.resolve()
        or not 0 < path.stat().st_size <= limit
    ):
        raise ValueError("Missing, indirect or oversized input")
    return path.read_bytes()


class Inputs:
    """Bind raw bytes and sidecars in order, separately for daily and pilot files."""

    def __init__(self):
        self.seal = sha256()
        self.size = 0
        self.times = []

    def checked(self, blob, receipt, endpoint, day):
        raw = read(receipt, 4096)
        info = json.loads(raw)
        value = read(blob)
        digest = sha256(value).hexdigest()
        when = datetime.fromisoformat(info["received_at"])
        if (
            info["endpoint"] != endpoint
            or type(info["size"]) is not int
            or info["size"] != len(value)
            or info["sha256"] != digest
            or when.utcoffset() != timedelta()
            or when.astimezone(JST).date() < exact_day(day)
        ):
            raise ValueError("Invalid receipt, time or checksum")
        self.times.append(when)
        self.size += len(value)
        self.seal.update(f"{endpoint}\t{digest}\t{sha256(raw).hexdigest()}\n".encode())
        return value


def companies(path, digest):
    raw = read(path)
    if sha256(raw).hexdigest() != digest:
        raise ValueError("Different issuer directory")
    result = {}
    for row in csv.DictReader(StringIO(raw.decode("utf-8-sig"))):
        issuer, code = row["id"], row["code"]
        if issuer in result or not COMPANY.fullmatch(issuer) or not SEC.fullmatch(code):
            raise ValueError("Invalid directory entry")
        result[issuer] = code
    if len(result) != 3812 or len(set(result.values())) != len(result):
        raise ValueError("Inconsistent issuer directory")
    return result


@dataclass(frozen=True, slots=True)
class Event:
    doc: str
    issuer: str
    code: str | None
    filed: date
    start: date | None
    end: date | None
    parent: str | None
    minute: time


def event(row):
    stamp = row["submitDateTime"]
    submitted = datetime.strptime(stamp, "%Y-%m-%d %H:%M")
    if (
        submitted.strftime("%Y-%m-%d %H:%M") != stamp
        or not DOC.fullmatch(row["docID"])
        or not COMPANY.fullmatch(row["edinetCode"])
        or row["parentDocID"] is not None
        and not DOC.fullmatch(row["parentDocID"])
    ):
        raise ValueError("Invalid document key or submission clock")
    begin = exact_day(row["periodStart"]) if row["periodStart"] else None
    end = exact_day(row["periodEnd"]) if row["periodEnd"] else None
    if begin and end and begin > end:
        raise ValueError("Reversed period")
    return Event(
        row["docID"],
        row["edinetCode"],
        row["secCode"],
        submitted.date(),
        begin,
        end,
        row["parentDocID"],
        submitted.time(),
    )


def eligible(row, e, directory, day):
    return (
        row["ordinanceCode"] == "010"
        and row["formCode"] == "030000"
        and e.issuer in directory
        and directory[e.issuer] == e.code
        and e.end is not None
        and e.end.year in YEARS
        and e.filed.isoformat() == day
        and row["xbrlFlag"] == row["pdfFlag"] == "1"
        and row["withdrawalStatus"] == row["disclosureStatus"] == row["docInfoEditStatus"] == "0"
    )


def match(originals, amendments):
    """Use direct IDs. A null correction period cannot be joined on fiscal year."""
    links = Counter({key: 0 for key in LINKS})
    earliest = {}
    for versions in amendments.values():
        links["repeats"] += len(versions) - 1
        current = versions[0]
        parents = originals.get(current.parent)
        if len(set(versions)) != 1 or parents and len(set(parents)) != 1:
            links["ambiguous"] += 1
        elif not parents:
            links["unresolved"] += 1
        elif parents[0].issuer != current.issuer:
            links["issuer"] += 1
        elif (current.filed, current.minute) < (parents[0].filed, parents[0].minute):
            links["earlier"] += 1
        else:
            links["matched"] += 1
            links["code_change"] += current.code != parents[0].code
            earliest[current.parent] = min(earliest.get(current.parent, current.filed), current.filed)
    links["affected"] = len(earliest)
    return dict(links), earliest


def classify(e):
    """Only for June 30 submissions. The exchange schedule is a reference clock."""
    if e.filed.weekday() >= 5:
        return "weekend"
    close = time(15, 30) if e.filed >= date(2024, 11, 5) else time(15)
    if e.minute < time(9):
        return "pre_open"
    return "pre_close" if e.minute < close else "after"


def decisions(events, originals, changes, cutoff):
    by_issuer = Counter((e.issuer, e.end.year) for e in events)
    for e in events:
        unique = len(originals[e.doc]) == 1 and by_issuer[e.issuer, e.end.year] == 1
        standard = (
            unique and e.start is not None and 350 <= (e.end - e.start).days + 1 <= 380 and e.filed >= e.end
        )
        observed = standard and (cutoff - e.filed).days >= 365
        changed = changes.get(e.doc)
        june = standard and (e.end.month, e.end.day) == (3, 31) and e.filed == date(e.end.year, 6, 30)
        yield {
            "doc": e.doc,
            "issuer": e.issuer,
            "start": e.start,
            "end": e.end,
            "filed": e.filed,
            "minute": e.minute.strftime("%H:%M"),
            "clock": classify(e) if june else "",
            "changed": changed,
            "unique": unique,
            "standard": standard,
            "day90": standard and (e.filed - e.end).days <= 90,
            "month3": standard and e.filed <= three_months(e.end),
            "followed": observed,
            "changed365": observed and changed is not None and (changed - e.filed).days <= 365,
        }


def fiscal(year, events, originals, changes, cutoff):
    by_issuer = Counter(e.issuer for e in events)
    rows = list(decisions(events, originals, changes, cutoff))
    standard = [r for r in rows if r["standard"]]
    march = [r for r in standard if (r["end"].month, r["end"].day) == (3, 31)]
    return dict(
        year=year,
        eligible=len(events),
        periods=len({(e.issuer, e.end) for e in events}),
        issuers=len(by_issuer),
        multiple=sum(n > 1 for n in by_issuer.values()),
        repeated=sum(len(originals[e.doc]) > 1 for e in events),
        unique=sum(r["unique"] for r in rows),
        standard=len(standard),
        day90=sum(r["day90"] for r in standard),
        month3=sum(r["month3"] for r in standard),
        day_only=sum(r["day90"] and not r["month3"] for r in standard),
        month_only=sum(r["month3"] and not r["day90"] for r in standard),
        march=len(march),
        march90=sum(r["day90"] for r in march),
        march3=sum(r["month3"] for r in march),
        march_only=sum(r["month3"] and not r["day90"] for r in march),
        **{
            key: sum(r["clock"] == key for r in march)
            for key in ("pre_open", "pre_close", "after", "weekend")
        },
        affected=sum(r["changed"] is not None for r in standard),
        followed=sum(r["followed"] for r in standard),
        changed365=sum(r["changed365"] for r in standard),
    )


def check_timing(book, audit):
    links, earliest = match(book.originals, book.amendments)
    totals = csv.reader(audit)
    for year, stats in sorted(book.calendar.items()):
        if stats["days"] and next(totals, None) != [str(year), *(str(stats[k]) for k in COUNTS)]:
            raise ValueError("Inconsistent daily counts")
    if next(totals, None) != ["links", *(str(links[k]) for k in LINKS)]:
        raise ValueError("Inconsistent correction counts")
    events = sorted(book.selected.values(), key=lambda e: e.doc)
    reader = csv.DictReader(audit)
    if not events:
        raise ValueError("Empty timing window")
    for row, other in zip(decisions(events, book.originals, earliest, END), reader, strict=True):
        expected = {
            k: ("" if v is None else str(v).lower() if type(v) is bool else str(v)) for k, v in row.items()
        }
        if list(expected) != reader.fieldnames or expected != other:
            raise ValueError("Inconsistent issuer, period, correction or timing flag")


class Ledger:
    def __init__(self, directory):
        self.directory = directory
        self.originals = defaultdict(list)
        self.amendments = defaultdict(list)
        self.selected = {}
        self.calendar = defaultdict(Counter)

    def receive(self, day, payload):
        meta, rows = payload["metadata"], payload["results"]
        count = meta["resultset"]["count"]
        if (
            not isinstance(rows, list)
            or type(count) is not int
            or count != len(rows)
            or meta["status"] != "200"
            or meta["message"] != "OK"
            or meta["parameter"] != {"date": day, "type": "2"}
        ):
            raise ValueError("Daily list metadata mismatch")
        stats = self.calendar[exact_day(day).year]
        stats["days"] += 1
        stats["records"] += len(rows)
        previous = 0
        for row in rows:
            seq = row["seqNumber"]
            if type(seq) is not int or seq <= previous:
                raise ValueError("Repeated or unordered list position")
            previous = seq  # Gaps in a public list do occur.
            kind = row["docTypeCode"]
            if kind not in ("120", "130"):
                continue
            e = event(row)
            if kind == "130":
                self.amendments[e.doc].append(e)
                stats["amendments"] += 1
                continue
            self.originals[e.doc].append(e)
            stats["originals"] += 1
            stats["edited"] += row["docInfoEditStatus"] != "0"
            stats["withdrawn"] += row["withdrawalStatus"] != "0"
            stats["restricted"] += row["disclosureStatus"] != "0"
            if eligible(row, e, self.directory, day):
                if e.doc in self.selected:
                    raise ValueError("Repeated eligible ID")
                self.selected[e.doc] = e
                stats["eligible"] += 1

    def summarize(self, cutoff):
        if self.originals.keys() & self.amendments.keys():
            raise ValueError("Ambiguous type for one ID")
        links, earliest = match(self.originals, self.amendments)
        calendar = [
            dict(year=y, **{k: self.calendar[y][k] for k in COUNTS})
            for y in range(START.year, cutoff.year + 1)
        ]
        totals = {k: sum(row[k] for row in calendar) for k in COUNTS}
        events = list(self.selected.values())
        years = [
            fiscal(y, [e for e in events if e.end.year == y], self.originals, earliest, cutoff) for y in YEARS
        ]
        spans = defaultdict(set)
        for e in events:
            spans[e.issuer].add(e.end.year)
        totals.update(
            issuers=len(spans),
            ten=sum(len(v) == 10 for v in spans.values()),
            documents=len(self.originals),
            corrections=len(self.amendments),
            periods=sum(v["periods"] for v in years),
            issuer_years=sum(v["issuers"] for v in years),
        )
        return {"totals": totals, "calendar": calendar, "links": links, "fiscal": years}


def scan(root, directory, start=START, end=END):
    inputs, book = Inputs(), Ledger(directory)
    folder = root / "index"
    for offset in range((end - start).days + 1):
        day = (start + timedelta(days=offset)).isoformat()
        data = inputs.checked(
            folder / f"{day}.json", folder / f"{day}.receipt", f"documents.json?date={day}&type=2", day
        )
        book.receive(day, json.loads(data))
    return book, inputs


def inventory(folder, expected):
    if {p.name for p in folder.iterdir()} != expected:
        raise ValueError("Incomplete or extra archive members")


def pilot(root, book):
    folder = root / "reports"
    docs = list(book.selected)[:99]
    # The intake had an additional anchor exception. The anchor is already in the 99.
    if len(docs) != 99 or "S1009HQ7" not in docs:
        raise ValueError("Pilot selection changed")
    inventory(
        folder,
        {doc + suffix for doc in docs for suffix in (".zip", ".pdf", ".check", ".receipt", ".pdf.receipt")},
    )
    inputs, manifest, seen = Inputs(), [], set()
    for doc in docs:
        e = book.selected[doc]
        day = e.filed.isoformat()
        blob = inputs.checked(
            folder / f"{doc}.zip", folder / f"{doc}.receipt", f"documents/{doc}?type=1", day
        )
        pdf = inputs.checked(
            folder / f"{doc}.pdf", folder / f"{doc}.pdf.receipt", f"documents/{doc}?type=2", day
        )
        check = json.loads(read(folder / f"{doc}.check", 4096))
        if (
            check != {"date": day, "issuer": e.issuer, "period": e.end.isoformat(), "passed": True}
            or check["passed"] is not True
            or not pdf.startswith(b"%PDF-")
            or not e.start
            or not blob.startswith(b"PK\x03\x04")
        ):
            raise ValueError("Invalid pilot evidence")
        seen.update([sha256(pdf).digest(), sha256(blob).digest()])
        manifest.append(
            {
                "doc": doc,
                "issuer": e.issuer,
                "start": e.start.isoformat(),
                "end": e.end.isoformat(),
                "filed": day,
                "size": len(blob),
                "sha256": sha256(blob).hexdigest(),
            }
        )
    if len(seen) != 2 * len(docs):
        raise ValueError("Repeated pilot payload")
    return manifest, inputs


def reconcile(status, coverage, report_count, inputs):
    totals = coverage["totals"]
    expected = {key: totals[key] for key in ("days", "records", "originals", "amendments", "eligible")}
    expected.update(total_days=(END - START).days + 1, pairs=report_count, review=0)
    if (
        status["state"] != "complete"
        or status["date"] != END.isoformat()
        or any(type(status[key]) is not int or status[key] != value for key, value in expected.items())
        or expected["days"] != expected["total_days"]
    ):
        raise ValueError("Incomplete or inconsistent intake")
    finished = datetime.fromisoformat(status["utc"])
    if finished.utcoffset() != timedelta() or any(max(x.times) > finished for x in inputs):
        raise ValueError("Completion predates receipt")


def replay(root, directory, proof):
    inventory(
        root / "index",
        {
            f"{START + timedelta(days=i)}.{suffix}"
            for i in range((END - START).days + 1)
            for suffix in ("json", "receipt")
        },
    )
    book, index = scan(root, companies(directory, proof["directory"]))
    manifest, reports = pilot(root, book)
    if index.seal.hexdigest() != proof["index"] or reports.seal.hexdigest() != proof["reports"]:
        raise ValueError("Different archive")
    result = book.summarize(END)
    reconcile(json.loads(read(root / "status.json", 4096)), result, len(manifest), (index, reports))
    result["totals"].update(directory=len(book.directory), index_bytes=index.size, report_bytes=reports.size)
    return book, manifest, result


def public_counts(result):
    """Serialize only count fields in a stable order. No report keys or filing text."""

    def count(row, fields):
        out = {key: row[key] for key in fields}
        if any(type(value) is not int or not 0 <= value < 10**11 for value in out.values()):
            raise ValueError("Unexpected value in the publication counts")
        return out

    totals = (
        *COUNTS,
        "issuers",
        "ten",
        "documents",
        "corrections",
        "periods",
        "issuer_years",
        "directory",
        "index_bytes",
        "report_bytes",
    )
    fiscal_fields = (
        "year",
        "eligible",
        "periods",
        "issuers",
        "multiple",
        "repeated",
        "unique",
        "standard",
        "day90",
        "month3",
        "day_only",
        "month_only",
        "march",
        "march90",
        "march3",
        "march_only",
        "pre_open",
        "pre_close",
        "after",
        "weekend",
        "affected",
        "followed",
        "changed365",
    )
    pilot_fields = (
        "pairs",
        "issuers",
        "domestic",
        "ifrs",
        "us",
        "consolidated",
        "standalone",
        "complete",
        "facts",
    )
    public = {
        "totals": count(result["totals"], totals),
        "calendar": [count(r, ("year", *COUNTS)) for r in result["calendar"]],
        "fiscal": [count(r, fiscal_fields) for r in result["fiscal"]],
        "links": count(result["links"], LINKS),
        "pilot": count(result["pilot"], pilot_fields),
    }
    return "export const japan = " + json.dumps(public, separators=(",", ":")) + ";"


def outside(path):
    if path.absolute() != path.resolve() or any(
        git_marker(p) for p in (path.resolve(), *path.resolve().parents)
    ):
        raise ValueError("Use a canonical path outside any checkout")
    return path.resolve()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="Complete offline intake with index, reports and status")
    parser.add_argument("directory", type=Path, help="Frozen issuer and security code directory")
    parser.add_argument("new", type=Path, help="New private pilot CSV or, with both audits, aggregate JSON")
    parser.add_argument("--windows", type=Path, help="Private Java jp-window output")
    parser.add_argument("--statements", type=Path, help="Private Java jp-statements output")
    parser.add_argument("--counts", action="store_true", help="Also print the reviewed count module")
    args = parser.parse_args()
    if bool(args.windows) != bool(args.statements) or args.counts and not args.windows:
        parser.error("Provide both Java audits or neither")
    root, directory, target = map(outside, (args.archive, args.directory, args.new))
    if target.is_relative_to(root) or target.exists():
        raise ValueError("Use a new file outside the input archive")
    proof = json.loads(JAPAN_LEDGER.read_bytes())
    book, manifest, result = replay(root, directory, proof)
    if args.windows:
        from . import jp_statements

        with outside(args.windows).open(encoding="ascii", newline="") as audit:
            check_timing(book, audit)
        with outside(args.statements).open(encoding="ascii", newline="") as audit:
            result["pilot"] = jp_statements.compare(manifest, root / "reports", audit)
    with open(
        target, "x", encoding="ascii", newline="", opener=lambda p, flags: os.open(p, flags, 0o600)
    ) as out:
        if args.windows:
            print(json.dumps(result, indent=2, allow_nan=False), file=out)
        else:
            writer = csv.DictWriter(out, PILOT, lineterminator="\n")
            writer.writeheader()
            writer.writerows(manifest)
    if args.counts:
        print(public_counts(result))


if __name__ == "__main__":
    main()
