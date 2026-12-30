import itertools
import json
from pathlib import Path
import unittest

from src.quant_alternative_data.evaluation import profit_pairs as pairs, profit_spreads as gaps


def item(i, cash, peer, lead=5, positive=True):
    def state(x):
        return 2 if x is None else int(x >= 0)
    return gaps.Match('A'+str(i), 'B'+str(i), lead*pairs.PP, positive,
                      cash, peer, state(cash)*3+state(peer))


class ProfitSpreads(unittest.TestCase):
    def test_gap_is_between_firms_not_own_growth(self):
        q = pairs.PP
        rows = [item(1,q,0), item(2,3*q,4*q), item(3,500,500), item(4,-q,-q-1),
                item(5,12*q,0), item(6,0,7*q), item(7,8*q,8*q+1)]
        r = gaps.annual(2021, rows)
        self.assertEqual(r['main'], [3,3,1,0,0,0])
        self.assertEqual(r['leads'], [[2,2],[1,1],[1,0]])
        self.assertEqual(r['totals'], [5*q,0,0,3*q])
        self.assertEqual(r['median2'],0)
        self.assertEqual(r['losses'], [1,0,0,0,6,0,0,0,0])

    def test_nested_rules_reuse_existing_order_and_thresholds(self):
        rows = [item(1,3,-8,3), item(2,20000,0,4), item(3,0,10000,5,False), item(4,None,-23,7)]
        r = gaps.annual(2021,rows)
        self.assertEqual(r['smaller'],[1,1,1,1])
        self.assertEqual(r['larger'],[0,0,0,1])
        self.assertEqual(r['main'],[0,1,0,1,0,0])
        self.assertEqual(r['positive'],[0,0,0,1,0,0])
        self.assertEqual(r['profitable'],[0,0,0,0,0,0,1,0,0])
        self.assertEqual(r['median2'],-20000)
        self.assertNotEqual(gaps.annual(2021,rows[:-1])['ledger'],r['ledger'])

    def test_no_observation_is_not_a_zero_gap(self):
        rows = [item(1,None,None), item(2,0,None), item(3,None,-7)]
        r = gaps.annual(2019,rows)
        self.assertIsNone(r['median2'])
        self.assertEqual(r['totals'],[0,0,0,0])
        self.assertEqual(r['losses'],[0,0,0,0,0,1,1,0,1])
        self.assertEqual(gaps.omissions([rows])['min'],[None]*3)

    def test_accounting_loss_precedes_rounding(self):
        raw = ','.join(pairs.source.HEADER)+'\n'+''.join(
            f'{m},{y},{i},A,{p},{c},0,{f}\n'
            for m in pairs.source.MARKETS for y in pairs.source.YEARS
            for i,p,c,f in [('A',.04,.15,-1e-8),('B',.05,.10,0),('C',.1,0,1),
                            ('D',.2,0,1),('E',.3,0,1)])
        matched = list(gaps.matches(pairs.read(raw)['CN',2022]))
        self.assertEqual(len(matched),1)
        self.assertEqual(matched[0].cell,1)
        self.assertEqual(matched[0].difference,0)
        self.assertEqual(matched[0].cash_lead,50000)

    def test_omissions_remove_both_sides_across_years_without_redistribution(self):
        a,b,c = item(1,120000,0),item(2,0,20000),item(3,0,0)
        results = gaps.omissions([[a,b],[a,c]])
        self.assertEqual(results['issuers'],6)
        self.assertEqual(results['repeated'],2)
        self.assertEqual(results['min'],[-50.0,-1.0,-1.0])
        self.assertEqual(results['max'],[75.0,9.0,3.75])
        with self.assertRaises(ValueError):
            gaps.omissions([[a,a]])
        self.assertEqual(gaps.omissions([[a],[b,c]])['max'],[None]*3)

    def test_incomplete_pair_boundaries_retain_the_observed_side(self):
        # Pairwise additivity makes this exhaustive over all nine observation patterns.
        for a,b in itertools.product((-5,0,None),repeat=2):
            known = gaps.annual(2019,[item(1,a,b)])['losses']
            low,high = gaps.loss_limits(known)
            choices = lambda x: (-1,1) if x is None else (x,)
            options = [int(y<0)-int(x<0) for x,y in itertools.product(choices(a),choices(b))]
            self.assertEqual((min(options),max(options)), (low,high))

    def test_annual_counts_and_private_checks_cannot_drift(self):
        periods = [[item(1,1,2),item(2,3,2)] for _ in pairs.YEARS]
        report = {m:gaps.market(periods) for m in pairs.source.MARKETS}
        first = {m:dict(rows=[{k:r[k] for k in ('year','main','positive')} for r in report[m]['rows']])
                 for m in report}
        audit=json.loads(json.dumps(report))
        result=gaps.release(report,audit,first)
        self.assertNotIn('ledger',json.dumps(result))
        audit['CN']['rows'][0]['ledger']='wrong'
        with self.assertRaises(ValueError):
            gaps.release(report,audit,first)
        first['US']['rows'][1]['main']=[0]*6
        with self.assertRaises(ValueError):
            gaps.release(report,report,first)

    def test_former_pair_result_is_pinned_and_new_file_is_external(self):
        self.assertTrue(Path(gaps.PROFIT_SPREADS).is_file())
        pin=json.loads(gaps.PROFIT_SPREADS.read_bytes())
        self.assertEqual(pin['pairs'],'60b1130845ff4dd8bf3dd03aebf92c54244ede0bbf36ed1a8e76b3eaba1cb21f')
        with self.assertRaises(ValueError):
            gaps.calculate(gaps.PROFIT_SPREADS,gaps.PROFIT_SPREADS,gaps.PROFIT_SPREADS)
