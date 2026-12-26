"""Pure joins and coverage counts for already scoped annual-report inventories."""
from collections import Counter
from pathlib import Path


def join_audit(registry, audit):
    actual = {r["id"]: r for r in audit}
    if not registry or len(registry) != len(actual) or len(actual) != len(audit):
        raise ValueError("Incomplete or duplicate audit")
    rows = []
    for item in registry:
        number = Path(item["url"]).stem
        result = actual.pop(number, None)
        if not result or (item["code"], item["year"], item["sha256"]) != (
                result["code"], result["year"], result["expected_sha256"]):
            raise ValueError("Conflicting audit identity")
        if result["status"] == "ok" and (result["actual_sha256"] != item["sha256"]
                                         or int(result["bytes"]) <= 0):
            raise ValueError("Inconsistent audit result")
        rows.append(dict(code=item["code"], year=int(item["year"]), id=number, url=item["url"],
                         sha256=item["sha256"], status=result["status"],
                         size=int(result["bytes"]) if result["bytes"] else None))
    return rows


def coverage(rows):
    verified = [r for r in rows if r["status"] == "ok"]
    keys = Counter((r["code"], r["year"]) for r in verified)
    by_year = Counter(year for _, year in keys)
    return dict(records=len(rows), statuses=dict(Counter(r["status"] for r in rows)),
                hashes=len({r["sha256"] for r in verified}), codes=len({c for c, _ in keys}),
                code_years=len(keys), multiple_versions=sum(n > 1 for n in keys.values()),
                years=[dict(year=y, codes=by_year[y],
                            pairs=sum((c, y-1) in keys for c, year in keys if year == y),
                            five=sum(all((c, y-i) in keys for i in range(5))
                                     for c, year in keys if year == y))
                       for y in sorted(by_year)])
