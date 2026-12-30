"""Offline page test in a restricted worker. Read no coverage results or paths."""

import io
import json
import re
import sys
from unicodedata import normalize

# One field per physical cell. Merged headings never count as multiple columns.
NAME = re.compile(r"(?:项目名称|项目名$|项目内容)")
PROGRESS = re.compile("进展|进度|阶段|成果")
PURPOSE = re.compile("目标|目的|拟达到")
OTHER = re.compile("投入|投资|技术|影响|应用前景")
FINANCE = re.compile("募[集投]|承诺投资|募集资金|可行性变化|投资进度|投资收益|预计收益|投资标的")
TOTAL = re.compile("^(?:合计|小计|总计|其中|汇总)")
EMPTY = {"", "-", "--", "—", "/", "不适用", "无", "暂无"}


def compact(s):
    return "".join(normalize("NFKC", s or "").split())


def selected(s):
    return (
        "项目" in s
        and any(k in s for k in ("研发", "在研", "进展", "阶段", "目标", "目的"))
        and any(k in s for k in ("名称", "项目名", "项目内容"))
    )


def fields(cells):
    names = [i for i, s in enumerate(cells) if NAME.search(s)]
    if len(names) != 1 or FINANCE.search("".join(cells)):
        return None
    used = {names[0]}
    details = []
    for test in (PURPOSE, PROGRESS):
        for i, s in enumerate(cells):
            if i not in used and test.search(s):
                details.append(i)
                used.add(i)
                break
    if not details:
        return None
    if len(used) < 3 and not any(i not in used and OTHER.search(s) for i, s in enumerate(cells)):
        return None
    return names[0], details


def inspect_table(table, context):
    """Keep 1-based physical witnesses without original text."""
    if not context:
        return None
    rows = [[compact(s) for s in line] for line in table]
    for h, header in enumerate(rows):
        result = fields(header)
        if result is None:
            continue
        name, details = result
        for j in range(h + 1, len(rows)):
            row = rows[j]
            if fields(row):
                break
            if name >= len(row) or row[name] in EMPTY or TOTAL.match(row[name]):
                continue
            for d in details:
                if d < len(row) and row[d] not in EMPTY:
                    return {"header": h + 1, "row": j + 1, "name": name + 1, "description": d + 1}
    return None


def page_index(doc):
    pages = []
    for i in range(len(doc)):
        page = doc[i]
        try:
            text = page.get_textpage()
            try:
                s = compact(text.get_text_bounded())
            finally:
                text.close()
        finally:
            page.close()
        pages.append(
            {
                "page": i + 1,
                "status": "inspect" if selected(s) else "no_heading" if s else "blank",
                "context": "研发" in s or "在研" in s,
            }
        )
    return pages


def inspect_grids(pages, document):
    seen = set()
    for page in document.pages:
        number = page.page_number
        item = pages[number - 1]
        if item["status"] != "inspect" or number in seen:
            raise ValueError("Unexpected geometry page")
        seen.add(number)
        tables = page.extract_tables()
        item.update(status="grid_miss" if tables else "no_grid", tables=len(tables))
        for index, table in enumerate(tables, 1):
            witness = inspect_table(table, item["context"])
            if witness:
                item.update(status="found", table=index, **witness)
                break
        page.close()
    if any(item["status"] == "inspect" for item in pages):
        raise ValueError("Missing geometry pages")


def read(raw, total):
    import pdfplumber
    import pypdfium2

    pdf = pypdfium2.PdfDocument(raw)
    try:
        if total != len(pdf):
            raise ValueError("Page counts differ")
        pages = page_index(pdf)
    finally:
        pdf.close()
    inspect = [item["page"] for item in pages if item["status"] == "inspect"]
    if inspect:
        with pdfplumber.open(io.BytesIO(raw), pages=inspect) as pdf:
            inspect_grids(pages, pdf)
    return pages


if __name__ == "__main__":
    print(json.dumps(read(sys.stdin.buffer.read(), int(sys.argv[1])), sort_keys=True))
