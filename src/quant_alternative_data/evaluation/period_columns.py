"""Read the public statement window from the revenue line back towards its heading."""

import re
from unicodedata import normalize

from . import revenue_rows as rows

# The two readers intentionally use different approaches. Java starts at the
# statement title. Here the final two cells belong to a single named row.
TITLE = re.compile(r"(?:[一二三四五六七八九十0-9(]{1,4}[、.)])?合并(?:利润|损益)表")
NOTES = r"[一二三四五六七八九十百]{1,5}"
NOTE = re.compile(
    rf"(?:附注)?(?:(?:{NOTES}[、.,]?)?\({NOTES}\)\d{{0,3}}|"
    rf"{NOTES}[、.,](?:{NOTES}|\d{{1,3}}[.]?)|{NOTES}[、.,]?\(\d{{1,3}}\)|\d{{1,3}})"
)
PREFIX = re.compile(r"(?:一、|1[.]|其中:)?营业收入")
FORBID = re.compile(
    r"外币|美元|美圆|美金|港币|港元|欧元|日元|韩元|英镑|新加坡元|新台币|澳元|亿元|"
    r"母公司|本公司|单体|个别|未经审计|追溯|重列|调整|重述|重新列报|更正|半[年期]|季度|中期|"
    r"IFRS|USD|EUR|JPY|HKD",
    re.IGNORECASE,
)
UNIT = re.compile(r"(?:金额)?单位:?(?:均?为)?(?:人民币)?(百万元|万元|千元|元)(?:币种:人民币)?")
PAGENO = re.compile(r"第?\d{1,4}(?:页(?:/共\d{1,4}页)?|/\d{1,4})?")
COLUMNS = re.compile(r"(?:项目|科目)?(?:(?:附注|注释号?)(?:" + NOTES + r")?)?")
PERIODS = {
    a + n + b + n
    for a, b in (("本期", "上期"), ("本年", "上年"), ("本期", "上年同期"))
    for n in ("金额", "发生额", "数")
}


def header(lines, fiscal, split, note, subtotal):
    """Account for every line between group title and revenue. Totals never fill a cell."""
    labels, units, dates, totals = [], [], [], []
    calendar = re.compile(
        rf"{fiscal}年(?:度|1[至—–-]12月|12月31日止年度|"
        rf"1月1日[至—–-](?:{fiscal}年)?12月31日止?)"
    )
    for i, text in enumerate(lines):
        if len(text) > 136 or FORBID.search(text):
            return None
        if split and (
            PAGENO.fullmatch(text) or re.fullmatch(rf".{{0,42}}{fiscal}年?年度报告(?:全文)?", text)
        ):
            continue
        if re.match(r"(一、)?营业总收入", text):
            if "合计" in text:
                return None
            totals.append(i)
            continue
        rest = COLUMNS.sub("", text, count=1)
        if re.fullmatch(rf"{fiscal}年度?{fiscal - 1}年度?", rest):
            labels.append((i, "years"))
            continue
        if rest.removesuffix("附注编号") in PERIODS:
            labels.append((i, "relative"))
            continue
        caption = calendar.search(text)
        if caption:
            dates.append(i)
            text = text[: caption.start()] + text[caption.end() :]
            if not text:
                continue
        if "公司" in text:
            left, _, suffix = text.rpartition("公司")
            if not re.fullmatch(r"[一-鿿A-Za-z()]{2,52}", left.removeprefix("编制单位:")):
                return None
            text = suffix
            if not text:
                continue
        if text.startswith("(") and text.endswith(")"):
            text = text[1:-1].removeprefix("除特别注明外,")
        unit = UNIT.fullmatch(text)
        if not unit:
            return None
        units.append((i, rows.UNITS[unit[1]], "人民币" in text))

    if not labels or not units or len(dates) > 1 or len({u[1] for u in units}) != 1:
        return None
    pos, mode = labels[0]
    if max([u[0] for u in units] + dates) > pos or len(totals) != int(subtotal) or totals and totals[0] < pos:
        return None
    if note and ("注" not in lines[pos] or not NOTE.fullmatch(note)):
        return None
    if len(labels) > 1:
        if len(labels) != 2 or not split or mode != "years" or lines[labels[1][0]] != lines[pos]:
            return None
        mode = "repeated"
    if mode == "relative" and (not dates or split):
        return None
    return mode, units[0][1], "CNY" if any(u[2] for u in units) else "unit_only"


def alternate(text, fiscal, split):
    clean, matches = [], []
    found = False
    for number, raw in enumerate(text.splitlines(), 1):
        line = normalize("NFKC", raw).replace("−", "-").strip()
        key = rows.compact(line)
        if not key:
            continue
        if PREFIX.match(key):
            if found:
                return None, None
            found = True
            cells = line.rsplit(None, 2)
            if len(cells) == 3:
                name = rows.compact(cells[0])
                mark = PREFIX.match(name)
                if mark:
                    for j in range(len(clean) - 1, max(-1, len(clean) - 13), -1):
                        if not TITLE.fullmatch(clean[j][1]):
                            continue
                        context = [k for _, k in clean[j + 1 :]]
                        meta = header(context, fiscal, split, name[mark.end() :], name.startswith("其中:"))
                        if meta:
                            mode, scale, unit = meta
                            try:
                                current = rows.money(cells[1], scale)
                                prior = rows.money(cells[2], scale)
                            except ValueError:
                                break
                            # Only the two cells, precision, unit and basis are compared.
                            # The alternate engine does not preserve physical line numbers.
                            matches.append(
                                (mode, rows.Columns(1, clean[j][0], 0, number, scale, unit, *current, *prior))
                            )
                        break
        clean.append((number, key))
    return matches[0] if len(matches) == 1 else (None, None)
