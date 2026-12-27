from unittest import TestCase

from src.quant_alternative_data.evaluation.decade_sensitivity import diagnostic


def sample(year, ic=0.1):
    return dict(year=year, twelve_month=dict(partial=ic, leg=10, missing_high=2, missing_low=1,
                                             high=0.2, low=0.1, spread=0.1))


class Sensitivity(TestCase):
    def test_adverse_missing_exits_and_costs(self):
        result = diagnostic([sample(2020), sample(2021, 0.2)], "twelve_month")
        self.assertAlmostEqual(result["icir"], 2.12132034)
        costs = result["costs"][2]
        self.assertEqual(costs["one_way_bps"], 25)
        self.assertAlmostEqual(costs["observed"], 0.09)
        self.assertAlmostEqual(costs["adverse"], (1.6 - 2 - 0.9 - 1)/10 - 0.01)
        self.assertEqual(result["missing_high"], 4)

    def test_missing_windows_and_constant_ic(self):
        r = diagnostic([sample(2020), dict(year=2021, twelve_month=None),
                        sample(2022)], "twelve_month")
        self.assertIsNone(r["icir"])
        self.assertEqual(r["spread_years"], [2020, 2022])
        self.assertEqual(r["no_spread_years"], [2021])
        self.assertEqual(diagnostic([], "three_month")["costs"], [])

    def test_invalid_and_duplicate_windows(self):
        with self.assertRaises(ValueError):
            diagnostic([sample(2021), sample(2021)], "twelve_month")
        with self.assertRaises(ValueError):
            diagnostic([sample(2021, float('nan'))], "twelve_month")
        broken = sample(2021)
        broken["twelve_month"]["missing_high"] = 10
        with self.assertRaises(ValueError):
            diagnostic([broken], "twelve_month")

    def test_entire_missing_leg_remains_visible(self):
        row = dict(year=2024, three_month=dict(leg=10, missing_high=10, missing_low=2))
        result = diagnostic([row], "three_month")
        self.assertEqual(result["no_spread_years"], [2024])
        self.assertEqual(result["missing_high"], 10)
        self.assertEqual(result["costs"], [])
