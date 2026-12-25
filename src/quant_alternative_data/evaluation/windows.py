"""Check completed CNINFO index receipts offline and simulate annual coverage."""
import argparse
from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from ..collection.cn_collect import check_page, PAGE_SIZE, URL
from ..processing.cninfo_index import parse
from ..collection.cn_pdf import PATH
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


def swap(have, candidates, combined, locked, edits=None):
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
    if edits is not None:
        edits.extend(zip(removable[:len(added)], added, strict=True))
    result = (planned - set(removable[:len(added)])) | set(added)
    return dict(locked=locked, replacements=len(added), coverage=windows(result),
                codes_before=len({c for c, _ in planned}), codes_after=len({c for c, _ in result}))


def reorder(candidates, edits, records, locked, baseline_ids, excluded):
    """Return a proposal, keeping displaced records as reserves after the budget."""
    replaced = dict(edits)
    if len(replaced) != len(edits) or len(set(replaced.values())) != len(edits):
        raise ValueError("Repeated edit")
    used = set(baseline_ids)
    keys = set()
    head, displaced = [], []
    for pos, row in enumerate(candidates):
        key = row["code"], int(row["year"])
        if key in replaced:
            if pos < locked:
                raise ValueError("Locked record")
            displaced.append(row)
            row = records[replaced.pop(key)]
        head.append(row)
    if replaced:
        raise ValueError("Unmatched edit")
    # A candidate already present in the reserve may move into the budget.
    output = []
    for r in head + displaced:
        key = r["code"], int(r["year"])
        number = r["announcement_id"]
        if r["code"] in excluded or not re.fullmatch(r"[0-9]{6}", r["code"]):
            raise ValueError("Invalid or excluded code")
        match = PATH.fullmatch(r["adjunct_path"])
        if not match or match[2] != number:
            raise ValueError("Invalid document identity")
        datetime.fromisoformat(match[1])
        if key in keys or number in used:
            if len(output) >= 9000 and key in records and records[key] == r and r in output:
                continue
            raise ValueError("Ambiguous proposal")
        keys.add(key)
        used.add(number)
        output.append(r)
    return output


def audit(index, registry, pool, limit, locked, proposal=False):
    excluded = set(frozen_sample(load_protocol()))
    paths = sorted(index.glob("*/complete.json"), key=completed)
    if limit < 1 or len(paths) < limit:
        raise ValueError("Need the requested number of complete receipts")
    baseline = read(registry)
    have = {(r["code"], int(r["year"])) for r in baseline}
    documents = {}
    proofs = {}
    if any(c in excluded for c, _ in have):
        raise ValueError("Excluded registry code")
    states, additions, history = Counter(), {}, {}
    for path in paths[:limit]:
        source = receipt(path.parent, excluded)
        if proposal:
            proof = path.read_bytes()
            proofs[path.parent.name] = sha256(proof).hexdigest()
            if json.loads(proof)["security_codes"] != [path.parent.name]:
                continue
            for page in source[0]:
                for doc in parse(page):
                    key = path.parent.name, doc["announcement_id"]
                    if documents.setdefault(key, doc["adjunct_path"]) != doc["adjunct_path"]:
                        raise ValueError("Conflicting PDF path")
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
    if proposal:
        combined = {key: n for key, n in combined.items()
                    if (match := PATH.fullmatch(documents[key[0], n])) and match[2] == n}
    candidates = json.loads(pool.read_bytes())
    queue = {(r["code"], int(r["year"])) for r in candidates[:9000]}
    if any(c in excluded for c, _ in queue):
        raise ValueError("Excluded queue code")
    planned = have | queue
    gaps = Counter(sum((code, y) not in planned for y in range(2021, 2025))
                   for code, _ in additions.keys() - planned)
    full = planned | combined.keys()
    edits = []
    simulation = swap(have, candidates[:9000], combined, locked, edits)
    if proposal:
        if locked < 2000 or len(candidates) < 9000:
            raise ValueError("Require locked prefix and full budget")
        records = {(c, y): dict(code=c, year=y, announcement_id=n, adjunct_path=documents[c, n])
                   for (c, y), n in combined.items()}
        updated = reorder(candidates, edits, records, locked,
                          {Path(r["url"]).stem for r in baseline}, excluded)
        after = have | {(r["code"], int(r["year"])) for r in updated[:9000]}
        if any((r["code"], int(r["year"])) in have for r in updated):
            raise ValueError("Queue overlaps registry")
        if (windows(after) != simulation["coverage"] or updated[:locked] != candidates[:locked]
                or not {c for c, _ in planned} <= {c for c, _ in after}):
            raise ValueError("Coverage or prefix mismatch")
        return dict(simulation=simulation, receipts=proofs, registry_sha256=sha256(registry.read_bytes()).hexdigest(),
                    pool_sha256=sha256(pool.read_bytes()).hexdigest(), candidates=updated)
    return dict(simulation=simulation,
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
    parser.add_argument("--proposal", action="store_true", help="Print private queue proposal as JSON")
    print(json.dumps(audit(**vars(parser.parse_args()))))
