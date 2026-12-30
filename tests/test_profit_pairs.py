"""Synthetic contests, including cases in which greedily taking the nearest pair fails."""
import copy
import json
from itertools import combinations_with_replacement
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import profit_pairs as pairs
from src.quant_alternative_data.evaluation import profit_inputs


def exhaustive(rows, cap):
    if not rows:
        yield ()
        return
    yield from exhaustive(rows[1:], cap)
    for i, right in enumerate(rows[1:], start=1):
        if right[0] - rows[0][0] <= cap:
            for order in exhaustive(rows[1:i] + rows[i+1:], cap):
                yield ((rows[0], right),) + order


def synthetic():
    return {
        "A": pairs.Firm("S", -1, 50000, 3),
        "B": pairs.Firm("S", 0, 0, 1),
        "C": pairs.Firm("S", 40000, 150000, None),
        "D": pairs.Firm("S", 50000, 50000, 0),
        "E": pairs.Firm("S", 90000, 0, 2),
        "F": pairs.Firm("S", 90000, 60000, 1),
        "G": pairs.Firm("T", -1, 0, 0),
    }


class ProfitPairsTests(unittest.TestCase):
    def test_solver_against_every_possible_pair_set(self):
        for n in range(8):
            for xs in combinations_with_replacement((0, 1, 2, 4), n):
                rows = [(x, str(i)) for i,x in enumerate(xs)]
                for cap in (0, 1, 3):
                    def objective(edges):
                        return (-len(edges), sum(b[0]-a[0] for a,b in edges), edges)
                    best = min(exhaustive(rows, cap), key=objective)
                    expected = [(a[1],b[1]) for a,b in best]
                    self.assertEqual(expected, pairs.match(reversed(rows), cap))

    def test_sides_ties_boundary_and_dropped_industry(self):
        rows = synthetic()
        public, private = pairs.annual(2024, rows)
        self.assertEqual((6, [2, 3, 3], 1),
                         (public["eligible"], public["paired"], public["equal"]))
        self.assertEqual([1,0,0,1,0,0], public["main"])
        self.assertEqual([1,0,0,0,0,0], public["narrow"])
        self.assertEqual([0,0,0,1,0,0], public["large"])
        self.assertEqual(public["main"], private["sectors"]["S"])
        self.assertEqual(public["other"], public["narrow"])
        rows["C"] = pairs.Firm("S", 40000, 150000, 0)
        rows["B"] = pairs.Firm("S", 0, 50001, None)
        updated, audit = pairs.annual(2024, rows)
        self.assertEqual([0,0,1,0,0,0], updated["main"])
        self.assertEqual([0]*6, updated["agree"])
        self.assertEqual(updated["main"], updated["any"])
        self.assertEqual(private["pairs"], audit["pairs"])
        self.assertNotEqual(private["states"], audit["states"])

    def test_outcomes_and_bounds(self):
        examples = [(2,1),(1,2),(1,1),(None,1),(1,None),(None,None)]
        self.assertEqual(list(range(6)), [pairs.state(*x) for x in examples])
        self.assertEqual((50,25,75), pairs.summary([1]*6))
        self.assertEqual((None,0,100), pairs.summary([0,0,0,1,0,0]))
        self.assertEqual((None,None,None), pairs.summary([0]*6))
        self.assertEqual([75,75,75], pairs.average([[1,0,0,0,0,0],[5,5,0,0,0,0]]))
        self.assertEqual([None]*3, pairs.average([[0]*6,[1]*6]))

    def test_agree_and_no_rematching(self):
        rows = synthetic()
        rows["B"] = pairs.Firm("S", 0, 100000, 1)
        rows["A"] = pairs.Firm("S", -1, 50000, None)
        public, _ = pairs.annual(2024, rows)
        self.assertEqual([0,0,0,0,1,0], public["agree"])
        self.assertEqual([0,0,0,1,0,0], public["main"])

    def test_panel_rejects_omissions_duplicates_and_nonfinite(self):
        data = ",".join(profit_inputs.HEADER) + "\n"
        for m in profit_inputs.MARKETS:
            for y in profit_inputs.YEARS:
                data += f"{m},{y},X,S,0.0078125,0.0234375,0.015625,\n"
        self.assertEqual(pairs.Firm("S",7812,23438,None),pairs.read(data)["CN",2024]["X"])
        for bad in (data.rsplit("\n",2)[0],data+data.splitlines()[1],data.replace(",X,",",X|,"),
                    data.replace(",S,",",,"),data.replace("0.0078125","nan")):
            with self.assertRaises(ValueError):
                pairs.read(bad)

    def test_audit_rejects_unverified_membership_or_changed_input(self):
        with TemporaryDirectory() as d:
            f = Path(d)/"panel.csv"
            f.write_text("different")
            with self.assertRaises(ValueError):
                pairs.calculate(f, f)
        book = {(m,y): synthetic() for m in profit_inputs.MARKETS for y in pairs.YEARS}
        check = pairs.study(book)
        other = copy.deepcopy(check)
        other["CN"][0]["audit"]["pairs"] = ""
        formed = {m:[6]*6 for m in profit_inputs.MARKETS}
        with self.assertRaises(ValueError):
            pairs.release(check, other, formed)
        with self.assertRaises(ValueError):
            pairs.release(check, check, {**formed,"CN":[7]*6})
        result = pairs.release(check, check, formed)
        self.assertNotIn("audit", json.dumps(result))
        self.assertEqual([None]*3, result["CN"]["industry"]["min"])
        self.assertEqual([100,50,100], result["CN"]["year"]["min"])
