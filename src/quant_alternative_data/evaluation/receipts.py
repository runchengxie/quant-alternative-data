"""Extract retrospective revenue candidates from verified local annual reports."""
import argparse
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

from ..research.cn_rd.holdout import frozen_sample, load_protocol
from .research_panel import read

MONEY = r"-?(?:[1-9]\d{0,2}(?:,\d{3})+|\d+)\.\d{2}"
ROW = re.compile(rf"^营业收入(?:[（(](元|千元|万元)[)）])?\s+({MONEY})\s+({MONEY})"
                 rf"\s+(-?\d+(?:,\d{{3}})*\.\d{{2}})\s*(%|％)?(?:\s|$)")
SCALE = {"元": 1, "千元": 1000, "万元": 10000}


def revenue(text, year):
    hits = []
    for page, body in enumerate(text.split("\f"), 1):
        for match in re.finditer(r"(?m)^[ \t]*营业收入[^\n]*", body):
            before = re.sub(r"\s+", "", body[:match.start()]).rsplit("主要会计数据", 1)
            if len(before) != 2:
                continue
            header = before[1]
            context = before[0][-65:] + "主要会计数据" + header
            if not re.search(rf"{year}年{year-1}年", header) or "调整前" in header:
                continue
            row = ROW.match(match.group().strip())
            if not row:
                continue
            if not row[5] and not re.search(r"同期增减[（(][%％][)）]", header):
                continue
            units = set(re.findall(r"单位[：:](?:人民币)?(万元|千元|元)", context))
            if row[1]:
                units.add(row[1])
            if len(units) != 1 or any(v in context for v in ("美元", "港元", "欧元")):
                continue
            scale = SCALE[units.pop()]
            current, prior, rate = [Decimal(v.replace(",", "")) for v in row.groups()[1:4]]
            if prior <= 0:
                continue
            calc = ((current / prior - 1) * 100).quantize(Decimal(".01"), rounding=ROUND_HALF_UP)
            if calc == rate:
                hits.append(dict(page=page, revenue=str(current * scale), prior=str(prior * scale),
                                 growth_pct=str(rate), currency="CNY"))
    return hits[0] if len(hits) == 1 else None


def process(rows, root):
    excluded = set(frozen_sample(load_protocol()))
    keys = Counter((r["code"], r["year"]) for r in rows)
    if any(c in excluded for c, _ in keys) or len({r["sha256"] for r in rows}) != len(rows):
        raise ValueError("Excluded code or repeated hash")
    for row in rows:
        item = {k: row[k] for k in ("code", "year", "url", "sha256")}
        if keys[row["code"], row["year"]] != 1:
            yield dict(item, status="multiple_files")
            continue
        path = (root / row["path"]).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("Invalid archive path")
        raw = path.read_bytes()
        if sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Changed original")
        try:
            result = subprocess.run(["pdftotext", "-layout", "-l", "20", "-enc", "UTF-8", "-", "-"],
                                    input=raw, capture_output=True, check=True, timeout=45)
            found = revenue(result.stdout.decode(), int(row["year"]))
        except (subprocess.SubprocessError, UnicodeError):
            yield dict(item, status="text_error")
            continue
        if found:
            yield dict(item, **found, source=row["url"]+"#page="+str(found["page"]), status="candidate")
        else:
            yield dict(item, status="needs_review")


def answer(rows, question):
    """Return cited yearly values. Never bridge a gap or a restatement."""
    match = re.fullmatch(
        r"(?:请问)?([0-9]{6})(?:在)?(20[0-9]{2})年?(?:[-至到](20[0-9]{2})年?)?"
        r"(?:的)?(营业收入|营收)(增速|同比增长率|增长了多少|变化|如何变化|是多少|分别是多少)?[？?]?",
        re.sub(r"\s+", "", question))
    if not match:
        return dict(status="unsupported_question")
    code, first, last, _, intent = match.groups()
    start, end = int(first), int(last or first)
    if not 0 <= end - start < 5:
        return dict(status="unsupported_window")
    if code in set(frozen_sample(load_protocol())):
        return dict(status="insufficient_evidence")
    by_year = {}
    for r in rows:
        if r["code"] == code:
            year = int(r["year"])
            by_year[year] = r if year not in by_year else None
    series = []
    for year in range(start, end+1):
        item = by_year.get(year)
        if not item or item["status"] != "candidate":
            series.append(dict(year=year, status="insufficient_evidence"))
            continue
        previous = by_year.get(year-1)
        conflict = (previous and previous["status"] == "candidate"
                    and Decimal(previous["revenue"]) != Decimal(item["prior"]))
        entry = dict(year=year, revenue=item["revenue"], growth_pct=item["growth_pct"],
                     source=item["source"], sha256=item["sha256"], status="candidate")
        if conflict:
            entry.update(status="prior_conflict", growth_pct=None, prior_source=previous["source"])
        series.append(entry)
    count = sum("source" in r for r in series)
    result = dict(code=code, years=series, currency="CNY", retrospective=True,
                  status="unreviewed" if count else "insufficient_evidence")
    if count == len(series) and all(r["status"] == "candidate" for r in series):
        if start < end:
            old = Decimal(series[0]["revenue"])
            delta = Decimal(series[-1]["revenue"]) - old
            result["change_cny"] = str(delta)
            if old > 0:
                result["change_pct"] = str((100 * delta / old).quantize(Decimal(".01"), rounding=ROUND_HALF_UP))
    if intent in ("增长了多少", "变化", "如何变化") and start == end and count:
        result["change_pct"] = series[0]["growth_pct"]
    return result


def summarize(rows, profiles):
    """Cross-check adjacent years and independent parser output on common IDs."""
    known = {}
    for p in profiles:
        if p["result"] == "parsed" and p["unit"] == "元":
            if p["id"] in known:
                raise ValueError("Repeated profile")
            known[p["id"]] = p
    counts = Counter()
    candidates = {}
    common = same = 0
    for r in rows:
        counts[r["status"]] += 1
        if r["status"] != "candidate":
            continue
        key = r["code"], int(r["year"])
        if key in candidates:
            raise ValueError("Repeated candidate")
        candidates[key] = r
        p = known.get(Path(r["url"]).stem)
        if p:
            if (p["code"], int(p["year"])) != key:
                raise ValueError("Conflicting identity")
            common += 1
            same += int(Decimal(p["revenue"]) == Decimal(r["revenue"])
                        and Decimal(p["previous_revenue"]) == Decimal(r["prior"])
                        and int(p["page"]) == r["page"])
    pairs = conflicts = 0
    for (code, y), r in candidates.items():
        prior = candidates.get((code, y-1))
        if prior:
            pairs += 1
            conflicts += int(Decimal(prior["revenue"]) != Decimal(r["prior"]))
    return dict(statuses=dict(counts), codes=len({c for c, _ in candidates}), pairs=pairs,
                prior_conflicts=conflicts, shared_profiles=common, same_page_and_amounts=same)


def query():
    parser = argparse.ArgumentParser(description=answer.__doc__)
    parser.add_argument("index", type=Path)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("question", nargs="?")
    options.add_argument("--summary", action="store_true")
    parser.add_argument("--finance", type=Path)
    args = parser.parse_args()
    with args.index.open(encoding="utf-8") as source:
        rows = (json.loads(line) for line in source)
        if args.finance and not args.summary:
            parser.error("--finance requires --summary")
        result = summarize(rows, read(args.finance) if args.finance else []) if args.summary else answer(rows, args.question)
        print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    for item in process(read(args.registry), args.root):
        print(json.dumps(item), flush=True)
