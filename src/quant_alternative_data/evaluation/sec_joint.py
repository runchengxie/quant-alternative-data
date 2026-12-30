"""Revisit shared US filings while holding the six-year forecast specification fixed."""

import argparse
from collections import Counter
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path

from . import cash_forecast as cash
from . import sec_links as links
from .audit_values import signature, verify
from ..storage import outside

RULES = ("all", "legacy", "ever", "dated")
STAGES = ("candidates", "formed", "observed", "paired")
CAUSES = ("removed", "formation_peers", "outcome", "outcome_peers")
PAIR = ("both", "current", "next", "neither")
COMPARE = {"legacy":("all","legacy"), "ever":("all","ever"),
           "dated":("all","dated"), "earlier":("dated","ever")}
SCOPE = ("companies","pages","other","missing","orphan","duplicates","orphan_repeats","orphan_unique",
         "positive","positive_ciks","positive_linked","positive_in_scope","candidate_keys","candidate_ciks",
         "internal","internal_ciks","legacy","joint","wide","conflicts")


def restrict(panel, starts, rule):
    """Apply two separate dates. Keep a formed company when only the label is unavailable."""
    if rule not in ("dated", "ever"):
        raise ValueError("Expected a timing rule")
    rows = {y:[] for y in panel}
    for y, records in panel.items():
        for r in records:
            if r["symbol"] not in starts:
                rows[y].append(r)
                continue
            day = starts[r["symbol"]]
            if day is None or rule == "ever" or day <= date(y+1,5,31):
                continue
            if day <= date(y+2,5,31):
                r = {k:v for k,v in r.items() if k != "target"}
            rows[y].append(r)
    return rows


def members(rows):
    formed = cash.screened([r for r in rows if "sum" in r])
    observed = [r for r in formed if "target" in r]
    paired = cash.screened(observed)
    return {name:{r["symbol"] for r in stage}
            for name, stage in zip(STAGES,(rows,formed,observed,paired),strict=True)}


def losses(before, after):
    if any(not after[k] <= before[k] for k in STAGES):
        raise ValueError("Non-nested samples")
    missing = before["paired"] - after["paired"]
    causes = {}
    for step, cause in zip(STAGES, CAUSES, strict=True):
        causes[cause] = missing - after[step]
        missing -= causes[cause]
    return causes


def which(cik, year, joint, reports):
    current = reports[cik,year] in joint
    following = reports[cik,year+1] in joint
    if current:
        return "both" if following else "current"
    return "next" if following else "neither"


def explain(before, after, year, joint, reports, starts):
    groups = losses(before,after)
    direct = groups["removed"] | groups["outcome"]
    pair = Counter(which(c,year,joint,reports) for c in direct)
    return {**{k:len(groups[k]) for k in CAUSES}, **{k:pair[k] for k in PAIR},
            "later":sum(starts[c] is not None and starts[c]>date(year+2,5,31) for c in direct),
            "unresolved":sum(starts[c] is None for c in direct)}


def clocks(evidence, anchors, unresolved):
    shared, first, bad = set(), {}, set()
    for acc, issuers in anchors.items():
        rows = evidence[acc]
        if acc in unresolved:
            bad.update(issuers)
        if len({r[0] for r in rows}) < 2:
            continue
        shared.add(acc)
        day = links.event(rows)
        if day is None:
            bad.update(issuers)
        else:
            for cik in issuers:
                first[cik] = min(day, first.get(cik,day))
    first.update(dict.fromkeys(bad))
    return shared, first


def repeated(scope):
    return {a for a, group in scope.items() if len(group)>1}


def population(scope, keys):
    return set().union(*(scope[a] for a in keys))


def scopes(archive, evidence, candidates, assets, legacy, joint, starts):
    inner, positive = repeated(candidates), repeated(assets)
    positive_linked = {a for a in assets if len({r[0] for r in evidence[a]}) > 1}
    if not population(candidates,inner) <= legacy <= starts.keys():
        raise ValueError("Missing historical joint filers")
    return dict(companies=archive["companies"],pages=archive["pages"],other=archive["other"],
                missing=archive["missing"],orphan=archive["orphan"],duplicates=archive["duplicates"],
                orphan_repeats=archive["orphan_repeats"],orphan_unique=archive["orphan_unique"],
                positive=len(positive),positive_ciks=len(population(assets,positive)),
                positive_linked=len(positive_linked),positive_in_scope=len(positive & joint),
                candidate_keys=len(candidates),candidate_ciks=len(population(candidates,candidates)),
                internal=len(inner),internal_ciks=len(population(candidates,inner)),legacy=len(legacy),
                joint=len(joint),wide=len(starts),conflicts=sum(d is None for d in starts.values()))


def report_keys(path):
    with path.open(newline="",encoding="utf-8") as stream:
        return {(r["cik"],int(r["year"])):r["accession"] for r in csv.DictReader(stream,strict=True)
                if r["status"] == "original"}


def study(index, coverage, panel, accounts, pins, archive, evidence, unresolved):
    candidates, assets = links.anchor_sets(links.checked(index,pins["index.csv"]),
                                            links.checked(coverage,pins["coverage.csv"]))
    reports = report_keys(links.checked(panel,pins["panel.csv"]))
    with links.checked(accounts,pins["accounts.csv"]).open(newline="",encoding="utf-8") as f:
        source = cash.read(f,us_only=True)
    old = {"all":source["US"], "legacy":source["US_distinct"]}
    joint, starts = clocks(evidence,candidates,unresolved)
    panels = {**old, **{rule:restrict(old["all"],starts,rule) for rule in ("ever","dated")}}
    predictions, _ = cash.evaluate(panels)
    baseline = cash.script({"US":predictions["all"],"US_distinct":predictions["legacy"]},replay=True)
    if sha256(baseline.encode()).hexdigest()!=pins["cash-replay.mjs"]:
        raise ValueError("Earlier forecasts changed")
    proof = dict(archive=archive, keys=signature(joint),
                 starts=signature(f"{c}|{d or 'unresolved'}" for c,d in starts.items()))
    scope = None
    annual = []
    for i,y in enumerate(cash.YEARS):
        groups = {rule:members(rows[y]) for rule,rows in panels.items()}
        old_excluded = groups["all"]["candidates"] - groups["legacy"]["candidates"]
        if scope is None:
            scope = scopes(archive,evidence,candidates,assets,old_excluded,joint,starts)
        if len(old_excluded)!=scope["legacy"] or len(groups["all"]["candidates"])!=scope["candidate_ciks"]:
            raise ValueError("Incomplete baseline")
        for rule,g in groups.items():
            row = predictions[rule][i]
            if (row["year"]!=y or (row["base"] is None)!=(y<2019)
                    or any(len(g[k])!=row[k] for k in ("formed","observed","paired"))):
                raise ValueError("Different forecast window or insufficient test observations")
            seal = {k:signature(v) for k,v in g.items()}
            proof.setdefault(rule,[]).append({**seal, **{k:row[k] for k in ("year","train_n","train_end",*cash.MODELS)}})
        causes = {key:explain(groups[a],groups[b],y,joint,reports,starts) for key,(a,b) in COMPARE.items()}
        annual.append(dict(year=y, rules={k:predictions[k][i] for k in RULES}, changes=causes))
    return proof, scope, annual


def render(scope, annual):
    """Project aggregate counts and forecast errors only. Never publish the evidence or audit."""
    def count(v):
        if type(v) is not int or not 0 <= v <= 10_000_000:
            raise ValueError("Invalid aggregate count")
        return v

    def measure(k,v):
        if k in cash.MODELS:
            if v is None:
                return None
            if type(v) not in (int,float) or not 0 <= v < 10:
                raise ValueError("Invalid forecast result")
            return round(v,12)
        return None if v is None and k == "train_end" else count(v)

    release = dict(scope={k:count(scope[k]) for k in SCOPE}, ever=[], dated=[], changes=[])
    for y,row in zip(cash.YEARS,annual,strict=True):
        if y != row["year"]:
            raise ValueError("Unexpected year")
        for rule in ("ever","dated"):
            details = row["rules"][rule]
            release[rule].append({k:measure(k,details[k]) for k in cash.HEADER[1:]})
        keys = (*CAUSES,*PAIR,"later","unresolved")
        changes = {rule:{k:count(row["changes"][rule][k]) for k in keys} for rule in COMPARE}
        release["changes"].append({"year":y, **changes})
    return "export const joint = " + json.dumps(release,sort_keys=True,allow_nan=False,indent=2) + ";\n"


def replay(bulk, index, coverage, panel, accounts, audit, pins):
    bulk,index,coverage,panel,accounts,audit = map(outside,(bulk,index,coverage,panel,accounts,audit))
    if not audit.is_file() or not 0 < audit.stat().st_size <= 4*1024**2:
        raise ValueError("Expected an independent forecast audit")
    inputs = links.replay(bulk,index,coverage,pins,stop=audit.parent/"STOP")
    proof,scope,annual = study(index,coverage,panel,accounts,pins,*inputs)
    verify(proof,json.loads(audit.read_bytes()),tolerance=1e-10)
    text = render(scope,annual)
    if sha256(text.encode()).hexdigest()!=pins["chart"]:
        raise ValueError("Study summary changed")
    return text


def main():
    from ..paths import SEC_CASH_FINGERPRINTS, SEC_JOINT

    parser = argparse.ArgumentParser(description=__doc__)
    names = ("bulk","index","coverage","panel","accounts","audit")
    for name in names:
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    pins = json.loads(SEC_CASH_FINGERPRINTS.read_bytes()) | json.loads(SEC_JOINT.read_bytes())
    print(replay(*(getattr(args,k) for k in names),pins),end="")


if __name__ == "__main__":
    main()
