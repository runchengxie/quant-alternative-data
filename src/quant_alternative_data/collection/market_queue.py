"""Read a private work queue. Print its offline board or a bounded list of pending IDs."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
from pathlib import Path
import re

LANES = ("cn-pdf", "us-asset", "hk-title", "jp-directory", "jp-source")
STATES = ("checked", "pending", "review", "blocked")
LABELS = {
    "en": (
        "Filing Atlas", "Archive queue", "Snapshot · UTC",
        "Each row has its own unit. Counts describe this queue only. No live connection.",
        ("Checked", "Pending", "Review", "Stopped"),
        (
            ("Mainland China", "Annual PDF gaps", "Check the report version, cover and file receipt."),
            ("United States", "10-K filing records", "Check for one positive USD asset value in the original filing."),
            ("Hong Kong", "Annual title candidates", "Confirm the issuer and version on an authorized source."),
            ("Japan", "Domestic listed entities", "Match the directory entry to a company archive."),
            ("Japan", "Issuer PDF requests", "Review access before resuming a refused source."),
        ),
    ),
    "zh": (
        "Filing Atlas", "年报归档进度", "清单时间 · UTC",
        "每行按自己的单位统计。只显示这次队列，不代表全市场覆盖。页面为离线快照。",
        ("已核对", "待处理", "待复核", "已暂停"),
        (
            ("A 股", "年报缺口（份）", "查原版、封面和文件回执。"),
            ("美股", "10-K 申报记录（条）", "核对当年原报是否只有一个明确的美元资产正值。"),
            ("港股", "年报标题候选（条）", "通过获准使用的来源核对公司和版本。"),
            ("日股", "本土上市主体（家）", "将公开目录里的主体与公司年报库对应。"),
            ("日股", "公司官网原件请求（份）", "如遇拒绝访问，先核实访问条件再决定是否恢复。"),
        ),
    ),
}


def read(source):
    reader = csv.DictReader(source)
    if reader.fieldnames != ["lane", "item", "state"]:
        raise ValueError("Expected lane,item,state")
    jobs = {}
    for row in reader:
        lane, item, state = (row[k] for k in reader.fieldnames)
        if (None in row or lane not in LANES or state not in STATES
                or not re.fullmatch("[A-Za-z0-9][A-Za-z0-9._-]{0,79}", item or "")
                or (lane, item) in jobs):
            raise ValueError(f"Invalid or duplicate entry on line {reader.line_num}")
        jobs[lane, item] = state
    if not jobs:
        raise ValueError("Empty queue")
    return jobs


def pending(jobs, lane, limit):
    if not 1 <= limit <= 200:
        raise ValueError("Limit must be 1–200")
    # An access stop freezes this lane, including entries after the failed request.
    if any(k == lane and v == "blocked" for (k, _), v in jobs.items()):
        raise ValueError("Review the stopped source first")
    return [item for (k, item), v in jobs.items() if k == lane and v == "pending"][:limit]


def render(jobs, timestamp, locale):
    brand, title, stamp, scope, labels, markets = LABELS[locale]
    rows = []
    for lane, (market, unit, action) in zip(LANES, markets, strict=True):
        counts = Counter(v for (k, _), v in jobs.items() if k == lane)
        total = sum(counts.values())
        if not total:
            continue
        bars = "".join(f'<i class="s{i}" style="width:{100*counts[key]/total:.5f}%"></i>'
                       for i, key in enumerate(STATES))
        values = "".join(f'<div><dt><b class="s{i}"></b>{label}</dt><dd>{counts[key]:,}</dd></div>'
                         for i, (key, label) in enumerate(zip(STATES, labels, strict=True)))
        rows.append(f'<section><div><h2>{market}</h2><strong>{total:,}</strong> {unit}'
                    f'<p>{action}</p></div><div><aside aria-hidden="true">{bars}</aside>'
                    f'<dl>{values}</dl></div></section>')
    css = Path(__file__).with_name("queue.css").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="{locale}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · {brand}</title><style>{css}</style>
<main><header><em>{brand}</em><span>{stamp} {timestamp:%Y-%m-%d %H:%M}</span></header>
<h1>{title}</h1><p>{scope}</p>{''.join(rows)}</main></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("queue", type=Path)
    parser.add_argument("--language", choices=LABELS, default="en")
    parser.add_argument("--next", choices=LANES, help="Print pending IDs in original priority order")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()
    try:
        with args.queue.open(encoding="utf-8", newline="") as source:
            jobs = read(source)
        if args.next:
            for item in pending(jobs, args.next, args.limit):
                print(item)
        else:
            stamp = datetime.fromtimestamp(args.queue.stat().st_mtime, timezone.utc)
            print(render(jobs, stamp, args.language))
    except (ValueError, OSError, csv.Error) as e:
        parser.error(str(e))


if __name__ == "__main__":
    main()
