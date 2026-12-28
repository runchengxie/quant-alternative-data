"""Reconcile the frozen discussion sample with the full December 2026 Java run."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from math import isclose, isfinite
from pathlib import Path
from statistics import median

from .archive_growth import digest, read
from .decade import correlation, ranks
from .discussion_text import check, measure, parse, status
from ..research.cn_rd.holdout import frozen_sample, load_protocol

# These hashes pin the development run. The independently generated section file is checked below.
INPUTS = {
    "checked/layouts.csv": "e0a74376869111ffc2e9e040fd239f413168dea13aa41b9cb0f45fb2665533f4",
    "precheck.csv": "7975a846e8032e20f7a9b62a653853d836c8c1c38ba4195cb684e782060a1e6f",
    "precheck.json": "9f537ce0c09bb86774df2d00307ab66e9695f445a933102239e436fc2276cf7a",
}
ORIGINALS = {
    "a7.jsonl": "7cd322ad1aad5ca3625cc6b3a2411de6aec906d14c5054b98f2d44c383a26274",
    "a7-v2.jsonl": "c8f44bf3507bc9ded687bb89f0a5b3b2adfaea38ed6496c17b559cf944e77dec",
}
BOUNDS = ("status", "kind", "start_page", "end_heading_page", "characters", "han", "trigrams")
PAIRED = ("shared", "union", "distance", "masked_distance")
YEARS = range(2020, 2026)


def frozen(run, old):
    for folder, expected in ((run, INPUTS), (old, ORIGINALS)):
        for name, wanted in expected.items():
            path = folder / name
            if path.resolve(strict=True) != path or digest(path) != wanted:
                raise ValueError("Wrong development snapshot")


def pairs(rows, pilot_count=125, sample_size=30):
    keyed = defaultdict(list)
    for r in rows:
        keyed[r["code"], int(r["year"])].append(r["sha256"])

    def draw(year, prefix, n, omit):
        pool = [code for (code, y), v in keyed.items() if y == year and code not in omit
                and len(v) == 1 and len(keyed.get((code, y-1), ())) == 1]
        return sorted(pool, key=lambda c: (sha256((prefix+c).encode()).digest(), c))[:n]

    pilot = draw(2024, "a7-20261227-", pilot_count, set())
    sample = []
    for year in YEARS:
        codes = draw(year, f"a7-check-v1-{year}-", sample_size, set(pilot))
        for index, code in enumerate(codes, 1):
            sample.append(dict(code=code, year=str(year), rank=str(index),
                               prior=keyed[code, year-1][0], current=keyed[code, year][0]))
    return pilot, sample


def prior_versions(folder, pilot, by_key):
    """Check already comparable pairs before allowing a new parser to replace a gap."""
    previous = {}
    counts = Counter()
    for filename in ORIGINALS:
        for line in (folder / filename).read_text(encoding="utf8").splitlines():
            pair = json.loads(line)
            code = pair["code"]
            if code in previous and previous[code]["distance"] is not None:
                raise ValueError("Previously matched pair replaced")
            previous[code] = pair
    if set(pilot) != set(previous):
        raise ValueError("Previously reviewed codes changed")
    for i, code in enumerate(pilot):
        old = previous[code]
        new = by_key[code, "2024"]
        if old["distance"] is not None:
            for year in ("2023", "2024"):
                ref = old[year]
                expect = dict(start_page=ref["start"], end_heading_page=ref["end"],
                              characters=ref["chars"], sha256=ref["sha256"])
                check(by_key[code, year], expect, expect, i)
            check(new, old, ("distance",), i)
            counts["reproduced"] += 1
        elif new["pair_status"] == "candidate":
            counts["gained"] += 1
        else:
            counts["missing"] += 1
    return counts


def replay(layouts, java, folder, verify_hashes):
    """One pass in date order. Never bridge a missing year or substitute a duplicate."""
    ordered = sorted(layouts, key=lambda d: (d["code"], d["year"], d["id"]))
    versions = Counter((d["code"], int(d["year"])) for d in ordered)
    last = last_sets = None
    checked = compared = 0
    for index, (record, row) in enumerate(zip(ordered, java, strict=True), 1):
        code, y = record["code"], int(record["year"])
        identity = {k: record[k] for k in ("code", "year", "id", "sha256", "layout_sha256")}
        back = versions[code, y-1] == 1 and last and last["code"] == code and int(last["year"]) == y-1
        identity.update(layout_at=record["processed_at"], versions=versions[code, y],
                        prior_id=last["id"] if back else "")
        check(row, identity, identity, index)
        selected = record["sha256"] in verify_hashes
        sets = None
        if selected:
            info, sets = parse(folder, record)
            check(row, info, BOUNDS, index)
            checked += 1
        kind = status(versions, row, last)
        check(row, {"pair_status": kind}, ("pair_status",), index)
        if kind != "candidate":
            check(row, {}, PAIRED, index)
        else:
            shared, union = int(row["shared"]), int(row["union"])
            if (not 0 <= shared <= union or union < 1 or
                    shared + union != int(last["trigrams"]) + int(row["trigrams"])):
                raise ValueError("Bad trigram counts")
            values = {key: float(row[key]) for key in ("distance", "masked_distance")}
            if (not all(isfinite(v) and 0 <= v <= 1 for v in values.values())
                    or not isclose(values["distance"], (union-shared)/union, abs_tol=1e-12, rel_tol=0)):
                raise ValueError("Bad change measure")
            if sets and last_sets:
                common, total, raw = measure(last_sets[0], sets[0])
                masked = measure(last_sets[1], sets[1])[2]
                check(row, dict(shared=common, union=total, distance=raw, masked_distance=masked),
                      PAIRED, index)
                compared += 1
        last, last_sets = row, sets
    if checked != len(verify_hashes):
        raise ValueError("Sample includes an unknown layout")
    return dict(files=checked, comparisons=compared)


def distribution(rows):
    candidates = [r for r in rows if r["pair_status"] == "candidate"]
    raw = [float(r["distance"]) for r in candidates]
    masked = [float(r["masked_distance"]) for r in candidates]
    delta = [r-m for r, m in zip(raw, masked, strict=True)]
    return dict(entries=len(rows), reasons=Counter(r["pair_status"] for r in rows),
                usable=len(raw), characters=median(int(r["characters"]) for r in candidates) if raw else None,
                raw=median(raw) if raw else None, masked=median(masked) if raw else None,
                median_difference=median(delta) if raw else None,
                decreased=sum(d > 0 for d in delta), increased=sum(d < 0 for d in delta),
                rank=correlation(ranks(raw), ranks(masked)))


def summary(run, old, sections, all_files):
    frozen(run, old)
    layouts = read(run / "checked/layouts.csv")
    excluded = set(frozen_sample(load_protocol()))
    if any(r["code"] in excluded for r in layouts):
        raise ValueError("Blind code found in development inventory")
    pilot, sample = pairs(layouts)
    if sample != read(run / "precheck.csv") or len(sample) != 174 or len(pilot) != 125:
        raise ValueError("Selection differs from the advance record")
    if sections.resolve(strict=True) != sections or not sections.is_file():
        raise ValueError("Use the canonical local section output")
    fingerprint = digest(sections)
    java = read(sections)
    chosen = {r[k] for r in sample for k in ("prior", "current")}
    chosen.update(r["sha256"] for r in layouts if all_files or
                  (r["code"] in pilot and r["year"] in ("2023", "2024")))
    coverage = replay(layouts, java, run / "checked", chosen)
    by_key = {(r["code"], r["year"]): r for r in java if r["versions"] == "1"}
    past = prior_versions(old, pilot, by_key)
    audit = [by_key[row["code"], row["year"]] for row in sample]
    pages = [by_key[row["code"], row["year"]] for row in sample if int(row["rank"]) <= 3]

    def annual(rows):
        return {str(y): distribution([r for r in rows if int(r["year"]) == y]) for y in YEARS}

    frozen(run, old)
    if digest(sections) != fingerprint:
        raise ValueError("Java output changed during review")
    return dict(verified=coverage, prior=past, statuses=Counter(r["status"] for r in java),
                sample=distribution(audit), sample_years=annual(audit), page_review=distribution(pages),
                all=distribution(java), annual=annual(java), sections_sha256=fingerprint)


def publish(result):
    """Only the full independent pass can produce a site excerpt. Never expose layouts or item scores."""
    verified, all_rows = result["verified"], result["all"]
    if (verified != {"files": all_rows["entries"], "comparisons": all_rows["usable"]}
            or all_rows["entries"] != 11457 or result["sample"]["entries"] != 174
            or result["page_review"]["entries"] != 18):
        raise ValueError("Verify every report before exporting totals")

    def group(rows):
        counts = rows["reasons"]
        return dict(files=rows["entries"], measured=rows["usable"], changed=counts.get("different_section", 0),
                    failed=counts.get("current_missing", 0) + counts.get("prior_missing", 0),
                    repeated=counts.get("multiple_prior", 0) + counts.get("multiple_current", 0),
                    noPrior=counts.get("no_prior_year", 0),
                    **{k: rows[k] for k in ("raw", "masked", "characters", "decreased", "increased", "rank")})

    def series(item, years):
        return {"total": group(result[item]), "years": {y: group(r) for y, r in result[years].items()}}

    excerpt = {"audit": series("sample", "sample_years"), "archive": series("all", "annual")}
    return "export const comparisons=" + json.dumps(excerpt, indent=2, allow_nan=False) + ";"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Frozen development run with checked layouts and precheck.csv")
    parser.add_argument("old", type=Path, help="Earlier development run with the two pilot files")
    parser.add_argument("sections", type=Path, help="Java cn-mda output for these layouts")
    parser.add_argument("--all-files", action="store_true", help="Also recalculate every other section and pair")
    parser.add_argument("--pages", action="store_true", help="Export only aggregate counts after the full check")
    args = parser.parse_args()
    if args.pages and not args.all_files:
        parser.error("--pages requires --all-files")
    result = summary(args.run.absolute(), args.old.absolute(), args.sections.absolute(), args.all_files)
    print(publish(result) if args.pages else json.dumps(result, allow_nan=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
