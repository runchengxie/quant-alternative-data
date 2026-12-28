"""Validate the eight named, retrospective examples and print a Pages module to stdout."""
import argparse
import csv
from datetime import date
from itertools import groupby
import json
from urllib.parse import urlsplit

from ..paths import RD_DISCLOSURES
from .rd_markets import features

# Treat symbols as strings. Use the closing date irrespective of the issuer's year label.
ISSUERS = {
    "nintendo": ("JP", "7974", "03-31", "JPY_m", "www.nintendo.co.jp"),
    "capcom": ("JP", "9697", "03-31", "JPY_m", "www.capcom.co.jp"),
    "electron": ("JP", "8035", "03-31", "JPY_m", "www.tel.com"),
    "advantest": ("JP", "6857", "03-31", "JPY_m", "www.advantest.com"),
    "tencent": ("HK", "00700", "12-31", "CNY_m", "www1.hkexnews.hk"),
    "netease": ("HK", "09999", "12-31", "CNY_k", "www1.hkexnews.hk"),
    "xiaomi": ("HK", "01810", "12-31", "CNY_k", "www1.hkexnews.hk"),
    "lenovo": ("HK", "00992", "03-31", "USD_k", "www1.hkexnews.hk"),
}
CHECKED = date(2026, 12, 28)


def number(value, minimum=1):
    if not value.isascii() or not value.isdecimal() or not minimum <= int(value) < 2**53:
        raise ValueError("Expected a non-negative reported integer in the stated unit")
    return int(value)


def record(row, name, year):
    market, ticker, end, unit, host = ISSUERS[name]
    if (row["market"], row["ticker"], row["end"], row["unit"]) != (market, ticker, f"{year}-{end}", unit):
        raise ValueError("Issuer, currency or year-end changed")
    published = date.fromisoformat(row["published"]) if row["published"] else None
    report = number(row["report_year"])
    source = urlsplit(row["url"])
    if not (source.scheme == "https" and source.netloc == host and source.path.endswith(".pdf")
            and not source.fragment and source.query in {"", "link=rss"}
            and not any(c in row["url"] for c in "'\"<>\\\n\r\t ")):
        raise ValueError("Use an issuer report or exchange filing")
    if not year <= report <= CHECKED.year or (published and not date(report, int(end[:2]), 31) < published <= CHECKED):
        raise ValueError("Check later comparatives and publication dates")
    if market == "HK":
        if not published or not source.path.startswith(f"/listedco/listconews/sehk/{published:%Y/%m%d}/"):
            raise ValueError("Exchange posting date does not match the document")
        # In this set the March statements were published in the same calendar year.
        if report != published.year - (end == "12-31"):
            raise ValueError("Wrong closing year for the selected HK filing")
    if name == "capcom":
        basis = "administration" if report <= 2022 else "includingManufacturing"
        if not published:
            raise ValueError("Missing filing date for revised presentation")
    else:
        basis = "expense"
    if row["basis"] != basis:
        raise ValueError("Expense scope changed")
    return dict(end=row["end"], sales=number(row["sales"]), rd=number(row["rd"], 0), basis=basis,
                reportYear=report, published=row["published"] or None, url=row["url"],
                salesPage=number(row["sales_page"]) if row["sales_page"] else None,
                rdPage=number(row["rd_page"]))


def ledger(records, name):
    # Keep both versions for the same fiscal end. Use the later scope only in compatible windows.
    grouped = [(end, list(rows)) for end, rows in groupby(records, key=lambda r: r["end"])]
    if len(grouped) != 8:
        raise ValueError("Keep every year, including the years that cannot be linked")
    result = []
    for year, (_, rows) in enumerate(grouped, 2018):
        revised = name == "capcom" and year == 2022
        if [r["edition"] for r in rows] != (["original", "recast"] if revised else ["reported"]):
            raise ValueError("Unexpected or missing comparative")
        item = record(rows[-1], name, year)
        if revised:
            old = record(rows[0], name, year)
            if (old["sales"] != item["sales"] or old["published"] >= item["published"] or
                    old["basis"] == item["basis"] or old["url"] == item["url"]):
                raise ValueError("The two Capcom filings must reconcile on sales and differ in scope")
            item["previous"] = old
        result.append(item)
    for i, item in enumerate(result):
        item["intensity"] = item["rd"]/item["sales"]
        if i < 2:
            continue
        history = result[i-2:i+1][::-1]
        if len({r["basis"] for r in history}) == 1:
            row = features(name, "case", [(r["sales"], r["rd"]) for r in history], None)
            item.update(stock=row["stock"], own=row["own"])
    return result


def cases(source):
    result = {}
    for name, rows in groupby(source, key=lambda r: r["id"]):
        if name not in ISSUERS or name in result:
            raise ValueError("Use the fixed issuer set in contiguous blocks")
        market, ticker, _, unit, _ = ISSUERS[name]
        result[name] = dict(market=market, ticker=ticker, unit=unit, rows=ledger(rows, name))
    if result.keys() != ISSUERS.keys():
        raise ValueError("Missing issuer")
    return result


def script():
    with RD_DISCLOSURES.open(encoding="utf-8", newline="") as f:
        source = csv.DictReader(f)
        rows = cases(source)
    return panel_script("filings", rows)


def panel_script(variable, rows):
    """One period per line. No computed market rankings or prices in the case file."""
    panels = []
    for name, panel in rows.items():
        observations = panel["rows"]
        header = {k: v for k, v in panel.items() if k != "rows"}
        encoded = ",\n".join("    "+json.dumps(r, allow_nan=False) for r in observations)
        panels.append(f'  "{name}": '+json.dumps(header)[:-1]+', "rows": [\n'+encoded+"\n  ]}")
    return "export const "+variable+" = {\n"+",\n".join(panels)+"\n};\n"


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(script(), end="")


if __name__ == "__main__":
    main()
