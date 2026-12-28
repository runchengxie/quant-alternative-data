"""Optional synthetic end-to-end regressions for cash-prices. Run outside the default dependency set."""
import csv
import io
import json
import math
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

from tests.check_cash_prices import compare, rows
from tests.test_cash_forecast import fixture, run, stream

JAR = Path("src/java/target/filing-audit.jar")


class SyntheticPrices(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)
        if any((p/".git").exists() for p in self.directory.parents):
            self.fail("Select a TMPDIR outside Git for private outputs.")

    def build(self, seed, count, case):
        rng = random.Random(seed)
        accounts = list(fixture(count))
        for row in accounts:
            if row["market"]!="CN":
                continue
            i = int(row["symbol"][3:6])
            year = row["year"]
            fields = ("ocf","profit","inventory","receivables","payables")
            row.update({key:rng.randint(-99,99) for key in fields})
            row.update(industry=str(10+i%3),assets=rng.randint(1,199))
            row["next_ocf"] = row["inventory"]+row["receivables"]+row["payables"]+rng.randint(-99,99)
            if rng.random()<.05:
                row.update(next_ocf=None,next_date="",next_assets=None)
            if case=="partial" and i%15==2:
                row["inventory"] = None
            for key in ("three_month","twelve_month"):
                row[key] = rng.random()*3-1 if rng.random()>.1 else None
                if case=="no_prices" and year==2023:
                    row[key] = None
            record = {k:row[k] for k in ("symbol","industry","three_month","twelve_month")}
            record.update(size=rng.random()+.2,sales_yield=rng.random()+.2,margin=rng.random(),
                          growth=rng.random(),momentum=rng.random())
            with (self.directory/f"cash-{year}.jsonl").open("a") as f:
                print(json.dumps(record),file=f)
        return accounts

    def audit(self, data):
        path = self.directory/"data.csv"
        path.write_text(stream(data).read())
        output = self.directory/"output.csv"
        command = ["java","-jar",str(JAR),"cash-prices",str(path),str(self.directory),str(output)]
        def call():
            return subprocess.run(command,capture_output=True,text=True)
        normal = call()
        self.assertEqual(normal.returncode,0,normal.stderr)
        self.assertEqual(normal.stdout.strip(),"Private comparisons written: 36")
        if os.name=="posix":
            self.assertEqual(output.stat().st_mode&0o077,0)
        content = output.read_text()
        expected = list(rows(path,self.directory))
        earlier = run(data)[1]
        compare(expected,io.StringIO(content),earlier)
        self.assertNotIn("689001.SH",content)
        self.assertNotIn("symbol",content)
        self.assertEqual(call().returncode,1)
        self.assertEqual(output.read_text(),content)
        for bad in (content+"extra\n",content.replace("split","total",1),
                    content.replace("gross","industry",1),content.replace("2019","2017",1)):
            with self.assertRaises(ValueError):
                compare(expected,io.StringIO(bad),earlier)
        return command,expected

    def test_prices_and_lost_exits(self):
        data = self.build(501,76,"no_prices")
        _,expected = self.audit(data)
        for row in expected:
            if row["year"]==2023:
                self.assertTrue(math.isnan(row["gross"]))
                self.assertAlmostEqual(row["adverse"],-2.01)

    def test_partial_inputs_and_private_destination(self):
        data = self.build(502,83,"partial")
        command,_ = self.audit(data)
        (self.directory/".git").mkdir()
        new = self.directory/"other.csv"
        failed = subprocess.run(command[:-1]+[str(new)],capture_output=True)
        self.assertEqual(failed.returncode,1)
        self.assertFalse(new.exists())

    def test_latest_accounts_can_be_entirely_unobserved(self):
        data = self.build(503,90,"complete")
        command,_ = self.audit(data)
        for row in data:
            if row["market"]=="CN" and row["year"]==2024:
                row.update(next_ocf=None,next_date="",next_assets=None)
        Path(command[4]).write_text(stream(data).read())
        unobserved = self.directory/"unobserved.csv"
        subprocess.run(command[:-1]+[str(unobserved)],capture_output=True,check=True)
        with Path(command[-1]).open() as a, unobserved.open() as b:
            for x,y in zip(csv.DictReader(a),csv.DictReader(b),strict=True):
                if x["year"]=="2024":
                    self.assertEqual(y["surprise_gap"],"")
                    for k in ("no_outcome_high","no_outcome_low"):
                        self.assertEqual(y[k],x["width"])
                    for k in ("no_outcome_high","no_outcome_low","surprise_gap"):
                        del x[k],y[k]
                self.assertEqual(x,y)


if __name__=="__main__":
    unittest.main()
