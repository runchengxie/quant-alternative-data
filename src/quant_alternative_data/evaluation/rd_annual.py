"""Check dated R&D examples against the retrospective table. No downloads or market rankings."""
import argparse
from collections import Counter
from contextlib import nullcontext
import csv
from datetime import date
import json
from math import isclose
import re
import sys

from ..paths import RD_ANNUAL, RD_DISCLOSURES
from .rd_cases import ISSUERS, cases, number, panel_script
from .rd_markets import features


FIELDS = ("id", "end", "published", "unit", "sales", "rd", "admin", "sales_page", "rd_page", "document")
SCOPES = {"capcom": "investment", "nintendo": "includingManufacturing",
          "electron": "sellingAdministration", "advantest": "sellingAdministration"}


def reference():
    with RD_DISCLOSURES.open(encoding="utf8", newline="") as f:
        return cases(csv.DictReader(f))


def japan(name, year, url):
    # Match both issuer and reporting year. No redirect, query or fragment in these references.
    if name == "advantest":
        issue = year - 1942
        kind = "Financial" if issue < 80 else "Securities"
        suffix = {81: "st", 82: "nd", 83: "rd"}.get(issue, "th")
        path = (f"www.advantest.com/document/ja/investors/ir-library/report/"
                f"IR_{kind}Report_{issue}{suffix}_jp.pdf")
    elif name == "nintendo":
        path = f"www.nintendo.co.jp/ir/pdf/{year}/security_q{year%100}03.pdf"
    elif name == "capcom":
        folder = "full/" if year < 2024 else ""
        path = f"www.capcom.co.jp/ir/data/pdf/yuuka/{year}/{folder}yuuka_{year}_full_01.pdf"
    else:
        if not re.fullmatch(r"https://www\.tel\.co\.jp/ir/library/fs/[a-z0-9]+-att/yuho"
                            + str(year-1963) + r"q4\.pdf", url):
            raise ValueError("Check the Tokyo Electron annual securities report")
        return
    if url != "https://" + path:
        raise ValueError("Check the Japanese annual securities report")


def decompose(prior, current):
    """Attribute the change in R&D / sales in both orders, comparing unrounded numerators."""
    a, b = prior["sales"], prior["rd"]
    c, d = current["sales"], current["rd"]
    total = d*a - b*c
    # Entries are always (budget contribution, sales contribution).
    left = ((d-b)*c, d*(a-c))
    right = ((d-b)*a, b*(a-c))
    if total <= 0:
        reason = "flatOrLower"
    elif min(left[1], right[1])*2 > total:
        reason = "sales"
    elif min(left[0], right[0])*2 > total:
        reason = "budget"
    else:
        reason = "sensitive"

    def points(n):
        return 100*n/(a*c)

    return dict(budgetFirst=list(map(points, left)), salesFirst=list(map(points, right)),
                total=points(total), reason=reason)


def record(raw, name, year, previous):
    market, _, end, unit, _ = ISSUERS[name]
    if (set(raw) != set(FIELDS) or raw["unit"] != unit or raw["end"] != f"{year}-{end}"
            or raw["id"] != name or any(v is None for v in raw.values())):
        raise ValueError("Keep the selected filings in issuer and closing-year order")
    closing = date.fromisoformat(raw["end"])
    posted = date.fromisoformat(raw["published"])
    months = 12*(posted.year-closing.year)+posted.month-closing.month
    if not (0 < months <= 5 and posted.isoformat() == raw["published"]):
        raise ValueError("Expected a dated annual report within five months of closing")
    doc = raw["document"]
    result = dict(end=raw["end"], published=raw["published"], sales=number(raw["sales"]),
                  rd=number(raw["rd"], 0), reportYear=year, basis=SCOPES.get(name, "expense"),
                  salesPage=number(raw["sales_page"]), rdPage=number(raw["rd_page"]))
    if market == "JP":
        japan(name, year, doc)
        result["url"] = doc
    else:
        prefix = "ltn" if posted.year <= 2019 else ""
        suffix = "" if name == "netease" else "_c"
        if not re.fullmatch(prefix + posted.strftime("%Y%m%d") + "[0-9]+" + suffix + r"\.pdf", doc):
            raise ValueError("Check the exchange document number, language and posting date")
        result["document"] = doc

    if name == "capcom" and year <= 2022:
        result["admin"] = number(raw["admin"], 0)
        if result["admin"] > result["rd"]:
            raise ValueError("Administration cannot exceed investment here")
    elif raw["admin"]:
        raise ValueError("Unverified administrative expense")
    if previous:
        # Capcom separately gave both scopes. A later note also shows the broad amount for FY2022.
        if result["sales"] != previous["sales"] or result.get("admin", result["rd"]) != previous.get(
                "previous", previous)["rd"]:
            raise ValueError("Explain the difference from the prior table before publication")
        if "previous" in previous and previous["rd"] != result["rd"]:
            raise ValueError("Check the retrospective note against the original investment figure")
    return result


def review(source, earlier):
    results = {}
    it = iter(source)
    docs = set()
    for name, (market, ticker, _, unit, _) in ISSUERS.items():
        first = {"capcom": 2016, "netease": 2020}.get(name, 2018)
        history = {int(r["end"][:4]): r for r in earlier[name]["rows"]}
        rows = []
        for year in range(first, 2026):
            raw = next(it, None)
            if not raw or raw.get("document") in docs:
                raise ValueError("Missing or repeated original filing")
            docs.add(raw["document"])
            item = record(raw, name, year, history.get(year))
            item["intensity"] = item["rd"]/item["sales"]
            if rows:
                item["change"] = decompose(rows[-1], item)
            rows.append(item)
            if len(rows) >= 3:
                last = rows[-3:][::-1]
                calc = features(name, "case", [(r["sales"], r["rd"]) for r in last], None)
                item.update(stock=calc["stock"], own=calc["own"])
        results[name] = dict(market=market, ticker=ticker, unit=unit, rows=rows)
    if next(it, None) is not None:
        raise ValueError("Unexpected extra disclosure")
    return results


def script(data):
    return panel_script("annualFilings", data)


AUDIT = ("id", "end", "intensity", "stock", "own", "total", "budget_first", "sales_second",
         "budget_second", "sales_first", "reason")


def audit_values(data):
    for issuer, group in data.items():
        for r in group["rows"]:
            change = r.get("change", {})
            yield (issuer, r["end"], r["intensity"], r.get("stock"), r.get("own"), change.get("total"),
                   *change.get("budgetFirst", (None, None)), *change.get("salesFirst", (None, None)),
                   change.get("reason"))


def verify(data, source):
    reader = csv.reader(source, strict=True)
    if tuple(next(reader, ())) != AUDIT:
        raise ValueError("Unexpected annual audit header")
    count = 0
    for expected in audit_values(data):
        row = next(reader, [])
        if len(row) != len(AUDIT):
            raise ValueError("Incomplete annual audit")
        for key, want, raw in zip(AUDIT, expected, row):
            if want is None:
                match = not raw
            elif isinstance(want, str):
                match = want == raw
            else:
                match = isclose(want, float(raw), rel_tol=0, abs_tol=1e-12)
            if not match:
                raise ValueError(f"Check {expected[0]} {expected[1]} {key}")
        count += 1
    if next(reader, None) is not None:
        raise ValueError("Extra annual audit row")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", metavar="AUDIT.csv",
                      help="Compare the independent Java table. Use - for stdin.")
    mode.add_argument("--summary", action="store_true", help="Show the counts separately for each company")
    args = parser.parse_args()
    with RD_ANNUAL.open(encoding="utf8", newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != FIELDS:
            parser.error("Unexpected annual disclosure header")
        data = review(reader, reference())
    if args.verify:
        try:
            audit = nullcontext(sys.stdin) if args.verify == "-" else open(args.verify, encoding="utf8", newline="")
            with audit as source:
                print("Verified annual records:", verify(data, source))
        except (OSError, ValueError, csv.Error) as error:
            parser.error(str(error))
    elif args.summary:
        totals = {key: Counter(r["change"]["reason"] for r in p["rows"][1:]) for key, p in data.items()}
        print(json.dumps(totals, indent=2))
    else:
        print(script(data), end="")


if __name__ == "__main__":
    main()
