"""Read the original English DART annual exports offline. Never infer an as-of date."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import zipfile

URL = "https://engopendart.fss.or.kr/cmm/downloadFnlttZip.do?fl_nm="
FILENAME = re.compile(r"(201[6-9]|202[0-5])_4Q_(BS|PL|CF|CE)_[0-9]{14}_ENG\.zip")
TAGS = {"BS": ("assets", b"Assets", {"01"}), "PL": ("profit", b"ProfitLoss", {"02","03"}),
        "CF": ("cash", b"CashFlowsFromUsedInOperatingActivities", {"04"})}
REPORT = (b"Annual Report", "사업보고서".encode("cp949"))
MARKETS = {"KOSPI-listed","KOSDAQ-listed"}
KIND = ("assets","profit","cash")
YEARS = range(2016,2026)
MIB = 1024**2


@dataclass(frozen=True)
class Fact:
    code: str
    end: str
    name: str
    market: str
    sector: str
    month: str
    field: str
    value: int | None
    prior: int | None
    implicit: bool


@dataclass(frozen=True)
class Accounts:
    status: str
    name: str = ""
    sector: str = ""
    market: str = ""
    assets: int | None = None
    profit: int | None = None
    cash: int | None = None
    prior_assets: int | None = None
    prior_profit: int | None = None
    prior_cash: int | None = None
    implicit: bool = False


def frozen(path, limit, digest):
    if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= limit:
        raise ValueError("Missing or oversized local DART input")
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError("DART fingerprint mismatch")
    return data


def archive(root, name, digest):
    match = FILENAME.fullmatch(name)
    if not match or root.resolve() != root:
        raise ValueError("Expected canonical paths and dated annual ZIP names")
    year, kind = match.groups()
    meta = json.loads(frozen(root/(name+".meta"), 16384, digest))
    if (meta["year"] != year or meta["table"] != kind or meta["url"] != URL+name
            or datetime.fromisoformat(meta["received_at"]).utcoffset() is None
            or type(meta["bytes"]) is not int):
        raise ValueError("Inconsistent DART receipt")
    blob = frozen(root/name, 64*MIB, meta["sha256"])
    if len(blob) != meta["bytes"]:
        raise ValueError("DART archive length mismatch")
    return int(year), kind, blob


def money(cell):
    raw = cell.strip()
    if re.fullmatch(rb"-?(?:[0-9]{1,18}|[0-9]{1,3}(?:,[0-9]{3}){1,5})", raw):
        return int(raw.replace(b",", b""))
    return None


def entries(stream, year, kind, *, labels=None, include_early=False):
    field, tag, _ = TAGS[kind]
    tags = (b"ifrs_"+tag, b"ifrs-full_"+tag)
    header = [v.strip() for v in stream.readline().rstrip(b"\r\n").split(b"\t")]
    # The export appends a tab to the header only. Keep all internal placeholders.
    if header and header[-1] == b"":
        header.pop()
    if (header[1:5] != [b"Item code", b"Company name", b"Market category", b"Industry"]
            or header[6:11] != [b"Settlement month",b"Settlement date",b"Report type",b"Currency",b"Element id"]
            or header.count(b"Current term") != 1 or header.count(b"Previous term") != 1):
        raise ValueError("Unidentified DART columns")
    current, prior = header.index(b"Current term"), header.index(b"Previous term")
    if not 11 < current < prior:
        raise ValueError("Unexpected order of periods")
    for line in stream:
        if tag not in line:
            continue
        row = line.rstrip(b"\n\r").split(b"\t")
        if len(row) < 11 or row[10] not in tags:
            continue
        if len(row) != len(header):
            raise ValueError("Annual row differs from header")
        if row[9] != b"KRW" or not re.fullmatch(rb"\[[0-9A-Z]{6}\]", row[1]):
            continue
        # Count the type field before any exclusion by type or closing date.
        if labels is not None:
            if row[8] in REPORT:
                labels["english" if row[8] == REPORT[0] else "korean"] += 1
            elif row[8] == b"null":
                labels["literal"] += 1
            else:
                labels["other" if row[8].strip() else "blank"] += 1
        implicit = (include_early or year >= 2023) and row[8] == b"null"
        if not implicit and row[8] not in REPORT:
            continue
        end = date.fromisoformat(row[7].decode("ascii"))
        if end.year != year:
            continue
        name = row[2].strip()
        yield Fact(row[1][1:-1].decode(), end.isoformat(),
                   sha256(name).hexdigest() if name not in {b"",b"null"} else "",
                   row[3].strip().decode(), row[4].strip().decode(), row[6].strip().decode(),
                   field, money(row[current]), money(row[prior]), implicit)


def facts(blob, year, kind, *, labels=None, include_early=False):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        files = z.infolist()
        if (not files or len(files)>100 or len(set(z.namelist())) != len(files)
                or sum(info.file_size for info in files)>512*MIB
                or any(info.file_size>96*MIB or info.flag_bits & 1 for info in files)):
            raise ValueError("Unsafe annual ZIP")
        selected = 0
        for info in files:
            if kind == "CE" or "_Consolidated_" not in info.filename:
                # Only check integrity on changes in equity and separate accounts.
                with z.open(info) as member:
                    while member.read(MIB):
                        pass
                continue
            name = info.filename
            if (not name.startswith(f"{year}_Annual Report_") or not name.endswith(".txt")
                    or name.split("_")[2] not in TAGS[kind][2]):
                raise ValueError("Unexpected annual statement label")
            with z.open(info) as member:
                yield from entries(member, year, kind, labels=labels, include_early=include_early)
            selected += 1
        if kind != "CE" and not selected:
            raise ValueError("No consolidated statement")


def combine(rows):
    first = rows[0]
    if any(row.code != first.code for row in rows):
        raise ValueError("Mixed securities")
    if any(row.end != first.end for row in rows):
        return Accounts("multiple")
    if any(r.month != "12" or not r.end.endswith("-12-31") for r in rows):
        return Accounts("closing")
    if not first.name or len({(r.market, r.name, r.sector) for r in rows}) != 1:
        return Accounts("metadata")
    if first.market not in MARKETS:
        return Accounts("market")
    if not re.fullmatch("[0-9]{3}", first.sector):
        return Accounts("sector")
    if first.sector[:2] in ("64","65","66"):
        return Accounts("financial")

    def unique(field, attribute):
        data = {getattr(r,attribute) for r in rows if r.field==field}
        return data.pop() if len(data)==1 else None

    assets, profit, cash = (unique(k,"value") for k in KIND)
    if assets is None or assets <= 0 or profit is None:
        return Accounts("outcome")
    prior = [unique(k,"prior") for k in KIND]
    return Accounts("ok" if cash is not None else "no_cash", first.name, first.sector, first.market,
                    assets, profit, cash, *prior, any(r.implicit for r in rows))


def broad(rows):
    """Before applying the listed-firm requirements, replay the earlier three-item count."""
    observed = defaultdict(lambda: defaultdict(set))
    for r in rows:
        if r.value is not None:
            observed[r.code,r.end][r.field].add(r.value)
    return {key:tuple(next(iter(fields[k])) for k in KIND) for key, fields in observed.items()
            if all(len(fields[k])==1 for k in KIND) and next(iter(fields["assets"]))>0}


def annual_rows(root, manifest, expected, *, stop=None, include_early=False):
    """Stream the complete archive in year groups. Receipt and member checks apply to both studies."""
    inputs = json.loads(frozen(manifest, 65536, expected))
    seen = set()
    for year in YEARS:
        current = []
        labels = Counter()
        for name in sorted(inputs):
            if not name.startswith(str(year)+"_"):
                continue
            if stop is not None and stop.exists():
                raise InterruptedError("Stopped by operator")
            y, kind, blob = archive(root,name,inputs[name])
            if y!=year or (y,kind) in seen:
                raise ValueError("Repeated or misplaced archive")
            seen.add((y,kind))
            current.extend(facts(blob, year, kind, labels=labels, include_early=include_early))
        if not all((year,k) in seen for k in (*TAGS,"CE")):
            raise ValueError("Missing annual archive")
        yield year, current, labels
    if len(inputs)!=len(seen):
        raise ValueError("Unexpected archive")


def by_code(rows):
    items = defaultdict(list)
    for row in rows:
        items[row.code].append(row)
    return dict(sorted(items.items()))


def extract(root, manifest, expected):
    annual, wide, coverage = {}, {}, {}
    for year,current,_ in annual_rows(root,manifest,expected):
        items = by_code(current)
        broad_year = broad(current)
        wide.update(broad_year)
        annual[year] = {code:combine(rows) for code,rows in items.items()}
        counts = Counter(a.status for a in annual[year].values())
        eligible = [a for a in annual[year].values() if a.status=="ok"]
        coverage[year] = dict(records=len(items), broad=len(broad_year), status=dict(sorted(counts.items())),
                              implicit=sum(a.implicit for a in eligible))
        for code, r in annual[year].items():
            if r.status == "ok" and wide.get((code,f"{year}-12-31")) != (r.assets,r.profit,r.cash):
                raise ValueError("Listed issuer missing in the broad ledger")
    return annual, coverage, wide
