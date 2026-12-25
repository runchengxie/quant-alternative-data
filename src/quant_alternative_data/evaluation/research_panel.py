"""Local annual-report diagnostics. No network, trading or historical availability claims."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import statistics
import re
import subprocess
from tempfile import TemporaryDirectory

from ..paths import DEVELOPMENT_INDEX
from ..processing.cn_text import features
from ..research.cn_rd.holdout import frozen_sample, load_protocol
from ..storage import git_marker


MEASURES = ("rd", "inventory", "supplier_concentration")


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def extract(root, registry):
    """Read just the frozen development originals. Never persist extracted text."""
    expected = {r["sha256"]: r for r in read(DEVELOPMENT_INDEX)}
    development_hashes = set(expected)
    output = []
    for row in registry:
        src = expected.pop(row["sha256"], None)
        if not src:
            if row["sha256"] in development_hashes:
                raise ValueError("Duplicate development PDF")
            continue
        if any(row[key] != src[key] for key in ("code", "year", "url")):
            raise ValueError("Conflicting development record")
        path = (root / row["path"]).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("Invalid PDF location")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Changed development PDF")
        result = subprocess.run(["pdftotext", "-enc", "UTF-8", "-", "-"], input=raw,
                                capture_output=True, timeout=90, check=True)
        f = features(result.stdout.decode("utf-8"))
        output.append(dict(code=row["code"], year=int(row["year"]), sha256=row["sha256"],
                           status=f["status"], characters=f["chinese_chars"], **f["per_10000"]))
    if expected:
        raise ValueError("Incomplete development sample")
    return output


def reconcile(registry, audit, excluded):
    actual = {r["id"]: r for r in audit}
    if not registry or len(registry) != len(actual) or len(actual) != len(audit):
        raise ValueError("Incomplete or duplicate audit")
    rows = []
    for item in registry:
        number = Path(item["url"]).stem
        if item["code"] in excluded:
            raise ValueError("Excluded code in registry")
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


def diff(previous, current):
    """Compare registry metadata only. Never advance a checkpoint."""
    def index(items):
        result = {}
        for item in items:
            key = Path(item["url"]).stem
            if not key or key in result:
                raise ValueError("Missing or duplicate announcement ID")
            result[key] = (item["code"], item["year"], item["sha256"], item["url"])
        return result

    old, new = index(previous), index(current)
    seen = {row[:2] for row in old.values()}
    added = new.keys() - old.keys()
    return dict(added=sorted(added), removed=sorted(old.keys() - new.keys()),
                changed=sorted(k for k in old.keys() & new.keys() if old[k] != new[k]),
                possible_revisions=sorted(k for k in added if new[k][:2] in seen))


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


def completion_plan(rows, pool, excluded, end=2024):
    """Order whole five-year sets by number of missing PDFs. Do not change the live queue."""
    have = {(r["code"], r["year"]) for r in rows if r["status"] == "ok"}
    blocked = {(r["code"], r["year"]) for r in rows if r["status"] != "ok"}
    candidates = defaultdict(list)
    for r in pool:
        candidates[r["code"], int(r["year"])].append(r["announcement_id"])
    result = []
    for c in {c for c, _ in have} - excluded:
        window = [(c, y) for y in range(end-4, end+1)]
        missing = [k for k in window if k not in have]
        if missing and len(missing) < 5 and all(k not in blocked and len(candidates[k]) == 1 for k in missing):
            result.append(dict(code=c, missing=len(missing),
                               filings=[dict(year=y, id=candidates[c, y][0]) for _, y in missing]))
    return sorted(result, key=lambda r: (r["missing"], r["code"]))


def diagnostic(samples):
    """Fit last-growth forecast errors with and without one wording change on earlier cohorts."""
    results = []
    for year in sorted({r["year"] for r in samples}):
        train = [r for r in samples if r["year"] + 1 < year]
        test = [r for r in samples if r["year"] == year]
        if len(train) < 2:
            continue
        intercept = statistics.mean(r["error"] for r in train)
        base = statistics.mean(abs(r["error"] - intercept) for r in test)
        for name in MEASURES:
            mean = statistics.mean(r[name] for r in train)
            var = sum((r[name] - mean)**2 for r in train)
            if not var:
                continue
            slope = sum((r[name] - mean)*(r["error"] - intercept) for r in train) / var
            mae = statistics.mean(abs(r["error"] - intercept - slope*(r[name] - mean)) for r in test)
            results.append(dict(year=year, name=name, train=len(train), test=len(test),
                                baseline_mae_pp=round(base, 4), mae_pp=round(mae, 4)))
    return results


def build(args):
    import duckdb

    dest = args.output.resolve()
    if any(git_marker(p) for p in (dest, *dest.parents)):
        raise ValueError("Output must be outside Git")
    excluded = set(frozen_sample(load_protocol()))
    registry = read(args.registry)
    rows = reconcile(registry, read(args.audit), excluded)
    plan = completion_plan(rows, json.loads(args.pool.read_bytes()), excluded)
    stats = coverage(rows)
    stats["completable"] = len(plan)
    stats["needed"] = sum(r["missing"] for r in plan)
    if dest.exists() or args.output.is_symlink():
        raise FileExistsError(dest)
    with TemporaryDirectory(dir=dest.parent) as temporary:
        folder = Path(temporary) / "panel"
        folder.mkdir()
        publish(db_module=duckdb, args=args, registry=registry, rows=rows, stats=stats,
                plan=plan, dest=folder)
        folder.rename(dest)
    return stats


def publish(db_module, args, registry, rows, stats, plan, dest):
    with db_module.connect(str(dest / "panel.duckdb")) as db:
        db.execute("""CREATE TABLE filings(code VARCHAR, year INTEGER, id VARCHAR PRIMARY KEY,
                   url VARCHAR, sha256 VARCHAR, status VARCHAR, bytes BIGINT)""")
        db.executemany("INSERT INTO filings VALUES (?,?,?,?,?,?,?)",
                       [(r["code"], r["year"], r["id"], r["url"], r["sha256"], r["status"], r["size"])
                        for r in rows])
        db.table("filings").write_parquet(str(dest / "filings.parquet"))
        if args.finance:
            if stats["statuses"] != {"ok": len(rows)}:
                raise ValueError("Resolve audit failures before extracting financial data")
            stats.update(development(db, registry, args.root, args.finance))
    (dest / "priority.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    (dest / "summary.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")


def development(db, registry, root, finance):
    from decimal import Decimal
    metadata = {Path(r["url"]).stem: r for r in read(DEVELOPMENT_INDEX)}
    facts = []
    for r in read(finance):
        src = metadata.pop(r["id"], None)
        if not src or (src["code"], src["year"]) != (r["code"], r["year"]):
            raise ValueError("Unmatched development profile")
        if (r["result"], r["unit"], r["version"], r["versions"]) != ("parsed", "元", "candidate", "1"):
            continue
        amounts = [Decimal(r[k]) for k in ("revenue", "previous_revenue", "profit", "adjusted")]
        if not all(x.is_finite() and x == x.quantize(Decimal("0.01")) for x in amounts) or int(r["page"]) < 1:
            raise ValueError("Invalid amount or page")
        facts.append((r["id"], int(r["page"]), *amounts))
    if metadata:
        raise ValueError("Missing development profiles")
    text = extract(root, registry)
    db.execute("""CREATE TABLE metrics(id VARCHAR PRIMARY KEY, page INTEGER, revenue DECIMAL(28,2),
               prior DECIMAL(28,2), profit DECIMAL(28,2), adjusted DECIMAL(28,2))""")
    if facts:
        db.executemany("INSERT INTO metrics VALUES (?,?,?,?,?,?)", facts)
    db.execute("""CREATE TABLE wording(sha256 VARCHAR PRIMARY KEY, quality VARCHAR, characters INTEGER,
               rd DOUBLE, inventory DOUBLE, supplier_concentration DOUBLE)""")
    db.executemany("INSERT INTO wording VALUES (?,?,?,?,?,?)",
                   [(r["sha256"], r["status"], r["characters"], *(r[k] for k in MEASURES)) for r in text])
    db.execute("""CREATE VIEW evidence AS
        SELECT f.code, f.year, f.id, f.sha256, f.url, m.page, m.revenue, m.prior, m.profit, m.adjusted,
               CASE WHEN m.prior>0 THEN 100*(m.revenue/m.prior-1) END AS growth_pct
        FROM filings f JOIN metrics m USING(id) WHERE f.status='ok'
        AND (SELECT count(*) FROM filings v WHERE v.code=f.code AND v.year=f.year)=1""")
    db.execute("""CREATE VIEW changes AS
        SELECT f.code, f.year, f.id, p.id AS prior_id, f.url, p.url AS prior_url,
               b.rd-a.rd AS rd, b.inventory-a.inventory AS inventory,
               b.supplier_concentration-a.supplier_concentration AS supplier_concentration
        FROM filings f JOIN filings p ON f.code=p.code AND f.year=p.year+1
        JOIN wording a ON p.sha256=a.sha256 JOIN wording b ON f.sha256=b.sha256
        WHERE a.quality='ok' AND b.quality='ok'""")
    samples = model_samples(db)
    return dict(profiles=len(facts), text_status=dict(Counter(r["status"] for r in text)),
                change_pairs=db.execute("SELECT count(*) FROM changes").fetchone()[0],
                model_rows=len(samples), diagnostics=diagnostic(samples))


def model_samples(db):
    pairs = db.execute("""SELECT c.code, c.year, n.growth_pct-e.growth_pct, c.rd, c.inventory, c.supplier_concentration
        FROM changes c JOIN evidence e ON c.id=e.id
        JOIN evidence n ON n.code=e.code AND n.year=e.year+1
        WHERE e.growth_pct IS NOT NULL AND n.growth_pct IS NOT NULL AND n.prior=e.revenue
        ORDER BY c.year,c.code""").fetchall()
    return [dict(zip(("code", "year", "error", *MEASURES), values, strict=True)) for values in pairs]


def exclude_self(samples):
    """For each prediction drop the test code from earlier training years."""
    buckets = defaultdict(list)
    for item in samples:
        year = item["year"]
        train = [r for r in samples if r["code"] != item["code"] and r["year"] + 1 < year]
        for result in diagnostic(train + [item]):
            if result["year"] == year:
                buckets[year, result["name"]].append(result)
    return [dict(year=y, name=name, test=len(group), min_train=min(r["train"] for r in group),
                 baseline_mae_pp=round(statistics.mean(r["baseline_mae_pp"] for r in group), 3),
                 mae_pp=round(statistics.mean(r["mae_pp"] for r in group), 3))
            for (y, name), group in sorted(buckets.items())]


def lookup(database, code, year):
    import duckdb

    with duckdb.connect(str(database), read_only=True) as db:
        if not db.execute("SELECT count(*) FROM information_schema.views WHERE table_name='evidence'").fetchone()[0]:
            return {"status": "insufficient_evidence"}
        result = db.execute("SELECT * FROM evidence WHERE code=? AND year=?", [code, year])
        columns = [c[0] for c in result.description]
        rows = result.fetchall()
        if len(rows) != 1:
            return {"status": "insufficient_evidence"}
        item = dict(zip(columns, rows[0], strict=True))
        return dict(item, status="development_only", currency="CNY",
                    source=item["url"] + "#page=" + str(item["page"]))


def ask(database, question):
    """A narrow, deterministic question grammar. Return explicit gaps and source pages."""
    match = re.fullmatch(
        r"([0-9]{6})\s*(20[0-9]{2})年?(?:\s*[-至到]\s*(20[0-9]{2})年?)?\s*"
        r"(营收增速|营收|净利润|扣非净利润|营业收入|财务数据)(?:是多少|如何变化|变化)?[？?]?",
        question.strip())
    if not match:
        return {"status": "unsupported_question"}
    code, first, last, label = match.groups()
    start, end = int(first), int(last or first)
    if not 0 <= end - start < 5:
        return {"status": "unsupported_window"}
    key = {"营收增速": "growth_pct", "营收": "revenue", "营业收入": "revenue",
           "净利润": "profit", "扣非净利润": "adjusted"}.get(label)
    if code in set(frozen_sample(load_protocol())):
        return {"status": "insufficient_evidence"}
    rows = []
    for year in range(start, end + 1):
        item = lookup(database, code, year)
        if ("source" not in item or (key and item.get(key) is None)
                or (not key and any(item.get(k) is None for k in ("revenue", "profit", "adjusted")))):
            rows.append(dict(year=year, status="insufficient_evidence"))
        elif key:
            rows.append(dict(year=year, value=item[key], unit="%" if key == "growth_pct" else "CNY",
                             source=item["source"], sha256=item["sha256"], id=item["id"]))
        else:
            rows.append(item)
    count = sum("source" in row for row in rows)
    return dict(code=code, metric=key or "financials", years=rows, available=count, retrospective=True,
                status="development_only" if count else "insufficient_evidence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("build")
    for name in ("registry", "audit", "pool", "output"):
        create.add_argument(name, type=Path)
    create.add_argument("--finance", type=Path)
    create.add_argument("--root", type=Path)
    delta = commands.add_parser("diff")
    delta.add_argument("previous", type=Path)
    delta.add_argument("current", type=Path)
    check = commands.add_parser("exclude-self")
    check.add_argument("database", type=Path)
    question = commands.add_parser("ask")
    question.add_argument("database", type=Path)
    question.add_argument("question")
    query = commands.add_parser("lookup")
    query.add_argument("database", type=Path)
    query.add_argument("code")
    query.add_argument("year", type=int)
    args = parser.parse_args()
    if args.command == "build" and bool(args.finance) != bool(args.root):
        parser.error("Pass --finance and --root together")
    if args.command == "build":
        result = build(args)
    elif args.command == "exclude-self":
        import duckdb
        with duckdb.connect(str(args.database), read_only=True) as db:
            result = exclude_self(model_samples(db))
    elif args.command == "ask":
        result = ask(args.database, args.question)
    elif args.command == "diff":
        result = diff(read(args.previous), read(args.current))
    else:
        result = lookup(args.database, args.code, args.year)
    print(json.dumps(result, default=str))
