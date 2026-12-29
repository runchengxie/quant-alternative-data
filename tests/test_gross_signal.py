from dataclasses import replace
from fractions import Fraction
import unittest

from src.quant_alternative_data.evaluation import gross_signal as gs


def item(main=10, other=5, later_main=12, later_other=5, assets=100, later_assets=100,
         industry="A", stable=True, strict=False):
    return gs.Pair(gs.Accounts(main, other, assets), gs.Accounts(later_main, later_other, later_assets),
                   industry, stable, strict)


class GrossProfitSignalTest(unittest.TestCase):
    def test_both_signals_are_formed_from_the_earlier_group_only(self):
        r = item()
        other = item(later_main=1000, later_assets=10000)
        self.assertEqual(gs.point(r)[:2], (15, 10))
        self.assertEqual(gs.point(r)[:2], gs.point(other)[:2])
        self.assertNotEqual(gs.point(r)[2], gs.point(other)[2])
        with self.assertRaises(ValueError):
            gs.point(item(assets=0))
        with self.assertRaises(ValueError):
            gs.point(item(later_assets=-2))
        with self.assertRaises(ValueError):
            gs.point(r, "unexpected")

    def test_change_denominator_or_target_but_never_rewrite_the_predictor(self):
        pair = item(later_assets=200)
        self.assertEqual(gs.point(pair), (15, 10, Fraction(17, 2)))
        self.assertEqual(gs.point(pair, "fixed"), (15, 10, 17))
        self.assertEqual(gs.point(pair, "main"), (15, 10, 6))
        self.assertEqual(gs.loss([gs.point(pair)])["gain"], 5)
        self.assertEqual(gs.loss([gs.point(pair, "fixed")])["gain"], -5)

    def test_negative_contribution_and_exact_ties(self):
        a = item(main=20, other=-5, later_main=20, later_other=-2)
        b = item(main=20, other=0, later_main=21, later_other=1)
        c = item(main=21, other=6, later_main=27, later_other=0)
        rows = [a, b, c]
        s = gs.summarize(rows)
        self.assertEqual(s["signs"], [1, 1, 1])
        self.assertEqual(s["positive"]["gain"], -6)
        self.assertEqual(s["negative"]["gain"], 1)
        self.assertEqual(s["total"]["counts"], [1, 1, 1])
        self.assertAlmostEqual(s["total"]["gain"], -5/3, places=5)
        self.assertEqual(s["total"]["median"], 0)
        self.assertEqual(s["industry"]["eligible"], 3)
        self.assertIsNone(s["industry"]["rank"])
        self.assertIsNone(s["strict"])
        self.assertEqual(gs.loss([(Fraction(5, 7),Fraction(1, 7), Fraction(3, 7))])["counts"], [0, 1, 0])

    def test_tied_ranks_and_sparse_industries(self):
        self.assertEqual(gs.midrank([1,2,2,3]), [0,50,50,100])
        rows = [item(main=i+1,other=10-2*i,later_main=i+1,later_other=0,
                     industry=str(sector),strict=sector<2,stable=sector<5)
                for sector in range(10) for i in range(5)]
        missing = [item(industry=None),item(industry="X"),item(industry="X")]
        s = gs.summarize(rows+missing)
        self.assertEqual(s["industry"]["groups"],10)
        self.assertEqual(s["industry"]["eligible"],50)
        self.assertEqual(s["industry"]["rank"]["gain"],60)
        self.assertEqual(s["industry"]["equal_weight"],60)
        self.assertEqual(s["industry"]["missing"],1)
        self.assertEqual(s["strict"]["n"],10)
        self.assertEqual(s["unchanged"]["n"],28)
        self.assertEqual(s["omit"]["groups"],11)
        self.assertNotIn("X", str(s))
        self.assertIsNone(gs.summarize(rows[:-1])["industry"]["rank"])
        smaller = [replace(r, industry="A") for r in rows]
        self.assertIsNone(gs.summarize(smaller)["industry"]["rank"])
        self.assertIsNone(gs.summarize([])["total"])
