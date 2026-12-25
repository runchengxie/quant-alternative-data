"""Offline adapter. Run inside the sandbox with one candidate checkout on PYTHONPATH."""
import gc
import json
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time


def lines(cells):
    """Group Docling fragments by baseline before applying the unchanged rules."""
    groups = []
    for cell in sorted(cells, key=lambda c: -c.rect.r_y0):
        if not groups or abs(groups[-1][0].rect.r_y0 - cell.rect.r_y0) > 2:
            groups.append([])
        groups[-1].append(cell)
    return "\n".join(" ".join(c.text for c in sorted(group, key=lambda c: c.rect.r_x0))
                     for group in groups)


def parse(tool, path, year):
    if tool in {"moqian", "statements"}:
        from dashboard.session import build_filing
        from metrics import pages_from_rows
        doc = build_filing(path, str(year))
        pages = pages_from_rows(doc.rows)
        if tool == "statements":
            values = {}
            for statement, field in (("income", "net_profit"), ("income", "rd_expenses"),
                                     ("balance", "total_assets"), ("balance", "total_liabilities"),
                                     ("cashflow", "ocf_net")):
                value = doc.values.get(statement, {}).get(field, {}).get("current")
                values[field] = dict(value=value, page=pages.get((statement, field)))
            return values, None, None, "statements"
        income = doc.values.get("income", {})
        field = "revenue" if "revenue" in income else "revenue_total"
        values = income.get(field, {})
        return values.get("current"), values.get("previous"), pages.get(("income", field)), field
    if tool == "ashare":
        from pdf_parser import parse_pdf
        values = parse_pdf(path).get("revenue") or []
        return *(values + [None, None])[:2], None, "revenue"
    from local_rules import revenue
    if tool == "docling":
        from docling_parse.pdf_parser import DoclingPdfParser
        doc = DoclingPdfParser().load(path)
        try:
            pages = []
            for n in range(1, min(20, doc.number_of_pages())+1):
                cells = doc.get_page(n).textline_cells
                pages.append(lines(cells))
            text = "\f".join(pages)
        finally:
            doc.unload()
    elif tool == "local":
        text = subprocess.check_output(["pdftotext", "-layout", "-l", "20", "-enc", "UTF-8", path, "-"]).decode()
    else:
        raise ValueError(tool)
    item = revenue(text, year) or {}
    return item.get("revenue"), item.get("prior"), item.get("page"), "revenue"


def expire(*_):
    raise TimeoutError


if __name__ == "__main__":
    signal.signal(signal.SIGALRM, expire)
    while header := sys.stdin.buffer.readline():
        year, size = map(int, header.split())
        path = "/tmp/input.pdf"
        Path(path).write_bytes(sys.stdin.buffer.read(size))
        started = time.monotonic()
        signal.alarm(60)
        try:
            value, prior, page, field = parse(sys.argv[1], path, year)
            row = dict(value=value, prior=prior, page=page, field=field)
        except Exception as error:
            row = dict(error=type(error).__name__)
            print(repr(error)[:200], file=sys.stderr)
        finally:
            signal.alarm(0)
        row.update(seconds=round(time.monotonic()-started, 4),
                   rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                   child_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        print(json.dumps(row, default=str), flush=True)
        gc.collect()
