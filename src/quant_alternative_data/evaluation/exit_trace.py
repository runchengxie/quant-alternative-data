"""Classify missing observations using retained dated evidence, without estimating any proceeds."""
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
from datetime import datetime
import json
from pathlib import Path
from urllib.parse import urlsplit

from src.quant_alternative_data.evaluation import exit_check as audit
from src.quant_alternative_data.evaluation.decade import digest, unique
from src.quant_alternative_data.evaluation.exit_evidence import PART, validate_output, POSITION
from src.quant_alternative_data.paths import DELISTING_TERMS, LISTING_SUSPENSIONS


def notices(path):
    cases = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            ref = urlsplit(row["notice"])
            dates = [datetime.strptime(row[k], "%Y%m%d") for k in ("start", "confirmed_on")]
            key = row["symbol"], row["confirmed_on"]
            if (ref.scheme != "https" or ref.hostname not in {"www.sse.com.cn","www.szse.cn","disc.static.szse.cn"}
                    or key in cases or dates[0] > dates[1]):
                raise ValueError("Invalid listing notice")
            cases[key] = row
    return cases


def suspension_events(db, source, dates):
    receipt = source.with_suffix(".receipt.json")
    meta = json.loads(receipt.read_bytes())
    if (meta["dataset"] != "suspend_d" or meta["semantics"] != "explicit_exchange_suspension_events"
            or meta["quality_status"] != "complete" or meta["sha256"] != digest(source)
            or meta["query_start_date"] > min(dates) or meta["query_end_date"] < max(dates)):
        raise ValueError("Wrong suspension receipt or date coverage")
    size = db.execute("select count(*) from read_parquet(?,hive_partitioning=false)",[str(source)]).fetchone()[0]
    if size != meta["rows"]:
        raise ValueError("Suspension count differs")
    events = defaultdict(set)
    data = db.execute("""select ts_code, trade_date,suspend_type, coalesce(trim(suspend_timing),'')
                from read_parquet(?,hive_partitioning=false) where trade_date in (select unnest(?))""",
                      [str(source), sorted(dates)]).fetchall()
    for symbol, day, flag, timing in data:
        events[symbol,day].add((flag,timing))
    return events, {"suspensions":meta["sha256"], "receipt":digest(receipt)}


def explain(p, events, notices):
    key = p["symbol"], p["target"]
    if not p["listed"] or p["listed"] > p["entry"]:
        return "identity_review"
    facts = events.get(key, set())
    sources = []
    if p["delisted"] and p["delisted"] <= p["target"]:
        sources.append("delisted")
    if facts == {("S","")}:
        sources.append("suspended")
    if key in notices:
        sources.append("listing_suspended")
    if facts and facts != {("S","")}:
        return "event_review"
    if len(sources) != 1:
        return "conflict" if sources else "unknown"
    return sources[0]


def reviewed_terms(path):
    result = {}
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            kind = row["form"]
            key = row["symbol"], row["delisted"]
            datetime.strptime(key[1],"%Y%m%d")
            if kind not in {"exchange","election","registration","transfer_notice"} or key in result:
                raise ValueError("Invalid or repeated corporate action")
            ref = urlsplit(row["source"])
            if ref.scheme != "https" or ref.hostname not in {"static.cninfo.com.cn","www.citics.com",
                                                             "static.sse.com.cn","www.sse.com.cn"}:
                raise ValueError("Unrecognized document")
            shares = audit.amount(row,"shares_per_old")
            cash = audit.amount(row,"cash_option_cny")
            if (bool(row["successor"]) != (kind=="exchange") or row["successor"] == key[0]
                    or (shares is not None) != (kind=="exchange") or (shares is not None and shares <= 0)
                    or (cash is not None) != (kind=="election") or (cash is not None and cash <= 0)):
                raise ValueError("Inconsistent exchange or optional cash terms")
            result[key] = row
    return result


def reconcile_terms(db, contract, meta, gaps):
    """Check the successor's identity and bar only. Never impute an election, proceeds or exchange value."""
    records = reviewed_terms(DELISTING_TERMS)
    assets = json.loads(contract.read_bytes())["assets"]

    def checked(name, suffix=""):
        path = Path(assets[name]["resolved_path"])/suffix
        if digest(path) != meta["market"][name+"/"+suffix]:
            raise ValueError("Unmatched successor evidence")
        return str(path)

    securities = unique(db.execute("""select ts_code,list_date,delist_date from
                  read_parquet(?,hive_partitioning=false)""",[checked("instruments")]).fetchall())
    for p in gaps.values():
        p.update(terms="", successor_quote="")
        if p["evidence"] != "delisted":
            continue
        row = records.get((p["symbol"],p["delisted"]))
        if not row:
            p["terms"] = "unreviewed"
            continue
        p["terms"] = row["form"]
        if not row["successor"]:
            continue
        day = p["target"]
        symbol = row["successor"]
        listed, delisted = securities[symbol]
        if not listed or listed > day or (delisted and delisted<=day):
            raise ValueError("Successor not listed at target")
        suffix = PART.format(day)
        found = db.execute("""select count(*) from read_parquet(?,hive_partitioning=false) b
                join read_parquet(?,hive_partitioning=false) a using(ts_code,trade_date)
                where b.ts_code=? and b.trade_date=? and b.vol>0 and isfinite(b.vol)
                and b.close>0 and isfinite(b.close) and a.adj_factor>0 and isfinite(a.adj_factor)""",
                [checked("daily",suffix),checked("adj_factor",suffix),symbol,day]).fetchone()[0]
        if found>1:
            raise ValueError("Duplicate successor quote")
        p["successor_quote"] = "present" if found else "missing"
    return dict(terms=dict(Counter(p["terms"] for p in gaps.values() if p["terms"])),
                successor_quotes=sum(p["successor_quote"]=="present" for p in gaps.values()))


def path_end(days, target, delisted, last_available):
    """Post-hoc coverage only. Ignore quotes on or after a recorded delisting."""
    start = bisect_left(days, target)
    if start >= len(days) or days[start] != target:
        raise ValueError("Target absent from calendar")
    stop = min(start+253, bisect_right(days,last_available))
    if delisted:
        stop = min(stop,bisect_left(days,delisted))
    if stop <= start:
        return [], "delisted_by_target" if delisted and delisted <= target else "censored"
    status = "no_quote_by_252"
    if stop < start+253:
        status = ("delisted_before_quote" if delisted and delisted <= last_available
                  and stop == bisect_left(days,delisted) else "censored")
    return list(enumerate(days[start+21:stop],21)), status


def first_later(db, contract, meta, gaps):
    if digest(contract) != meta["contract"]:
        raise ValueError("Changed market contract")
    assets = json.loads(contract.read_bytes())["assets"]
    extra = {}

    def market(name, suffix=""):
        path = Path(assets[name]["resolved_path"])/suffix
        key = name+"/"+suffix
        value = digest(path)
        if meta["market"].get(key,value) != value:
            raise ValueError("Previously staged partition changed")
        extra[key] = value
        return str(path)

    days = [r[0] for r in db.execute("""select cal_date from read_parquet(?,hive_partitioning=false)
            where exchange='SSE' and is_open=1 order by cal_date""", [market("trade_cal")]).fetchall()]
    if days != sorted(set(days)):
        raise ValueError("Repeated trading dates")
    cutoff = min(meta["versions"][name] for name in ("daily","adj_factor","instruments"))
    todo = defaultdict(list)
    for key, p in gaps.items():
        if p["offset"]:
            p["follow_up"] = "within_20"
            continue
        if p["identity"] in {"unknown","changed_listing"}:
            p["follow_up"] = "identity_review"
            continue
        path, status = path_end(days,p["target"],p["delisted"],cutoff)
        p["follow_up"] = status
        for offset, day in path:
            todo[day].append((key, offset))
    # The extension records dates only. Neither adjusted amounts nor returns enter the study.
    for day in sorted(todo):
        active = [(key,i) for key,i in todo[day] if not gaps[key]["later"]]
        if not active:
            continue
        by_market = []
        for name,condition in (("daily","vol>0 and close>0 and isfinite(vol) and isfinite(close)"),
                               ("adj_factor","adj_factor>0 and isfinite(adj_factor)")):
            rows = db.execute(f"""select ts_code,trade_date,({condition}) from
                        read_parquet(?,hive_partitioning=false)""",
                        [market(name,PART.format(day))]).fetchall()
            if not rows or any(r[1]!=day for r in rows):
                raise ValueError("Partition date mismatch")
            by_market.append({s for s,(_,v) in unique(rows).items() if v})
        available = set.intersection(*by_market)
        for key, offset in active:
            if key[0] in available:
                gaps[key].update(later=day, offset=str(offset), follow_up="after_20")
    return cutoff, extra


def count(rows):
    return dict(total=len(rows), reasons=dict(Counter(p["evidence"] for p in rows)),
                follow_up=dict(Counter(p["follow_up"] for p in rows)),
                by_session={n:sum(bool(p["offset"]) and int(p["offset"])<=n for p in rows)
                            for n in (1,5,20,60,120,252)})


def run(folder, output, contract, suspensions, target):
    import duckdb
    target = target.resolve()
    validate_output(target)
    check = audit.verify(folder, output)
    info = json.loads((folder/"manifest.json").read_bytes())
    key = ("study","year","symbol")
    positions = audit.read(folder/"positions.csv", key, POSITION)
    results = audit.read(output, key, audit.OUTPUT)
    gaps = {}
    for k, p in positions.items():
        if p["original"]:
            continue
        record = p | results[k]
        index = p["symbol"], p["target"]
        previous = gaps.setdefault(index,record)
        if any(previous[name] != record[name] for name in ("entry","listed","delisted","identity","offset","later")):
            raise ValueError("Conflicting gap observations")
    if len(gaps) != check["distinct"]["gaps"] or not gaps:
        raise ValueError("Inconsistent gap count")
    citations = notices(LISTING_SUSPENSIONS)
    with duckdb.connect(config={"threads":2,"memory_limit":"2GB"}) as db:
        events, hashes = suspension_events(db,suspensions,{key[1] for key in gaps})
        for p in gaps.values():
            p["evidence"] = explain(p,events,citations)
        cutoff, follow = first_later(db,contract,info,gaps)
        actions = reconcile_terms(db,contract,info,gaps)
    target.mkdir(mode=0o700)
    with (target/"cases.csv").open("x",newline="") as f:
        header = ("symbol","target","evidence","delisted","follow_up","offset","later","terms","successor_quote")
        writer = csv.DictWriter(f,fieldnames=header,extrasaction="ignore")
        writer.writeheader()
        writer.writerows(gaps[k] for k in sorted(gaps))
    hashes.update(notices=digest(LISTING_SUSPENSIONS), terms=digest(DELISTING_TERMS), audit=check["audit_sha256"],
                  manifest=check["manifest_sha256"], cases=digest(target/"cases.csv"))
    (target/"inputs.json").write_text(json.dumps(dict(inputs=hashes,follow_up=follow),sort_keys=True))
    groups = defaultdict(list)
    for p in gaps.values():
        groups[p["target"]].append(p)
    result = dict(cutoff=cutoff, **actions, distinct_symbols=len({k[0] for k in gaps}), **count(list(gaps.values())),
                  dates={k:count(v) for k,v in sorted(groups.items())},
                  cross={k:count([r for r in gaps.values() if r["evidence"]==k])
                         for k in sorted({r["evidence"] for r in gaps.values()})},
                  delisting_proceeds_verified=False, historical_availability_verified=False)
    (target/"summary.json").write_text(json.dumps(result,indent=2))
    print(json.dumps({k:v for k,v in result.items() if k not in {"dates","cross"}}))


def public_counts(result):
    """Only date, reason and follow-up counts can cross the publication boundary."""
    dates = result["dates"]
    if not dates or result["delisting_proceeds_verified"] is not False:
        raise ValueError("Unreviewed exit summary")
    rows = []
    for day, summary in sorted(dates.items()):
        if datetime.strptime(day,"%Y%m%d").strftime("%Y%m%d") != day:
            raise ValueError("Bad exit date")
        reasons = [summary["reasons"].get(k,0) for k in ("suspended","listing_suspended","delisted")]
        counts = [summary["by_session"][str(n)] for n in (1,5,20,60,120,252)]
        if (not all(type(n) is int and n>=0 for n in reasons+counts)
                or sum(reasons) != summary["total"] or counts != sorted(counts)
                or counts[-1] > sum(reasons[:2])):
            raise ValueError("Unreconciled or unexpected case")
        rows.append([int(day), *reasons, *counts])
    totals = [sum(col) for col in list(zip(*rows))[1:]]
    if (totals[:3] != [result["reasons"].get(k,0) for k in ("suspended","listing_suspended","delisted")]
            or totals[3:] != [result["by_session"][str(n)] for n in (1,5,20,60,120,252)]
            or sum(totals[:3]) != result["total"]):
        raise ValueError("Totals do not agree")
    return "export const dates = [\n"+",\n".join("  "+json.dumps(r) for r in rows)+"\n];"
