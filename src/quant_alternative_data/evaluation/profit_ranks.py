"""Does adding operating cash change the top fifth of predicted earnings? Offline comparison."""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from hashlib import sha256
import json
from math import floor, fsum, isfinite
import os
from pathlib import Path

from ..storage import git_marker
from . import decade
from . import profit_inputs as source

MODELS = {"profit":("profit",), "cash":("profit","cash"), "gap":("profit","gap")}
PRIVATE = ("members","observations","picks")


def signature(lines):
    return sha256("".join(s+"\n" for s in sorted(lines)).encode("utf-8")).hexdigest()


def choose(rows, scores):
    """Equal weight per slot. Ties at a sector cutoff share the remaining places."""
    groups = defaultdict(list)
    for r in rows:
        groups[r["industry"]].append(r["code"])
    weights = {}
    for members in groups.values():
        slots = len(members)//5
        if not slots:
            raise ValueError("Insufficient peers")
        graded = {code:floor(scores[code]*1e9+.5) for code in members}
        cutoff = sorted(graded.values(),reverse=True)[slots-1]
        remaining = slots-sum(x>cutoff for x in graded.values())
        tie = Fraction(remaining,sum(x==cutoff for x in graded.values()))
        for code,x in graded.items():
            weights[code] = tie if x==cutoff else Fraction(int(x>cutoff))
    return weights


def rerank(base, test, percentiles, slots):
    """Sharp bounds on selected ranks when unknown outcomes join the common order.

    Each pair contributes the weight difference of its higher-ranked member.
    Hold observed ties together. For any unknown weight w, inserting after k
    known names adds k*w plus the weights of the remaining known names. The
    best insertion moves monotonically with w, so sorting unknowns also attains
    their pairwise optimum. See the proof and separate Java check in the study.
    """
    known = defaultdict(list)
    missing = []
    for k in base:
        weight = Fraction(test[k])-Fraction(base[k])
        if k in percentiles:
            known[percentiles[k]].append(weight)
        else:
            missing.append(weight)
    remaining = sum(map(sum,known.values()),Fraction())
    known_total, seen = Fraction(), 0
    positions = [(0,remaining)]
    for _, block in sorted(known.items()):
        combined = sum(block)
        known_total += combined * Fraction(2*seen+len(block)+1,2)
        seen += len(block)
        remaining -= combined
        positions.append((seen,remaining))
    low = high = known_total
    for i,w in enumerate(sorted(missing)):
        low += w*(len(missing)-i)
        high += w*(i+1)
    for w,n in Counter(missing).items():
        contributions = [k*w+rest for k,rest in positions]
        low += n*min(contributions)
        high += n*max(contributions)
    return dict(rerank_low=float(100*low/(len(base)*slots)),
                rerank_high=float(100*high/(len(base)*slots)))

def decisions(base, test, percentiles):
    """Keep observed percentiles fixed. Shared missing holdings always cancel."""
    slots = sum(base.values())
    if base.keys()!=test.keys() or slots<=0 or slots%1 or slots!=sum(test.values()):
        raise ValueError("Mismatched industry budgets")
    delta = {k:test[k]-base[k] for k in base if test[k]!=base[k]}
    inbound = sum(v for k,v in delta.items() if k not in percentiles and v>0)
    outbound = -sum(v for k,v in delta.items() if k not in percentiles and v<0)
    known = fsum(float(v)*percentiles[k] for k,v in delta.items() if k in percentiles)
    factor = 100/int(slots)
    return dict(slots=int(slots),changed=factor*sum(max(0,v) for v in delta.values()),
                missing_in=factor*inbound,missing_out=factor*outbound,
                pick_low=factor*(known-outbound),pick_high=factor*(known+inbound),
                middle=factor*(known+.5*(inbound-outbound)),
                **rerank(base,test,percentiles,slots))


def form(annual):
    rows = decade.restrict(sorted(annual,key=lambda r:r["code"]))
    x = {r["code"]:{} for r in rows}
    if len(x)!=len(rows):
        raise ValueError("Duplicate member")
    for key in MODELS:
        for row,v in zip(rows,decade.transform(rows,key),strict=True):
            x[row["code"]][key] = v
    return rows,x


def outcomes(rows):
    observed = decade.restrict([r for r in rows if r["future"] is not None])
    if len(observed)<30:
        raise ValueError("Insufficient outcomes")
    labels = {r["code"]:z for r,z in zip(observed,decade.transform(observed,"future"),strict=True)}
    ranks = decade.ranks([r["future"] for r in observed])
    return labels, {r["code"]:a/len(ranks) for r,a in zip(observed,ranks,strict=True)}


def errors(base, test, labels):
    old = fsum(abs(base[k]-y) for k,y in labels.items())
    new = fsum(abs(test[k]-y) for k,y in labels.items())
    width = fsum(abs(test[k]-base[k]) for k in base if k not in labels)
    return dict(base=100*old/len(labels),error=100*new/len(labels),gain=100*(old-new)/len(labels),
                error_low=100*(old-new-width)/len(base),error_high=100*(old-new+width)/len(base))


def forecast(year, lag, rows, x, history):
    earlier = [y for y in history if y<year-lag]
    if len(earlier)<3:
        return None
    training = [pair for y in earlier for pair in history[y]]
    fitted, picks = {}, {}
    for name,keys in MODELS.items():
        weights = decade.fit(training,keys)
        fitted[name] = {code:fsum(weights[k]*v[k] for k in keys) for code,v in x.items()}
        picks[name] = choose(rows,fitted[name])
    return fitted,picks,len(training),max(earlier)


def canonical(w):
    return f"{w.numerator}/{w.denominator}"


def year_rows(market, year, rows, x, history):
    # Fix both sets of predictions and choices before looking at any outcome this year.
    forecasts = [forecast(year,lag,rows,x,history) for lag in (0,1)]
    labels,pct = outcomes(rows)
    history[year] = [(x[code],label) for code,label in labels.items()]
    for lag,forecast_set in enumerate(forecasts):
        if not forecast_set:
            continue
        fitted,picks,train,last = forecast_set
        for model in ("cash","gap"):
            first,second = picks["profit"],picks[model]
            yield dict(market=market,year=year,lag=lag,model=model,train=train,last=last,
                       formed=len(rows),scored=len(labels),groups=len({r["industry"] for r in rows}),
                       members=signature(r["code"]+"="+r["industry"] for r in rows),
                       observations=signature(labels),
                       picks=signature(k+"="+canonical(first[k])+","+canonical(second[k]) for k in x),
                       **errors(fitted["profit"],fitted[model],labels),
                       **decisions(first,second,pct))


def score(panel):
    annual = defaultdict(list)
    for row in panel:
        annual[row["market"],row["year"]].append(row)
    if annual.keys()!={(m,y) for m in source.MARKETS for y in source.YEARS}:
        raise ValueError("Missing or extra markets or years")
    scores = []
    for market in source.MARKETS:
        history = {}
        for year in source.YEARS:
            rows,x = form(annual[market,year])
            scores.extend(year_rows(market,year,rows,x,history))
    return scores


def compare(expected, stream):
    audit = csv.DictReader(stream,strict=True)
    if not expected or list(expected[0])!=audit.fieldnames:
        raise ValueError("Unexpected audit columns")
    for left,right in zip(expected,audit,strict=True):
        if None in right or None in right.values():
            raise ValueError("Incomplete audit")
        for k,v in left.items():
            if isinstance(v,float):
                got = float(right[k])
                same = isfinite(got) and isfinite(v) and abs(got-v)<=1e-9
            else:
                same = str(v)==right[k]
            if not same:
                raise ValueError(f"Independent calculation disagrees on {k}")
    return [{k:v for k,v in row.items() if k not in PRIVATE} for row in expected]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cn",type=Path,help="Frozen annual A-share cash directory")
    parser.add_argument("selection",type=Path,help="US additional sample selection.json")
    parser.add_argument("us",type=Path,help="Verified original filing panel CSV")
    parser.add_argument("kr",type=Path,help="Verified Korean statements CSV")
    parser.add_argument("new",type=Path,help="New private comparison CSV or, with --audit, annual JSON")
    parser.add_argument("--audit",type=Path,help="Independent profit-ranks audit CSV")
    args = parser.parse_args()
    dest = args.new.resolve()
    if (dest.exists() or args.new.absolute()!=dest or any(git_marker(p) for p in dest.parents)
            or dest.is_relative_to(args.cn.resolve())):
        parser.error("Use a new file outside checkouts and the original annual directory")
    rows = source.prepared(args.cn,args.selection,args.us,args.kr)
    if args.audit:
        with args.audit.open(newline="",encoding="utf-8") as stream:
            summary = compare(score(rows),stream)
    with open(dest,"x",encoding="utf-8",newline="",opener=lambda p,f:os.open(p,f,0o600)) as output:
        if args.audit:
            print(json.dumps(summary,allow_nan=False,indent=2),file=output)
        else:
            source.write(rows,output)


if __name__=="__main__":
    main()
