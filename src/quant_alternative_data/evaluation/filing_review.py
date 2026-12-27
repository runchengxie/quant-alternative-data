"""Explain gaps in a pre-screened annual filing list from verified local indexes.

The review records evidence and disagreements. It never selects a file for collection.
"""
import argparse
from collections import defaultdict
import csv
from datetime import date, datetime
from hashlib import sha256
import io
import json
from pathlib import Path
import re

from ..collection import cn_collect as ci
from ..collection.fy25_gaps import pages_for
from ..processing.cn_versions import classify_pages, title_hint
from ..processing.cninfo_index import parse
from ..research.cn_rd.holdout import frozen_sample, load_protocol


def read_scope(scope, expected, dates):
    raw = scope.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError("Unapproved scope")
    rows = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    if rows.fieldnames != ["code", "year"]:
        raise ValueError("Invalid scope header")
    result = {}
    for row in rows:
        if (None in row or not re.fullmatch(r"[0-9]{6}", row["code"] or "")
                or not re.fullmatch(r"20[0-9]{2}", row["year"] or "")):
            raise ValueError("Invalid scope key")
        key = row["code"], int(row["year"])
        if key in result:
            raise ValueError("Repeated scope key")
        result[key] = {"actual": set(), "ann": set()}
    if not result:
        raise ValueError("Empty scope")
    if dates:
        with dates.open(encoding="utf-8", newline="") as stream:
            rows = csv.DictReader(stream)
            if rows.fieldnames not in (["code", "year", "actual"], ["code", "year", "ann", "actual"]):
                raise ValueError("Invalid date header")
            for row in rows:
                if (None in row or None in row.values() or not re.fullmatch(r"20[0-9]{2}", row["year"])
                        or not (row["actual"] or row.get("ann"))):
                    raise ValueError("Invalid date record")
                key = row["code"], int(row["year"])
                if key not in result:
                    raise ValueError("Unexpected date key")
                for field in ("ann", "actual"):
                    if day := row.get(field):
                        if not re.fullmatch(r"[0-9]{8}", day):
                            raise ValueError("Invalid date value")
                        date.fromisoformat(day)
                        result[key][field].add(day)
    return result


def title_role(title, year, short_name=None):
    hint, role = title_hint(title, short_name)
    return role if hint in (None, year) else "other"


def snapshot(folder, code, index, excluded):
    if not (folder / "complete.json").exists():
        return None
    if folder.resolve() != folder or (folder / "complete.json").is_symlink():
        raise ValueError("Linked index")
    raw = ci.read(folder / "request.json")
    request = json.loads(raw)
    start, end = map(date.fromisoformat, request["form"]["seDate"].split("~"))
    org = request["form"]["stock"].split(",")[-1]
    form = ci.build_form(code, org, start, end)
    if raw != ci.encode(dict(url=ci.URL, form=form)):
        raise ValueError("Unexpected index request")
    done = (folder / "complete.json").read_bytes()
    receipt = json.loads(done)
    if datetime.fromisoformat(receipt["completed_at"]).utcoffset() is None:
        raise ValueError("Missing receipt offset")
    # A return under a different code is a lead only. Do not expand the screened
    # scope or read that response body, even when the name looks familiar.
    if excluded.intersection(receipt["security_codes"]):
        raise ValueError("Excluded code in receipt")
    mixed = bool(set(receipt["security_codes"]) - {code})
    pages = [] if mixed else pages_for(folder, form, excluded)
    if not mixed and done != (folder / "complete.json").read_bytes():
        raise ValueError("Receipt changed during review")
    evidence = dict(source=index, hash=sha256(done).hexdigest(), org=org, window=form["seDate"],
                    pages_verified=not mixed,
                    completed=receipt["completed_at"], total=receipt["total"],
                    codes=receipt["security_codes"])
    return start.year, end.year, evidence, pages


def summarize(records):
    if any(t["cancelled"] for t in records):
        return "cancelled"
    if any(t["role"] == "undated" for t in records):
        return "undated" if len(records) == 1 else "multiple"
    if len(records) == 1:
        if records[0]["marked"]:
            return "marked_only"
        return "one_title" if records[0]["kind"] == "clean" else "nonstandard"
    if (not records[0]["marked"] and all(t["marked"] for t in records[1:])
            and records[0]["day"] < records[1]["day"]):
        return "marked_sequence"
    return "multiple"


def agreement(days, dates):
    if not dates:
        return "no_dates"
    if not days:
        return "no_dated_title"
    if days == dates:
        return "same_dates"
    return "overlap" if days & dates else "different_dates"


def inspect(code, year, snapshots, dates):
    """Compare calendar days in China. A day alone cannot establish a release time."""
    relevant = [s for s in snapshots if s[0] <= year + 1 <= s[1]]
    receipts = [s[2] for s in relevant]
    titles, summaries, known = {}, set(), {}
    state = None
    problems = set()
    if not relevant:
        state = "outside_window" if snapshots else "no_index"
    elif any(set(r["codes"]) - {code} for r in receipts):
        state = "other_code"
    elif len({r["org"] for r in receipts}) > 1:
        state = "issuer_check"
    else:
        for _, _, receipt, pages in relevant:
            kinds = {v["announcement_id"]: v["kind"] for g in classify_pages(pages)
                     if g["fiscal_year"] == year for v in g["versions"]}
            for page in pages:
                meta = {str(a["announcementId"]): a for a in page["announcements"] or []}
                for row in parse(page):
                    number = row["announcement_id"]
                    source = meta[number]
                    if known.setdefault(number, row) != row:
                        raise ValueError("Conflicting announcement across receipts")
                    role = title_role(row["title"], year, source.get("secName"))
                    if role == "summary":
                        summaries.add(number)
                    if role in ("other", "summary"):
                        continue
                    day = datetime.fromtimestamp(row["announcement_time_ms"] / 1000, ci.CHINA).date()
                    if role == "undated" and day.year != year + 1:
                        continue
                    if source.get("orgId") != receipt["org"]:
                        problems.add("issuer_check")
                    if (day.year <= year or row["adjunct_path"].lower() !=
                            f"finalpage/{day.isoformat()}/{number}.pdf"):
                        problems.add("attachment_check")
                    candidate = dict(id=number, day=day.strftime("%Y%m%d"), title=row["title"],
                                     role=role, kind=kinds.get(number), marked=bool(row["revision_hint"]),
                                     cancelled="取消" in row["title"])
                    if titles.setdefault(number, candidate) != candidate:
                        raise ValueError("Conflicting title classification")
    ordered = sorted(titles.values(), key=lambda t: (t["day"], int(t["id"])))
    flags = [flag for flag in ("issuer_check", "attachment_check") if flag in problems]
    if flags:
        state = flags[0]
    if not state:
        if ordered:
            state = summarize(ordered)
        elif summaries:
            state = "summary_only"
        elif any(r["total"] for r in receipts):
            state = "other_year"
        else:
            state = "empty"
    days = {t["day"] for t in ordered if t["role"] == "year"}
    return dict(code=code, year=year, state=state, flags=flags,
                date_check=agreement(days, dates["actual"]), dates=sorted(dates["actual"]),
                ann_check=agreement(days, dates["ann"]), ann_dates=sorted(dates["ann"]),
                receipts=receipts, titles=ordered, summaries=sorted(summaries))


def check(scope, expected, indexes, dates=None):
    keys = read_scope(scope, expected, dates)
    excluded = set(frozen_sample(load_protocol()))
    if any(code in excluded for code, _ in keys):
        raise ValueError("Excluded code in scope")
    if (not indexes or len(set(indexes)) != len(indexes)
            or any(p.resolve() != p or not p.is_dir() for p in indexes)):
        raise ValueError("Use distinct canonical index roots")
    years = defaultdict(list)
    for code, year in keys:
        years[code].append(year)
    for code in sorted(years):
        snapshots = [s for n, path in enumerate(indexes)
                     if (s := snapshot(path / code, code, n, excluded))]
        for year in sorted(years[code]):
            yield inspect(code, year, snapshots, keys[code, year])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=Path)
    parser.add_argument("indexes", type=Path, nargs="+")
    parser.add_argument("--scope-sha256", required=True)
    parser.add_argument("--dates", type=Path)
    args = parser.parse_args()
    for result in check(args.scope, args.scope_sha256, args.indexes, args.dates):
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
