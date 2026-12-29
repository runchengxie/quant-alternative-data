"""Read labelled revenue rows and issuer evidence independently from saved text pages."""
from dataclasses import dataclass, fields
from decimal import Decimal
import re
from unicodedata import normalize

from .benchmarks.score import matches
from .statement_recovery import ABSENT, monetary


@dataclass(frozen=True)
class Columns:
    page: int
    title_line: int
    years_line: int
    line: int
    scale: int
    currency: str
    amount: Decimal
    step: Decimal
    prior: Decimal
    prior_step: Decimal


BLOCKS = ABSENT | {
    "multi_scope", "split_page", "adjusted", "unit_outside_header", "label",
    "repeated", "currency", "year_labels", "prior_missing",
}
COORDS = ("page", "title_line", "years_line", "line")
JAVA_FIELDS = {f.name for f in fields(Columns)} | {"sha256", "layout_sha256", "status"}
UNITS = {"元": 0, "千元": 3, "万元": 4, "百万元": 6}
UNIT = re.compile(r"(?:单位:?(?:均?为)?(?:人民币)?|人民币)(百万元|万元|千元|元)")
MONEY = r"(?:[1-9][0-9]{0,2}(?:,[0-9]{3})+|0|[1-9][0-9]{0,15})(?:\.[0-9]{1,2})?"
CELL = re.compile(rf"[-+]?{MONEY}|\({MONEY}\)")
LABEL = re.compile(r"(?:[一二三四五六七八九十0-9]{1,3}[、.)])?(?:其中:)?营业收入"
                   r"(?:注释[0-9]{1,3}|[一二三四五六七八九十、().0-9注附]{1,14})?")
TITLE = re.compile(r"(?:[一二三四五六七八九十0-9(]{1,4}[、.)])?(?:20[0-9]{2}年度?)?合并(?:损益|利润)表")
STOP = re.compile(r"母公司|本公司|财务报表附注|重述|追溯|重列|更正|调整|重新列报|"
                  r"中期|半年度|季度|合并现金流量表|美元|港币|港元|外币|日元|欧元|澳元|USD|HKD|JPY|EUR", re.I)


def java_result(row, doc, *, window=None):
    extra = ("title_page", "years_page") if window else ()
    if (not row or set(row) != JAVA_FIELDS.union(extra) or None in row.values()
            or any(row[k] != doc[k] for k in ("sha256", "layout_sha256"))):
        raise ValueError("Java result does not match receipt")
    if row["status"] in BLOCKS or (window and row["status"] == "discontinuity"):
        if any(value for key, value in row.items() if key not in ("sha256", "layout_sha256", "status")):
            raise ValueError("Amount or location attached to a failure")
        return None
    if row["status"] != "candidate" or row["currency"] not in ("unit_only", "CNY"):
        raise ValueError("Invalid comparative result")
    if not all(re.fullmatch("[1-9][0-9]{0,6}", row[k]) for k in COORDS + extra):
        raise ValueError("Missing coordinate")
    page, title, years, line = (int(row[k]) for k in COORDS)
    start, middle = int(row.get("title_page", page)), int(row.get("years_page", page))
    if (page > int(doc["pages"]) or not (start, title) < (middle, years) < (page, line)
            or page - start > 1 or window and window != dict(sha256=row["sha256"], first=start, last=page)):
        raise ValueError("Invalid physical coordinates")
    prior = monetary(dict(scale=row["scale"], amount=row["prior"], step=row["prior_step"]))
    return Columns(page, title, years, line, int(row["scale"]), row["currency"], *monetary(row), *prior)


def money(token, scale):
    if not CELL.fullmatch(token):
        raise ValueError("Ambiguous monetary cell")
    value = Decimal(token.replace(",", "").replace("(", "-").rstrip(")"))
    return value.scaleb(scale), Decimal(1).scaleb(scale + value.as_tuple().exponent)


def compact(s):
    return "".join(normalize("NFKC", s).split())


def page_rows(body, page, fiscal):
    """Start from a title and locate the year pair before reading any figures."""
    heading = re.compile(rf"(?:项目|科目)?(?:附注)?[一二三四五六七八九十、]{{0,4}}{fiscal}年度?{fiscal-1}年度?")
    title = years = scale = None
    cny = False
    for i, raw in enumerate(body.split("\n"), 1):
        s = compact(raw)
        if TITLE.fullmatch(s):
            title, years, scale, cny = i, None, None, False
            continue
        if not title:
            continue
        if STOP.search(s) or i - title > 32:
            title = None
            continue
        if heading.fullmatch(s):
            if years:
                title = None
            years = i
        for unit in UNIT.findall(s):
            if scale is not None and scale != UNITS[unit]:
                title = None
            scale = UNITS[unit]
        cny |= "人民币" in s
        if not title or not years or scale is None or "营业收入" not in s:
            continue
        fields = normalize("NFKC", raw).replace("−", "-").rsplit(None, 2)
        if len(fields) != 3 or not LABEL.fullmatch(compact(fields[0])):
            continue
        try:
            current, prior = money(fields[1], scale), money(fields[2], scale)
        except ValueError:
            continue
        yield Columns(page, title, years, i, scale, "CNY" if cny else "unit_only", *current, *prior)


def independent(pages, fiscal):
    candidates = [item for p, body in enumerate(pages, 1)
                  if "合并" in body and ("利润表" in body or "损益表" in body)
                  for item in page_rows(body, p, fiscal)]
    return candidates[0] if len(candidates) == 1 else None


def compare(previous, current):
    a, b = previous.amount, current.prior
    if a == b:
        return "equal"
    if previous.step > current.prior_step and matches(b, a, previous.step):
        return "rounded"
    if current.prior_step > previous.step and matches(a, b, current.prior_step):
        return "rounded"
    return "different"


# Look only in the front matter. A company-wide reporting currency cannot be
# inferred from a random RMB amount elsewhere in the document.
REG = re.compile(r"(?:统一社会信用代码|社会信用代码)[(:、号为码证)]{0,8}([A-Z0-9]{18})(?![A-Z0-9])")
LEGAL = re.compile(r"(?:公司的?中文名称|中文全称|公司法定中文名称):?"
                   r"([\u4e00-\u9fff()A-Z0-9]{2,42}?(?:股份有限公司|股份公司|集团公司|有限责任公司))")
CODE = re.compile(r"(?:股票代码|证券代码|A股代码):?([0-9]{6})(?![0-9])")
GLOSSARY = re.compile(r"^(?:人民币)?元(?:(?:[/、及或(),和至])?(?:人民币)?[万千亿百]{0,2}元){0,5}"
                      r"(?:指|系|:)人民币元")
CHECK = r"[☑√✓✔■\u2612\uf052\uf0fe]"
EMPTY = r"[□☐▢\uf0a3]"


def adjustment(prompt):
    if re.match(rf"^[:?]?{CHECK}是{EMPTY}否", prompt):
        return "yes"
    if re.match(rf"^[:?]?{EMPTY}是{CHECK}否", prompt):
        return "no"
    return "unknown"


def profile(pages, code, valid):
    """Keep page and line for every identity or currency assertion used."""
    evidence = {}
    seen = False
    for page, body in enumerate(pages[:25], 1):
        lines = [compact(s) for s in body.split("\n")]
        for i, line in enumerate(lines):
            if not line:
                continue
            seen |= code in line
            for field, pattern in (("legal", LEGAL), ("registration", REG), ("ticker", CODE)):
                if match := pattern.search(line):
                    value = match[1]
                    # The ordinary corporate 91 prefix is a conservative scope restriction.
                    if field == "registration" and not (value.startswith("91") and valid(value)):
                        field = "unverified_registration"
                    evidence.setdefault(field, {}).setdefault(value, (page, i + 1))
            if GLOSSARY.search(line):
                evidence.setdefault("glossary", {}).setdefault("CNY", (page, i + 1))
            if "调整或重述以前年度会计数据" in line or ("追溯调整" in line and "会计数据" in line):
                tail = "".join(lines[i:i+4]).split("会计数据", 1)[-1]
                evidence.setdefault("adjustment", {}).setdefault(adjustment(tail), (page, i + 1))
    return {"code_seen": seen, "evidence": evidence}


def unique(profile, field):
    candidates = profile["evidence"].get(field, {})
    return next(iter(candidates)) if len(candidates) == 1 else None


def confirmed_currency(row, profile):
    return row.currency == "CNY" or row.scale == 0 and unique(profile, "glossary") == "CNY"


def identity(a, b, code, legal):
    first, second = unique(a, "registration"), unique(b, "registration")
    if any(not p["code_seen"] or p["evidence"].get("unverified_registration") or
           len(p["evidence"].get("registration", {})) > 1 or
           any(s != code for s in p["evidence"].get("ticker", {})) for p in (a, b)):
        return "review"
    if first and second and first != second:
        return "id_change"
    names = [unique(p, "legal") for p in (a, b)]
    if None in names:
        return "no_name"
    if names[0] != names[1]:
        return "name_change"
    if names[0] != compact(legal):
        return "master_differs"
    return "registration" if first and second else "name_only"
