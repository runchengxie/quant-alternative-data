from unittest import TestCase
from src.quant_alternative_data.evaluation import decade as d


class Decade(TestCase):
    def test_no_future_versions_or_blind_names(self):
        rows = [(s, "20201231", "20210301", when, 10, 0, 1)
                for s, when in [('a', '20210531'), ('b', '20210601'), ('c', None),
                                ('d', '20210301'), ('d', '20210401'), ('e', '20210501')]]
        self.assertEqual(d.accounts(rows, {'e'}), {(2020, 'a'): (10, 0, 1)})

    def test_ties_and_industry_projection(self):
        self.assertEqual(d.ranks([2, 1, 2]), [2.5, 1, 2.5])
        rows = [dict(industry=i//5, x=i, y=i%3) for i in range(10)]
        v = d.residuals(rows, 'y', ('x', 'x'))
        self.assertAlmostEqual(sum(v[:5]), 0)
        self.assertAlmostEqual(sum(v[5:]), 0)
        self.assertAlmostEqual(d.dot(v, d.ranks(list(range(10)))), 0)
        self.assertIsNone(d.correlation([0, 0], [1, 2]))

    def test_missing_expenses_and_exits_never_zero_filled(self):
        symbols = list('abcdefg')
        market = {s: (10, 3, 12) for s in symbols}
        book = {(y, s): (100, 10, 1) for y in [2018, 2019, 2020] for s in symbols}
        book[2018, 'f'] = (100, None, 1)
        book[2020, 'a'] = (100, 0, 1)
        prices = {key: dict.fromkeys(symbols, 10) for key in ('lag', 'jun', 'sep')}
        del prices['jun']['g']
        del prices['sep']['a']
        counts, rows = d.build(2020, book, market, dict.fromkeys(symbols, 'x'),
                               prices, ('jun', 'sep', None))
        self.assertEqual((counts['annual'], counts['history'], len(rows)), (7, 6, 5))
        self.assertAlmostEqual(rows[0]['stock'], .144)
        self.assertIsNone(rows[0]['sales_next'])
        self.assertIsNone(rows[0]['three_month'])
        self.assertIsNone(rows[1]['twelve_month'])

    def test_exit_failure_does_not_change_formation(self):
        rows = [dict.fromkeys(d.CONTROLS, 1) | dict(symbol=str(i), industry='x', stock=i,
                three_month=i/100) for i in range(40)]
        rows[-1]['three_month'] = None
        report = d.evaluate(rows, 'three_month')
        self.assertEqual((report['leg'], report['missing_high']), (8, 1))
        self.assertAlmostEqual(report['high'], .35)
        self.assertAlmostEqual(report['spread']-report['stress'], .01)

    def test_duplicate_market_key_stops(self):
        with self.assertRaises(ValueError):
            d.unique([('x', 1), ('x', 1)])

    def test_quality_is_independent_of_rd(self):
        names = list("abcde")
        book = {(y, k): (100, None, -2) for k in names for y in (2020, 2021, 2022)}
        assets = {key: (50,) for key in book}
        flows = {key: (3,) for key in book}
        prices = {d: dict.fromkeys(names, 10) for d in ("lag", "j", "s")}
        _, rows = d.build(2021, book, dict.fromkeys(names, (1, 1, 9)), dict.fromkeys(names, "i"),
                          prices, ("j", "s", None), (flows, assets))
        self.assertAlmostEqual(rows[0]["quality"], .1)
        self.assertAlmostEqual(rows[0]["roa_next"], -.04)
        self.assertEqual(len(rows), 5)

    def test_forward_only_uses_previous_labels(self):
        rows = [dict.fromkeys(d.CONTROLS, 1) | dict(industry="i", stock=i, sales_next=i)
                for i in range(50)]
        history = []
        for _ in range(3):
            self.assertIsNone(d.forward(history, rows, "sales_next", "stock", "intensity"))
        for row in rows:
            row["sales_next"] *= -1
        result = d.forward(history, rows, "sales_next", "stock", "intensity")
        self.assertEqual(result["years_trained"], 3)
        self.assertLess(result["improvement"], 0)
