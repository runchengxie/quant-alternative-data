"""Read public delisting documents independently of the private study assignments."""
import csv
from datetime import datetime
from decimal import Decimal
import json
import re
from urllib.parse import urlsplit

from src.quant_alternative_data.paths import DELISTING_TERMS

FIELDS = ("symbol","delisted","form","successor","shares_per_old","cash_option_cny","source",
          "context","issuer","source_date","board_code","announced_start","alternate_delisted")
DOMAINS = {
    "static.cninfo.com.cn", "static.sse.com.cn", "www.sse.com.cn", "www.citics.com", "www.cs.ecitic.com",
    "www.95579.com", "www.tfzq.com", "www.essence.com.cn", "www.ccnew.com", "epaper.stcn.com",
    "finance.sina.com.cn", "pdf.dfcfw.com", "pccz.court.gov.cn", "www.neeq.com.cn",
}
LISTED = re.compile(r"(?:6[0-9]{5}\.SH|[03][0-9]{5}\.SZ)")
BOARD = {"registration", "transfer_notice", "board_record"}


def validate(row):
    kind = row["form"]
    if (kind not in BOARD | {"exchange","election"} or not LISTED.fullmatch(row["symbol"])
            or not re.fullmatch(r"[\u3400-\u9fffA-Za-z0-9]{2,30}", row["issuer"])):
        raise ValueError("Invalid issuer or notice category")
    for key in ("delisted","source_date","alternate_delisted","announced_start"):
        day = row[key]
        if not day and key in ("alternate_delisted","announced_start"):
            continue
        if not re.fullmatch("[0-9]{8}", day) or datetime.strptime(day,"%Y%m%d").strftime("%Y%m%d") != day:
            raise ValueError("Invalid notice date")
    for url in (row["source"], row["context"] or row["source"]):
        ref = urlsplit(url)
        if (ref.scheme != "https" or ref.netloc not in DOMAINS or not ref.path.strip("/")
                or re.search(r"[\s\\]", url)):
            raise ValueError("Unrecognized document")
        if ref.netloc == "www.neeq.com.cn":
            day = row["source_date"]
            legacy = rf"/uploads/1/file/public/{day[:6]}/{day}[0-9]{{6}}_[a-z0-9]+\.pdf"
            current = rf"/disclosure/{day[:4]}/{day[:4]}-{day[4:6]}-{day[6:]}/[0-9]+_[0-9]+\.pdf"
            if (url != row["source"] or kind != "transfer_notice" or ref.query
                    or ref.fragment != "page=1" or not re.fullmatch(f"{legacy}|{current}", ref.path)):
                raise ValueError("Unverified board notice or publication date")
    other, start = row["alternate_delisted"], row["announced_start"]
    if (other == row["delisted"] or ((other or kind=="board_record") and not row["context"])
            or bool(start) != (kind=="transfer_notice")
            or (start and (start <= max(other,row["delisted"]) or start < row["source_date"]))):
        raise ValueError("Missing context or inconsistent notice dates")
    if kind in BOARD:
        if not re.fullmatch(r"400[0-9]{3}",row["board_code"]):
            raise ValueError("Missing or invalid transfer board identifier")
    elif row["board_code"]:
        raise ValueError("A transfer board identifier cannot identify a share exchange or election")
    successor = row["successor"]
    if (bool(successor) != (kind=="exchange") or successor == row["symbol"]
            or (successor and not LISTED.fullmatch(successor))):
        raise ValueError("Inconsistent exchange successor")
    for key, required in (("shares_per_old","exchange"), ("cash_option_cny","election")):
        num = row[key]
        if (bool(num) != (kind==required) or
                (num and (not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?",num) or Decimal(num) <= 0))):
            raise ValueError("Inconsistent exchange or optional cash terms")


def reviewed_terms(path):
    result, symbols, board_codes = {}, set(), set()
    with path.open(encoding="utf-8",newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Unexpected public notice fields")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError("Malformed notice")
            validate(row)
            symbol, board = row["symbol"], row["board_code"]
            if symbol in symbols or (board and board in board_codes):
                raise ValueError("Repeated or ambiguous security")
            symbols.add(symbol)
            if board:
                board_codes.add(board)
            result[symbol,row["delisted"]] = row
    if not result:
        raise ValueError("No reviewed notices")
    return result


def timing(records, observations):
    """Check both dates against the frozen holding window. Never move the target."""
    matched = set()
    counts = dict(delisted=0, unreviewed=0, board_codes=0, date_conflicts=0,
                  sources_later=0, announced_starts=0, starts_later=0)
    for p in observations:
        if p["evidence"] != "delisted":
            continue
        counts["delisted"] += 1
        key = p["symbol"], p["delisted"]
        row = records.get(key)
        if not row:
            counts["unreviewed"] += 1
            continue
        matched.add(key)
        other = row["alternate_delisted"]
        for day in (p["delisted"], other):
            if day and not p["entry"] < day <= p["target"]:
                raise ValueError("Delisting date outside holding window")
        counts["date_conflicts"] += bool(other)
        counts["board_codes"] += bool(row["board_code"])
        counts["sources_later"] += row["source_date"] > p["target"]
        counts["announced_starts"] += bool(row["announced_start"])
        counts["starts_later"] += row["announced_start"] > p["target"]
    if matched != records.keys():
        raise ValueError("Public notice outside the reviewed sample or mismatched date")
    return counts


def public_notices():
    """Only the checked public file is an input. Never accept private paths or rows."""
    rows = reviewed_terms(DELISTING_TERMS).values()
    data = [{k:r[k] for k in FIELDS if r[k]} for r in rows]
    return "export const notices = [\n" + ",\n".join(
        "  "+json.dumps(r,ensure_ascii=False,separators=(",",":")) for r in data) + "\n];"
