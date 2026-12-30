"""Optional independent NumPy check on the frozen pairs. Read only, no issuer output."""
import argparse
import json
from pathlib import Path
import subprocess
import unittest

import numpy as np

from src.quant_alternative_data.evaluation import profit_pairs as pairs, profit_inputs as source
from src.quant_alternative_data.paths import PROFIT_PAIRS
from src.quant_alternative_data.storage import outside

POINT = 10_000


def matrix(series):
    """Columns are signs of original results, -1 for unknown, 0 for loss, 1 otherwise."""
    codes = np.where(series == -1, 2, series)
    return np.bincount(3*codes[:,0]+codes[:,1],minlength=9).tolist()


def draws(values, threshold):
    known = values[np.isfinite(values)]
    up = np.count_nonzero(known >= threshold)
    down = np.count_nonzero(known <= -threshold)
    return [up, down, len(known)-up-down, len(values)-len(known)]


def observe(data, signals):
    # Share the prior matcher and millionths, not the new comparison code.
    groups = pairs.groups(data)
    fixed = [edge for group in groups for edge in pairs.match(group, POINT)]
    ids = np.array(fixed).reshape(-1,2)
    profit, cash, future = (np.array([[getattr(data[a],k),getattr(data[b],k)] for a,b in fixed],
                                    dtype=float).reshape(-1,2) for k in ('profit','cash','future'))
    signs = np.array([[signals[a],signals[b]] for a,b in fixed],dtype=int).reshape(-1,2)
    mask = profit[:,0] < profit[:,1]
    lead = cash[:,0] - cash[:,1]
    main = mask & (lead >= 5*POINT)
    positive = main & (profit[:,0] > 0)
    delta = future[:,0] - future[:,1]
    known = main & np.isfinite(delta)
    v = delta[known].astype(np.int64)
    caps = np.array([1,5,10],dtype=np.int64)*POINT
    capped = np.clip(v[:,None], -caps, caps)
    r = dict(
        leads=[draws(v,t)[:2] for t in caps],
        totals=[int(v.sum())]+capped.sum(axis=0).tolist(),
        median2=int(np.median(v)*2) if v.size else None,
        losses=matrix(signs[main]),profitable=matrix(signs[positive]),
        smaller=draws(delta[mask & (lead>=3*POINT)],POINT),
        larger=draws(delta[mask & (lead>=7*POINT)],POINT))
    # Recreate both member status counts using raw availability, not published percentages.
    for k,selection in (('main',main),('positive',positive)):
        x,y = future[selection].T
        absent = np.isnan(x).astype(int)+2*np.isnan(y).astype(int)
        slots = np.select([absent>0,x>y,x<y],[2+absent,0,1],default=2)
        r[k] = np.bincount(slots,minlength=6).tolist()
    scores = np.column_stack((100*np.sign(v)*(np.abs(v)>=POINT),v/POINT,capped[:,1]/POINT))
    return r,(ids[main],ids[known],scores)


def check(panel, report):
    raw = source.frozen(outside(panel),json.loads(PROFIT_PAIRS.read_bytes())["panel"])
    book = pairs.read(raw)
    signals = {k:{} for k in book}
    for r in source.csv_rows(raw,source.HEADER):
        v = r['future']
        signals[r['market'],int(r['year'])][r['code']] = -1 if not v else int(float(v)>=0)
    proof = json.loads(outside(report).read_bytes())
    count = 0
    for m in source.MARKETS:
        years = []
        for y,row in zip(pairs.YEARS,proof[m]['rows'],strict=True):
            values, data = observe(book[m,y],signals[m,y])
            if row != dict(year=y,**values):
                raise ValueError(f"Annual difference for {m} in {y}")
            years.append(data)
            count += len(data[0])
        ids, times = np.unique(np.concatenate([g[0] for g in years]),return_counts=True)
        target = proof[m]['omit']
        if target['issuers']!=len(ids) or target['repeated']!=np.count_nonzero(times>1):
            raise ValueError("Different number of issuers")
        # Compute retained pairs for every deleted identifier by a boolean mask.
        drops=[]
        for code in ids:
            drops.append(np.mean([scores[(known!=code).all(axis=1)].mean(axis=0)
                                  for _,known,scores in years],axis=0))
        for k,f in [('min',np.min),('max',np.max)]:
            if not np.allclose(f(drops,axis=0),target[k],atol=1e-9,rtol=0):
                raise ValueError("Issuer omission disagrees")
    print("NumPy",np.__version__,"verified",count,"pairs across",len(proof)*len(pairs.YEARS),"market-years")


class Reference(unittest.TestCase):
    def test_inclusive_cutoffs_both_signs_and_every_missing_state(self):
        self.assertEqual(draws(np.array([np.nan,-10000,10000,-9999,0]),10000),[1,1,2,1])
        self.assertEqual(matrix(np.array([[a,b] for a in (-1,0,1) for b in (-1,0,1)])),[1]*9)

    def test_extreme_and_small_losses(self):
        values = {
            "A":pairs.Firm("S",1,30000,-100),
            "B":pairs.Firm("S",2,0,0),
            "C":pairs.Firm("S",60000,80000,0),
            "D":pairs.Firm("S",60001,0,110000),
            "E":pairs.Firm("S",100000,1,None)}
        r,_=observe(values,dict(A=0,B=1,C=0,D=1,E=-1))
        self.assertEqual(r["totals"],[-110000,-10000,-50000,-100000])
        self.assertEqual(r["profitable"],[0,1,0,0,0,0,0,0,0])
        self.assertEqual(r["smaller"],[0,1,1,0])

    def test_conditional_outcomes_on_generated_groups(self):
        from src.quant_alternative_data.evaluation import profit_spreads
        rng = np.random.default_rng(483)
        for _ in range(300):
            firms, flags = {}, {}
            for i in range(int(rng.integers(0,50))):
                p = int(rng.integers(-15,60))*1000
                cash = int(rng.integers(-6,14))*10000
                future = rng.choice([None,0,1,-1,10000,-50000,200000,-12345])
                flag = None if future is None else future<0
                firms[str(i)] = pairs.Firm(str(i%2),p,cash,future,flag)
                flags[str(i)] = -1 if future is None else int(not flag)
            expected,_ = observe(firms,flags)
            data = profit_spreads.annual(2024,list(profit_spreads.matches(firms)))
            self.assertEqual(expected,{k:data[k] for k in expected})

    def test_published_years_and_missing_bounds(self):
        # Expand all nine cell counts to observations. Assign every unknown outcome
        # directly before comparing rates, independent of the site's count formulas.
        program = """
        import {switches,series,years,markets} from './docs/spread-model.mjs';
        console.log(JSON.stringify(markets.map(m=>[series(m),
          [false,true].map(a=>[null,...years].map(y=>switches(series(m,y),a)))])));
        """
        records = json.loads(subprocess.check_output(
            ['node','--input-type=module','-e',program],cwd=Path(__file__).resolve().parents[1]))
        self.assertEqual(len(records),3)
        for rows,calculated in records:
            self.assertEqual(len(rows),6)
            for field,stats in zip(('profitable','losses'),calculated,strict=True):
                yearly=[]
                for r in rows:
                    entries=np.repeat(np.indices((3,3)).reshape(2,-1).T,r[field],axis=0)
                    high,peer=entries.T
                    keep=(entries!=2).all(axis=1)
                    def gap(a,b):
                        return 100*(b.astype(int)-a.astype(int)).mean()
                    yearly.append([gap(high[keep]==0,peer[keep]==0),
                                   gap(high!=1,peer==0),gap(high==0,peer!=1)])
                actual=[[o[k] for k in ('gap','low','highEnd')] for o in stats]
                np.testing.assert_allclose([np.mean(yearly,axis=0),*yearly],actual,rtol=0,atol=1e-10)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("panel",type=Path)
    p.add_argument("report",type=Path)
    args=p.parse_args()
    check(args.panel,args.report)
