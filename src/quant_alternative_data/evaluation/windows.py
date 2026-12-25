"""Check completed CNINFO index receipts offline and simulate annual coverage."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from ..collection.cn_collect import check_page, PAGE_SIZE, URL
from ..processing.cn_versions import classify_pages, review_codes
from ..research.cn_rd.holdout import frozen_sample, load_protocol
from .research_panel import read


def receipt(folder, excluded):
    code = folder.name
    if code in excluded or not re.fullmatch(r"[0-9]{6}", code):
        raise ValueError("Unexpected query code")
    request = json.loads((folder / "request.json").read_bytes())
    form = request["form"]
    stock, org = form["stock"].split(",")
    if request["url"] != URL or stock != code or not org:
        raise ValueError("Conflicting query identity")
    record = json.loads((folder / "complete.json").read_bytes())
    if excluded.intersection(record["security_codes"]):
        raise ValueError("Excluded code in receipt")
    total, ids, codes, pages, hashes = None, set(), set(), [], {}
    while total is None or len(pages) * PAGE_SIZE < total:
        n = len(pages) + 1
        path = folder / f"page-{n:04d}.json"
        data = path.read_bytes()
        hashes[path.name] = sha256(data).hexdigest()
        total, seen, found = check_page(data, n, form, total, ids)
        ids.update(seen)
        codes.update(found)
        pages.append(json.loads(data))
    if (hashes != record["pages"] or sorted(codes) != record["security_codes"]
            or total != record["total"] or set(hashes) != {p.name for p in folder.glob("page-*")}):
        raise ValueError("Receipt mismatch")
    return pages, code, org


def candidate(pages, code, org, year):
    state, _ = review_codes(pages, code, org, year)
    if state != "exact":
        return state, None
    group = next(g for g in classify_pages(pages) if g["fiscal_year"] == year)
    if len(group["versions"]) != 1 or not group["original_candidate"]:
        return "needs_review", None
    return "single", group["original_candidate"]


def windows(keys):
    codes = {code for code, _ in keys}
    return {end: sum(all((code, y) in keys for y in range(end-4, end+1)) for code in codes)
            for end in (2024, 2025)}


def completed(path):
    moment = datetime.fromisoformat(json.loads(path.read_bytes())["completed_at"])
    if moment.utcoffset() is None:
        raise ValueError("Receipt requires timezone")
    return moment, path.parent.name


def swap(have, candidates, combined, locked):
    """Simulate replacing only unlocked entries outside both complete windows."""
    if not 0 <= locked <= len(candidates):
        raise ValueError("Invalid locked queue prefix")
    keys = [(r["code"], int(r["year"])) for r in candidates]
    if len(set(keys)) != len(keys):
        raise ValueError("Repeated code-year in single-version queue")
    planned = have | set(keys)
    full = planned | combined.keys()
    protected, bundles = set(), []
    for code in sorted({code for code, _ in full}):
        for end in (2024, 2025):
            group = {(code, y) for y in range(end-4, end+1)}
            if group <= planned:
                protected.update(group)
            elif end == 2025 and group <= full:
                protected.update(group & planned)
                bundles.append(sorted(group - planned))
    removable = [k for k in reversed(keys[locked:]) if k not in protected and k not in have]
    remaining = Counter(c for c, _ in planned)
    safe = []
    for key in removable:
        if remaining[key[0]] > 1:
            safe.append(key)
            remaining[key[0]] -= 1
    removable = safe
    added = []
    for bundle in sorted(bundles, key=lambda b: (len(b), b)):
        if len(added) + len(bundle) > len(removable):
            break
        added.extend(bundle)
    result = (planned - set(removable[:len(added)])) | set(added)
    return dict(locked=locked, replacements=len(added), coverage=windows(result),
                codes_before=len({c for c, _ in planned}), codes_after=len({c for c, _ in result}))


def audit(index, registry, pool, limit, locked):
    excluded = set(frozen_sample(load_protocol()))
    paths = sorted(index.glob("*/complete.json"), key=completed)
    if limit < 1 or len(paths) < limit:
        raise ValueError("Need the requested number of complete receipts")
    have = {(r["code"], int(r["year"])) for r in read(registry)}
    if any(c in excluded for c, _ in have):
        raise ValueError("Excluded registry code")
    states, additions, history = Counter(), {}, {}
    for path in paths[:limit]:
        source = receipt(path.parent, excluded)
        status, number = candidate(*source, 2025)
        states[status] += 1
        if number:
            additions[path.parent.name, 2025] = number
            for y in range(2021, 2025):
                _, prior = candidate(*source, y)
                if prior:
                    history[path.parent.name, y] = prior
    combined = additions | history
    if len(set(combined.values())) != len(combined):
        raise ValueError("Shared announcement needs identity review")
    candidates = json.loads(pool.read_bytes())
    queue = {(r["code"], int(r["year"])) for r in candidates[:9000]}
    if any(c in excluded for c, _ in queue):
        raise ValueError("Excluded queue code")
    planned = have | queue
    gaps = Counter(sum((code, y) not in planned for y in range(2021, 2025))
                   for code, _ in additions.keys() - planned)
    full = planned | combined.keys()
    return dict(simulation=swap(have, candidates[:9000], combined, locked),
                with_prior_candidates=windows(full), prior_candidates=len(history.keys()-planned),
                missing_prior_years=dict(sorted(gaps.items())), receipts=limit, statuses=dict(states), new_keys=len(additions.keys()-planned),
                original=windows(have), planned=windows(planned),
                with_index_candidates=windows(planned | additions.keys()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("index", "registry", "pool"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--limit", required=True, type=int)
    parser.add_argument("--locked", type=int, required=True)
    print(json.dumps(audit(**vars(parser.parse_args()))))
