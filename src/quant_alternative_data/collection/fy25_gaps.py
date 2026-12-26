"""Audit completed CNINFO receipts and identify missing FY2025 originals offline."""
import argparse
from collections import Counter
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

from . import cn_collect as ci, cn_pdf
from ..processing.cn_versions import classify_pages, review_codes
from ..research.cn_rd.holdout import frozen_sample, load_protocol


def pages_for(folder, form, excluded):
    if folder.resolve() != folder:
        raise ValueError("Unexpected index link")
    if ci.read(folder/"request.json") != ci.encode(dict(url=ci.URL, form=form)):
        raise ValueError("Wrong query")
    receipt = json.loads((folder/"complete.json").read_bytes())
    pages, hashes, codes, seen = [], {}, set(), set()
    total = None
    while total is None or len(pages) * ci.PAGE_SIZE < total:
        n = len(pages) + 1
        name = f"page-{n:04d}.json"
        raw = ci.read(folder/name)
        if raw is None:
            raise ValueError("Missing page")
        hashes[name] = sha256(raw).hexdigest()
        total, ids, returned = ci.check_page(raw, n, form, total, seen)
        if excluded.intersection(returned):
            raise ValueError("Excluded code in response")
        seen.update(ids)
        codes.update(returned)
        pages.append(json.loads(raw))
    if (receipt["total"] != total or receipt["pages"] != hashes
            or receipt["security_codes"] != sorted(codes)
            or set(hashes) != {p.name for p in folder.glob("page-*")}):
        raise ValueError("Receipt mismatch")
    return pages


def assess(job, pages, held, ids):
    code = job["code"]
    state, codes = review_codes(pages, code, job["org"], 2025)
    result = dict(code=code, year="2025", status=state, codes=codes)
    if state != "exact":
        return result
    group, = [g for g in classify_pages(pages) if g["fiscal_year"] == 2025]
    versions = group["versions"]
    original = group["original_candidate"]
    result.update(versions=versions)
    if any(v["cancelled"] for v in versions):
        result["status"] = "cancelled"
    elif not original:
        result["status"] = group["candidate_reason"]
    elif (code, "2025") in held:
        result["status"] = "held" if original in held[code, "2025"] else "held_other_version"
    elif original in ids:
        result["status"] = "id_conflict"
    else:
        v = next(v for v in versions if v["announcement_id"] == original)
        match = cn_pdf.PATH.fullmatch(v["adjunct_path"])
        if not match or match[2] != original or date.fromisoformat(match[1]).year != 2026:
            result["status"] = "check_path"
        else:
            result.update(status="missing_original", announcement_id=original,
                          adjunct_path=v["adjunct_path"])
    return result


def audit(jobs, folder, registry, partial=False):
    excluded = set(frozen_sample(load_protocol()))
    held, ids = {}, set()
    for row in registry:
        if row["code"] in excluded:
            raise ValueError("Excluded registry code")
        number = Path(row["url"]).stem
        held.setdefault((row["code"], row["year"]), set()).add(number)
        ids.add(number)
    if len({j["code"] for j in jobs}) != len(jobs) or len({j["org"] for j in jobs}) != len(jobs):
        raise ValueError("Repeated plan code or organization")
    results = []
    for j in jobs:
        if j["code"] in excluded:
            raise ValueError("Excluded plan code")
        if not j["fy25"]:
            continue
        form = ci.build_form(j["code"], j["org"], date.fromisoformat(j["start"]), date(2026, 12, 24))
        path = folder.resolve()/j["code"]
        if partial and not (path/"complete.json").is_file():
            results.append(dict(code=j["code"], year="2025", status="pending"))
            continue
        results.append(assess(j, pages_for(path, form, excluded), held, ids))
    numbers = Counter(r["announcement_id"] for r in results if r["status"] == "missing_original")
    for r in results:
        if r["status"] == "missing_original" and numbers[r["announcement_id"]] > 1:
            r["status"] = "id_conflict"
    return results


def combined_registry(registry, supplements=()):
    """Include separately archived FY2025 filings without changing the base snapshot."""
    with registry.open(newline="") as f:
        yield from csv.DictReader(f)
    excluded = set(frozen_sample(load_protocol()))
    for manifest in supplements:
        with manifest.open(newline="") as f:
            for row in csv.DictReader(f):
                code = row["code"]
                if code in excluded or len(code) != 6 or not code.isascii() or not code.isdigit():
                    raise ValueError("Invalid or excluded supplementary code")
                prefix = "https://static.cninfo.com.cn/"
                url = row["url"]
                match = cn_pdf.PATH.fullmatch(url.removeprefix(prefix))
                path = Path(row["path"])
                if (row["year"] != "2025" or not url.startswith(prefix) or not match
                        or date.fromisoformat(match[1]).year != 2026
                        or not path.is_absolute() or path.resolve() != path
                        or path.stem != match[2] or path.suffix.lower() != ".pdf"
                        or not path.is_file()):
                    raise ValueError("Invalid supplementary original")
                with path.open("rb") as pdf:
                    digest = sha256()
                    for chunk in iter(lambda: pdf.read(1024 * 1024), b""):
                        digest.update(chunk)
                if digest.hexdigest() != row["sha256"]:
                    raise ValueError("Supplementary hash mismatch")
                yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "index", "registry"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--partial", action="store_true", help="Mark unfinished queries pending")
    parser.add_argument("--supplement", action="append", type=Path, default=[],
                        help="Additional trusted FY2025 registry CSV with absolute PDF paths")
    args = parser.parse_args()
    jobs = json.loads(args.plan.read_bytes())["jobs"]
    rows = audit(jobs, args.index, combined_registry(args.registry, args.supplement), args.partial)
    print(json.dumps(dict(counts=Counter(r["status"] for r in rows), rows=rows), ensure_ascii=False))


if __name__ == "__main__":
    main()
