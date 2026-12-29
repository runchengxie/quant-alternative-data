from dataclasses import asdict
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import duckdb
from src.quant_alternative_data.evaluation import business_pages, gross_impact as impact
from src.quant_alternative_data.evaluation.gross_signal import Accounts, Pair
from tests.check_gross_impact import verify


class GrossContributionTest(unittest.TestCase):
    def test_no_deletion_and_ties_at_the_boundary(self):
        cases = [([5,-5]+[1]*8,2,0,.8), ([5,-4]+[1]*9,2,1/11,9/11),
                 ([0]*8,8,0,0), ([-6]+[0]*9,1,-.6,0)]
        for xs,n,first,rest in cases:
            values = impact.contributions(list(map(Fraction,xs)))
            values["same_rank"] = None
            self.assertEqual(values["large"],n)
            self.assertAlmostEqual(first,values["first"],places=6)
            self.assertAlmostEqual(rest,values["rest"],places=6)
            self.assertAlmostEqual(values["first"]+values["rest"],sum(xs)/len(xs),places=5)
            with duckdb.connect(":memory:") as db:
                db.execute("create table levels(t int, m int, y int)")
                # abs(t-y)-abs(m-y) reproduces each signed observation.
                db.executemany("insert into levels values (?,?,0)",[(max(v,0),max(-v,0)) for v in xs])
                db.execute("create view grouped as select 1 as sector, 1 as members from levels")
                verify(db,values)
                with self.assertRaises(ValueError):
                    verify(db,values|{"first":1.2})
        self.assertIsNone(impact.contributions([0,0])["share"])

    def test_equal_errors_need_not_imply_identical_rank(self):
        pairs = [Pair(Accounts(i,4-2*i,100),Accounts(i,0,100),str(g),True,True)
                 for g in range(10) for i in range(5)]
        self.assertEqual(impact.describe(pairs)["same_rank"],10)
        self.assertIsNone(impact.describe(pairs[:-1])["same_rank"])
        with TemporaryDirectory() as folder:
            f = Path(folder)/"panel.json"
            part = business_pages.phase("000001")
            f.write_text(json.dumps([dict(code="000001",status="included",observation=asdict(pairs[0]))]))
            pin = sha256(f.read_bytes()).hexdigest()
            self.assertEqual(impact.inspect(f,part,{part:pin}),impact.describe(pairs[:1]))
            with self.assertRaises(ValueError):
                impact.inspect(f,part,{part:"0"*64})
            wrong = next(x for x in business_pages.PARTS if x!=part)
            with self.assertRaises(ValueError):
                impact.inspect(f,wrong,{wrong:pin})
