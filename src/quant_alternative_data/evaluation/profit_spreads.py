"""Next-year earnings spreads and accounting losses in the original industry pairs."""
import argparse
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
from statistics import median

from ..paths import PROFIT_PAIRS, PROFIT_SPREADS
from ..storage import outside
from . import profit_inputs as source, profit_pairs as pairs
from .audit_values import signature, verify

PP = pairs.PP
LEVELS = (PP, 5*PP, 10*PP)
FIELDS = ("year", "main", "positive", "leads", "totals", "median2", "losses",
          "profitable", "smaller", "larger")


@dataclass(frozen=True, slots=True)
class Match:
    high: str
    peer: str
    cash_lead: int
    positive: bool
    cash_result: int | None
    peer_result: int | None
    cell: int  # row-major, higher cash first. Loss, nonloss, missing.

    @property
    def difference(self):
        if self.cash_result is None or self.peer_result is None:
            return None
        return self.cash_result - self.peer_result

    def line(self):
        def show(v):
            return "null" if v is None else str(v)
        return "|".join(map(show,(self.high,self.peer,self.cash_lead,int(self.positive),
                                  self.cash_result,self.peer_result,self.cell)))


def category(firm):
    if (firm.loss is None) != (firm.future is None):
        raise ValueError("Missing original sign")
    return 2 if firm.future is None else int(not firm.loss)


def matches(firms):
    for a,b in pairs.main_pairs(firms,cash_floor=3*PP):
        high,peer = firms[a],firms[b]
        yield Match(a,b,high.cash-peer.cash,high.profit>0,high.future,peer.future,
                    3*category(high)+category(peer))


def loss_limits(counts):
    """Fewest and most extra losses at the peer, retaining every known side."""
    high, peer = sum(counts[:3]), sum(counts[::3])
    return [peer-high-sum(counts[6:]), peer-high+sum(counts[2::3])]


def cap(value, limit):
    return max(-limit,min(value,limit))


def measure(rows):
    main = [0]*6
    cells = [0]*9
    for r in rows:
        main[pairs.state(r.cash_result,r.peer_result)] += 1
        cells[r.cell] += 1
    return main,cells


def tails(values, limit):
    return [sum(v>=limit for v in values), sum(v<=-limit for v in values)]


def sensitivity(rows, floor):
    group = [r.difference for r in rows if r.cash_lead>=floor]
    known = [v for v in group if v is not None]
    sides = tails(known,PP)
    return [*sides, len(known)-sum(sides), len(group)-len(known)]


def annual(year, rows):
    fixed = [r for r in rows if r.cash_lead>=5*PP]
    known = [v for r in fixed if (v:=r.difference) is not None]
    main,losses = measure(fixed)
    positive,profitable = measure(r for r in fixed if r.positive)
    # Twice the median preserves half-micro-unit differences for even samples.
    middle = int(2*median(known)) if known else None
    return dict(year=year,main=main,positive=positive,leads=[tails(known,x) for x in LEVELS],
                totals=[sum(known)]+[sum(cap(v,x) for v in known) for x in LEVELS],
                median2=middle,losses=losses,profitable=profitable,
                smaller=sensitivity(rows,3*PP), larger=sensitivity(rows,7*PP),
                limits=[loss_limits(losses),loss_limits(profitable)],
                ledger=signature(r.line() for r in rows))


def components(delta):
    return (1, 100*(int(delta>=PP)-int(delta<=-PP)), delta, cap(delta,5*PP))


def omissions(periods):
    """Subtract each issuer's pair in every year it appeared. Never match again."""
    counts = Counter()
    books = []
    for rows in periods:
        impacts = {}
        total = [0]*4
        for r in rows:
            if r.cash_lead < 5*PP:
                continue
            delta = r.difference
            impact = components(delta) if delta is not None else (0,0,0,0)
            for code in (r.high, r.peer):
                if code in impacts:
                    raise ValueError("Repeated member")
                impacts[code] = impact
                counts[code] += 1
            total = [x+y for x,y in zip(total, impact, strict=True)]
        books.append((total,impacts))

    def one(code):
        score = [Fraction() for _ in range(3)]
        for (n,*sums),results in books:
            known,*removed = results.get(code,(0,0,0,0))
            if n==known:
                return [None]*3
            for i,scale in enumerate((1,PP,PP)):
                score[i] += Fraction(sums[i]-removed[i],scale*(n-known))
        return [v/len(books) for v in score]

    extrema = pairs.spread(one(code) for code in counts) if counts else dict(min=[None]*3,max=[None]*3)
    return dict(issuers=len(counts),repeated=sum(n>1 for n in counts.values()),**extrema)


def market(periods):
    rows = [annual(y,group) for y,group in zip(pairs.YEARS,periods,strict=True)]
    return dict(rows=rows,omit=omissions(periods))


def release(study, audit, previous):
    verify(study,audit)
    if set(study)!=set(source.MARKETS) or set(study)!=set(previous):
        raise ValueError("Unexpected market sample")
    public = {}
    for m,s in study.items():
        rows = []
        for r,old in zip(s["rows"],previous[m]["rows"],strict=True):
            for k in ("year","main","positive"):
                verify(r[k],old[k])
            rows.append({k:r[k] for k in FIELDS})
        public[m] = dict(rows=rows,omit={k:s["omit"][k] for k in ("issuers","repeated","min","max")})
    return public


def calculate(panel, previous, audit):
    series = json.loads(PROFIT_PAIRS.read_bytes())
    sealed = json.loads(PROFIT_SPREADS.read_bytes())
    book = pairs.read(source.frozen(outside(panel), series["panel"]))
    original = json.loads(source.frozen(outside(previous), sealed["pairs"]))
    study = {m:market([list(matches(book[m,y])) for y in pairs.YEARS]) for m in source.MARKETS}
    return release(study,json.loads(outside(audit).read_bytes()),original)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path, help="Frozen profit-ranks CSV")
    parser.add_argument("previous", type=Path, help="Original profit-pairs annual JSON")
    parser.add_argument("audit", type=Path, help="Corresponding private Java profit-spreads JSON")
    try:
        report = calculate(**vars(parser.parse_args()))
    except (ValueError, KeyError, OSError, ArithmeticError, TypeError) as err:
        parser.error(f"Cannot verify the profit differences ({type(err).__name__})")
    print(json.dumps(report,allow_nan=False,separators=(",",":")))


if __name__ == "__main__":
    main()
