"""Check two periods of sales and costs, plus closing assets, in PDFBox text."""
import re
from unicodedata import normalize

from . import revenue_rows as rr

CURRENCY = re.compile(r"(?:金额)?单位:?(?:人民币)?元(?:币种:?人民币)?")
TITLE = re.compile(r"(?:\(?[0-9]{1,3}[).、]{0,2})?营业收入[和及、与/]?营业成本(?:情况)?")
EXCLUDE = re.compile(r"母公司|单体报表|重述|调整|更正|追溯|重列|美元|港币|日元|万元|千元|亿元|外币|USD|HKD")
LABEL = re.compile(r"(?:[一二三四五六七八九十0-9]{1,3}[、.])?(?:(?:其中|减):)?营业成本"
                   r"(?:注释[0-9]{1,3}|[一二三四五六七八九十、().0-9注附]{1,14})?")
BALANCE = re.compile(r"(?:[一二三四五六七八九十0-9(]{1,4}[、.)])?(?:20[0-9]{2}年度?)?合并资产负债表")


def row(raw, label, count):
    tokens = normalize("NFKC", raw).replace("−", "-").rsplit(None, count)
    if len(tokens) != count + 1 or not re.fullmatch(label, rr.compact(tokens[0])):
        return None
    try:
        return tuple(rr.money(item, 0) for item in tokens[1:])
    except ValueError:
        return None


def strip_banner(lines, fiscal):
    """Ignore page furniture only in a recognized footer/header pair."""
    kept = []
    banner = re.compile(rf".{{1,60}}{fiscal}年年?度报告(?:全文)?")
    for raw in lines:
        s = rr.compact(raw)
        if not s:
            continue
        if (kept and banner.fullmatch(s) and not EXCLUDE.search(s)
                and re.fullmatch(r"\d{1,4}(?:/\d{1,4})?|第\d{1,4}页/?共\d{1,4}页", rr.compact(kept[-1]))):
            kept.pop()
        else:
            kept.append(raw)
    return kept


def note(text, fiscal):
    """Find three consecutive labelled lines first, then check what the header describes."""
    lines = strip_banner(text.splitlines(), fiscal)
    labels = [rr.compact(line) for line in lines]
    found = []
    for i, s in enumerate(labels):
        if not s.startswith("主营业务") or i + 2 >= len(lines):
            continue
        main = row(lines[i], "主营业务", 4)
        other = row(lines[i + 1], "其他业务", 4)
        total = row(lines[i + 2], "合计", 4)
        if None in (main, other, total):
            continue
        start = next((j for j in range(i-1, max(-1, i-10), -1) if TITLE.fullmatch(labels[j])), None)
        if start is None:
            continue
        header = labels[start+1:i]
        columns = "".join(header).replace("项目", "")
        if not columns.endswith("收入成本收入成本") or EXCLUDE.search(columns):
            continue
        dates = {"本期发生额上期发生额", "本年发生额上年发生额",
                 f"{fiscal}年{fiscal-1}年", f"{fiscal}年度{fiscal-1}年度"}
        unit = [h for h in header if CURRENCY.fullmatch(h)]
        if len(unit) != 1:
            continue
        body = columns.removeprefix("√适用□不适用").replace(unit[0], "", 1).removesuffix("收入成本收入成本")
        if body not in dates:
            continue
        if not all(a[0] + b[0] == c[0] for a,b,c in zip(main, other, total, strict=True)):
            return None
        found.append((main + other + total, "人民币" in unit[0]))
    return found[0] if len(found) == 1 else None


def income(text, fiscal):
    sales = rr.independent([text], fiscal)
    if not sales or sales.scale != 0:
        return None
    costs = []
    for raw in text.split("\n")[sales.line:sales.line+13]:
        s = rr.compact(raw)
        if rr.STOP.search(s) or rr.TITLE.fullmatch(s) or BALANCE.fullmatch(s):
            break
        if item := row(raw, LABEL, 2):
            costs.append(item)
    if len(costs) != 1:
        return None
    current, prior = costs[0]
    return ((sales.amount, sales.step), current, (sales.prior, sales.prior_step), prior), sales.currency == "CNY"


def balance_header(header, fiscal):
    """Read closing assets only. A 1 January opening balance need not equal last year's close."""
    end = f"{fiscal}年12月31日"
    explicit = {end + f"{fiscal-1}年12月31日", end + f"{fiscal}年1月1日"}
    relative = {"期末余额期初余额", "年末余额年初余额", "期末数期初数", "年末数年初数"}
    units, periods, dated = [], [], 0
    for i, raw in enumerate(header):
        if raw in {"流动资产", "流动资产:"}:
            break
        if EXCLUDE.search(raw):
            return None
        if (periods and units and i+1 < len(header) and header[i+1] in {"流动资产", "流动资产:"}
                and re.fullmatch(rf".{{1,60}}有限公司{fiscal}年年?度报告全文", raw)):
            continue
        h = re.sub(r"^(?:编制单位:?)?[^:]{1,70}有限公司(?=\d{4}年)", "", raw)
        column = re.sub(r"^(?:项目|科目)?(?:附注)?", "", h)
        if column in explicit or column in relative:
            periods.append(column)
            continue
        if h.startswith(end):
            dated += 1
            h = h.removeprefix(end)
        if CURRENCY.fullmatch(h):
            units.append(h)
        elif re.search(r"\d{4}年|单位:?元|币种", h):
            return None
    if len(periods) != 1 or len(units) != 1 or dated > 1 or (periods[0] in relative and not dated):
        return None
    return units[0]


def assets(text, fiscal):
    """A relative year label requires the dated year end in the same heading."""
    lines = strip_banner(text.splitlines(), fiscal)
    labels = [rr.compact(line) for line in lines]
    found = []
    for i, s in enumerate(labels):
        if not BALANCE.fullmatch(s):
            continue
        unit = balance_header(labels[i+1:i+12], fiscal)
        if unit is None:
            continue
        for j in range(i+1, len(lines)):
            label = labels[j]
            if BALANCE.fullmatch(label) or rr.TITLE.fullmatch(label) or EXCLUDE.search(label):
                break
            if item := row(lines[j], "资产总(?:计|额)", 2):
                found.append((item[0], "人民币" in unit))
    return found[0] if len(found) == 1 else None
