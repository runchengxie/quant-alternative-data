"""Build the private matched cash experiment from frozen statements. Never fetch or publish data."""
from collections import Counter
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re

from src.quant_alternative_data.research.cn_rd.holdout import frozen_sample, load_protocol
from src.quant_alternative_data.storage import git_marker
from src.quant_alternative_data.evaluation.decade import asof, digest
from src.quant_alternative_data.evaluation.edgar_check import WINDOW

YEARS = range(2016, 2025)
MATCH = ("cik", "sic", "audit", "year", "status", "amendments", "accession", "filed", "accepted", "received")
STEPS = ("inventory", "receivables", "payables")
PRICES = ("three_month", "twelve_month")
COLUMNS = ("market", "year", "symbol", "industry", "shared", "stage", "published",
           "ocf", "profit", "assets", *STEPS, "next_date", "next_ocf", "next_assets", *PRICES)


def private_dir(folder):
    if folder.exists() or folder.is_symlink():
        raise FileExistsError("Expected a new directory")
    path = folder.resolve()
    if any(git_marker(p) for p in (path, *path.parents)):
        raise ValueError("Keep private observations outside Git")
    path.mkdir(mode=0o700)
    return path


def checked(path, sha):
    if not path.is_file() or digest(path) != sha:
        raise ValueError("Input does not match the frozen study: "+path.name)
    return path


def milliunits(amount, *, precision=2):
    """Store all amounts in thousandths of local currency. Require whole cents except signed A-share details."""
    if amount is None or amount == "":
        return None
    try:
        value = Decimal(str(amount))*1000
    except InvalidOperation as exc:
        raise ValueError("Expected a decimal amount") from exc
    if not value.is_finite() or value != value.to_integral_value() or abs(value) >= 2**63:
        raise ValueError("Invalid amount or precision")
    if precision == 2 and int(value) % 10:
        raise ValueError("Expected whole fen or cents")
    return int(value)


def effects(tag):
    # Companyfacts stores increases. Only the two asset increases consume operating cash.
    return tuple(None if (v := milliunits(tag[k])) is None else sign*v
                 for k, sign in zip(STEPS, (-1, -1, 1), strict=True))


def row(market, year, symbol, industry, shared=0):
    return dict.fromkeys(COLUMNS) | dict(market=market, year=year, symbol=symbol, industry=industry,
                                         shared=shared, stage="undated")


def base(r, published, cash, profit, assets):
    if None in (cash, profit, assets) or assets <= 0:
        r["stage"] = "incomplete"
        return False
    r.update(published=published, ocf=cash, profit=profit, assets=assets, stage="reported")
    return True


def outcome(r, published, cash, assets):
    if cash is not None and assets is not None and assets > 0:
        r.update(next_date=published, next_ocf=cash, next_assets=assets)


def us_rows(panel, tags, *, window=WINDOW, joint=()):
    def index(records):
        result = {(r["cik"], int(r["year"])): r for r in records}
        if len(result) != len(records):
            raise ValueError("Repeated US issuer-year")
        return result

    main, extra = index(panel), index(tags)
    issuers = {r["cik"] for r in panel}
    if not issuers or main.keys() != extra.keys() or set(main) != {(c,y) for c in issuers for y in window}:
        raise ValueError("Incomplete US grid")
    fixed = {}
    for key, report in main.items():
        if any(report[k] != extra[key][k] for k in MATCH):
            raise ValueError("Mismatched issuer, dates or original accession")
        label = (report["sic"], report["audit"])
        if label[1] not in {"verified", "review"} or fixed.setdefault(key[0], label) != label:
            raise ValueError("Inconsistent US cohort")
    primary = [r for r in panel if r["audit"] == "verified"]
    counts = Counter(r["accession"] for r in primary if r["accession"])
    shared = set(joint) | {r["cik"] for r in primary if counts[r["accession"]] > 1}
    result = []
    for (cik, year), current in sorted(main.items()):
        if current["audit"] != "verified" or year not in YEARS:
            continue
        r = row("US", year, cik, current["sic"][:2], int(cik in shared))
        if current["status"] == "original":
            # Count tag availability even where the frozen profit or cash concept is missing.
            base(r, current["filed"], milliunits(current["ocf"]), milliunits(current["profit"]),
                 milliunits(current["assets"]))
            r.update(zip(STEPS, effects(extra[cik, year]), strict=True))
        following = main[cik, year+1]
        if following["status"] == "original":
            outcome(r, following["filed"], milliunits(following["ocf"]), milliunits(following["assets"]))
        result.append(r)
    return result


def china_row(year, member, reports):
    symbol = member["symbol"]
    r = row("CN", year, symbol, member["industry"])
    r.update({k:member[k] for k in PRICES})
    balance, income, flows = (reports[k] for k in ("balancesheet", "income", "cashflow"))
    key = year, symbol
    b, i, c = balance.get(key), income.get(key), flows.get(key)
    if b and i and c and b[0] == i[0] == c[0]:
        cash = milliunits(c[1])
        if base(r, c[0], cash, milliunits(i[1]), milliunits(b[1])):
            if cash != milliunits(c[2]):
                r["stage"] = "unbalanced"
            else:
                r.update(zip(STEPS, (milliunits(v, precision=3) for v in c[3:]), strict=True))
    # No requirement to be a member, break out working capital or earn a profit next year.
    key = year+1, symbol
    b, c = balance.get(key), flows.get(key)
    if b and c and b[0] == c[0]:
        outcome(r, c[0], milliunits(c[1]), milliunits(b[1]))
    return r


# The source calls the receivables decrease decr_oper_payable. The separate increase is payables.
FIELDS = {
    "cashflow": "n_cashflow_act, im_net_cashflow_oper_act, decr_inventories, decr_oper_payable, incr_oper_payable",
    "income": "n_income",
    "balancesheet": "total_assets",
}


def statements(contract, frozen, symbols, excluded):
    import duckdb

    metadata = json.loads(contract.read_bytes())["assets"]
    source = Path(metadata["normalized_fundamentals"]["resolved_path"])
    with duckdb.connect(config={"threads":2, "memory_limit":"1200MB"}) as db:
        reports = {}
        for name, columns in FIELDS.items():
            suffix = f"components/{name}/data/part.parquet"
            path = checked(source/suffix, frozen["normalized_fundamentals/"+suffix])
            values = db.execute(f"""
                select ts_code,end_date,ann_date,f_ann_date,f_ann_date,{columns}
                from read_parquet(?,hive_partitioning=false)
                where report_type='1' and comp_type='1'
                and ts_code in (select unnest(?))
                and right(end_date,4)='1231' and end_date between '20161231' and '20251231'
                """, [str(path), sorted(symbols)]).fetchall()
            # Keep the repeated actual date for the cross-statement comparison.
            reports[name] = asof(values, excluded)
    return reports


def check_tagen(reports, accounts):
    with accounts.open(newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["id"] == "tagen"]
    if [int(r["end"][:4]) for r in rows] != list(range(2020, 2026)):
        raise ValueError("Expected six original filings")
    for entry in rows:
        key = int(entry["end"][:4]), "000090.SZ"
        flow = reports["cashflow"][key]
        expected = tuple(milliunits(entry[k]) for k in ("ocf", "ocf", *STEPS))
        if flow[0] != entry["published"].replace("-", "") or tuple(map(milliunits, flow[1:])) != expected:
            raise ValueError("Recheck operating receivables and payables against the original cash notes")


def mainland(contract, archive, manifest, accounts):
    excluded = set(frozen_sample(load_protocol()))
    members = {}
    for year in YEARS:
        path = archive/f"cash-{year}.jsonl"
        with checked(path, manifest[path.name]).open(encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                symbol = r["symbol"]
                if (not re.fullmatch(r"(?:60|68|00|30)[0-9]{4}[.](?:SH|SZ)", symbol)
                        or symbol[:6] in excluded or (year,symbol) in members):
                    raise ValueError("Unexpected, excluded or duplicate A-share member")
                members[year,symbol] = {k:r[k] for k in ("symbol", "industry", *PRICES)}
    symbols = {symbol for _,symbol in members} | {"000090.SZ"}
    if any(s[:6] in excluded for s in symbols):
        raise ValueError("Invalid issuer selection")
    frozen = json.loads(checked(archive/"inputs.json", manifest["inputs.json"]).read_bytes())
    reports = statements(contract, frozen, symbols, excluded)
    check_tagen(reports, accounts)
    return [china_row(y,r,reports) for (y,_),r in members.items()]


def prepare(contract, archive, sec, tags, receipt, output, *, fingerprints, accounts):
    manifest = json.loads(fingerprints.read_bytes())
    for file in ("index.csv","panel.csv","agreement.json"):
        checked(sec/file, manifest[file])
    checked(tags, manifest["tags.csv"])
    for file, n, key in ((sec/"agreement.json", 10505, "panel.csv"),(receipt, 6303, "tags.csv")):
        data = json.loads(file.read_bytes())
        if (data["panel_sha256"], data["firms"], data["checks"]) != (manifest[key], 191, n):
            raise ValueError("SEC field checks incomplete")
    with (sec/"panel.csv").open(newline="") as f, tags.open(newline="") as g:
        us = us_rows(list(csv.DictReader(f)),list(csv.DictReader(g)))
    cn = mainland(contract, archive, manifest, accounts)
    folder = private_dir(output)
    with (folder/"accounts.csv").open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f,COLUMNS)
        writer.writeheader()
        writer.writerows(cn+us)
    return {"CN":len(cn),"US":len(us),"sha256":digest(folder/"accounts.csv")}
