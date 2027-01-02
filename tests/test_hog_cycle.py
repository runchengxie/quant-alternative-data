from datetime import date, timedelta
from unittest import TestCase

from src.quant_alternative_data.evaluation.hog_cycle import (
    FIRMS, event, operating, portfolio, quotes, replay, summarize,
)


class HogCycleTests(TestCase):
    def setUp(self):
        self.days = [(date(2024, 1, 1) + timedelta(days=i)).isoformat() for i in range(210)]
        self.market = {d: (100, 100 + i % 3, 103, 99) for i, d in enumerate(self.days)}
        self.stock = {d: (100, 100 + i % 5, 105, 99) for i, d in enumerate(self.days)}

    def calc(self, index=150, strict=True):
        return event(self.days, self.market, self.stock, self.days[index], strict, .002)

    def test_no_wrap_and_no_partial_end(self):
        self.assertEqual(self.calc(0)['excluded'], 'index_boundary')
        self.assertEqual(self.calc(140, False)['excluded'], 'index_boundary')
        self.assertEqual(len(self.calc(140)['ar']), 41)
        self.assertEqual(self.calc(189)['excluded'], 'index_boundary')
        self.assertEqual(len(self.calc(188)['sar']), 41)

    def test_pre_listing_and_missing_day(self):
        del self.stock[self.days[0]]
        self.assertEqual(self.calc(0)['excluded'], 'before_series')
        del self.stock[self.days[130]]
        self.assertEqual(self.calc()['excluded'], 'missing_stock_session')

    def test_exit_day_counted_once(self):
        self.stock[self.days[151]] = (80, 100, 100, 80)
        self.stock[self.days[152]] = (101, 104, 105, 99)
        result = self.calc()
        self.assertEqual(result['day'], self.days[151])
        self.assertEqual(self.calc(strict=False)['day'], self.days[150])
        self.assertAlmostEqual(result['trade']['net'], .298)
        self.assertAlmostEqual(result['trade']['next_open'], 101/80 - 1)
        self.assertEqual(result['car']['reaction'], sum(result['ar'][20:22]))
        self.assertAlmostEqual(sum(result['car'].values()), sum(result['ar']))
        self.stock[self.days[152]] = (94, 104, 105, 93)
        self.assertEqual(result['trade']['net'], self.calc()['trade']['net'])

    def test_price_lock_kept_for_reaction_not_trade(self):
        self.stock[self.days[151]] = (110,)*4
        row = dict(kind='预增', **self.calc())
        group = summarize([row])['groups']['预增']
        self.assertEqual(group['car']['reaction']['n'], 1)
        self.assertEqual(group['trade']['gross']['n'], 0)

    def test_multiple_metrics_on_one_date(self):
        a = dict(NOTICE_DATE=self.days[150], PREDICT_TYPE='预增', PREDICT_FINANCE_CODE='004')
        b = dict(a, PREDICT_TYPE='预减', PREDICT_FINANCE_CODE='005')
        daily = {k: [[d, *v, 1] for d, v in self.stock.items()] for k in FIRMS}
        daily['csi300'] = [[d, *v, 1] for d, v in self.market.items()]
        r = replay({'wens': [a, b, a]}, daily, .002)
        self.assertEqual(r['parent_next']['groups']['预增']['n'], 1)
        self.assertEqual(r['all_metrics_next']['groups']['mixed']['n'], 1)
        with self.assertRaises(ValueError):
            quotes(daily['wens'] * 2)

    def test_two_prices_need_no_quotes_after_sale(self):
        daily = {k: [[d, *v, 1] for d, v in self.stock.items()] for k in FIRMS}
        daily['csi300'] = [[d, *v, 1] for d, v in self.market.items()]
        row = dict(NOTICE_DATE=self.days[-3], PREDICT_TYPE='预增', PREDICT_FINANCE_CODE='004')
        reports = [row, row, dict(row, NOTICE_DATE=self.days[-2])]
        result = replay({'wens': reports}, daily, .002)['parent_next']
        self.assertEqual(result['excluded']['index_boundary'], 2)
        self.assertEqual(result['two_price_gross']['n'], 1)
        self.assertAlmostEqual(result['two_price_gross']['mean'], .04)

    def test_hedge_can_help_but_trail_cash(self):
        months = [dict(month=f'2020-0{i}', SH=-.06, MY=r, hog=.1, hog_avg=10)
                  for i, r in enumerate([-.03, .01], 1)]
        study = operating(months, [dict(end='2020-03', pig_yoy=0)])
        result = study['portfolios']['2020-01']
        self.assertEqual(result['helped'], 2)
        self.assertEqual(result['beat_cash'], 1)

    def test_rank_does_not_use_future_prices(self):
        months = [dict(month=f'{2010+i//12}-{i%12+1:02d}', SH=.01, MY=0,
                       hog=0, hog_avg=i+1) for i in range(50)]
        quarters = [dict(end='2011-03', pig_yoy=.1)]
        study = operating(months, quarters)
        rotation = study['rotation']['2010-06']
        self.assertEqual(rotation['down'], rotation['processor'])
        self.assertEqual(rotation['down']['n'], 45)
        result = study['forward'][12]
        self.assertAlmostEqual(result['high']['mean'], 1.01**12 - 1)
        for r in months[37:]:
            r['hog_avg'] = .01
        self.assertEqual(result, operating(months, quarters)['forward'][12])
        self.assertAlmostEqual(portfolio([-.1, .1])['drawdown'], -.1)
        del months[5]
        with self.assertRaises(ValueError):
            operating(months, quarters)
