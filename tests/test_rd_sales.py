import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from src.quant_alternative_data.evaluation import rd_sales as study
from src.quant_alternative_data.evaluation.rd_markets import COLUMNS, YEARS, growth


def fixture(n=41):
    for market in ("US", "CN"):
        for y in YEARS:
            for i in range(n):
                name = f"company{i}"
                industry = "large" if i >= 6 else "small"
                sales = 80 + i * 2
                yield dict(zip(COLUMNS, (market, str(y), name, industry,
                    10 + (i * 9) % 19, i+2, 11, sales, 90 + i % 7, 80 + i % 11,
                    "" if i in (1, 2, 40) else 80+i+(i*y) % 11, (7*i) % 29+1 if market == "CN" else ""), strict=True))


class SalesControl(TestCase):
    def setUp(self):
        self.raw = list(fixture())
        self.data = study.cohorts(self.raw)

    def test_same_sales_path_under_fixed_intensity(self):
        row = dict(self.raw[4], sales=100, sales1=140, sales2=150, rd=1, rd1=1.4, rd2=1.5)
        sample = study.observation(row)
        self.assertAlmostEqual(sample["stock"], .01 * (1+sample["history"]))
        self.assertAlmostEqual(sample["own"], .0244)
        changed = study.observation(dict(row, rd=2, rd1=0, rd2=3000))
        self.assertEqual(sample["history"], changed["history"])
        self.assertNotEqual(sample["stock"], changed["stock"])

    def test_keep_formation_and_screen_paired_again(self):
        rows = self.data["US", 2021]
        raw = study.evaluate(self.data)
        observed = raw["US"][1]
        self.assertEqual((observed["formed"], observed["n"], observed["size"]), (41, 34, 8))
        earlier = growth(rows)[2]
        for key in ("current", "own"):
            self.assertAlmostEqual(observed[key], earlier[key])
        self.assertEqual(observed["year"], 2021)
        self.assertIsNone(observed["mae_history"])
        self.assertIsNone(observed["ps_controlled"])
        self.assertIsNotNone(raw["CN"][1]["ps_controlled"])
        modified = study.cohorts([dict(r, next_sales=100) for r in self.raw])
        other = study.evaluate(modified)["US"][1]
        self.assertEqual(other["n"], 41)
        for k in ("low_overlap", "high_overlap", "size"):
            self.assertEqual(observed[k], other[k])
        for k in ("low_overlap", "high_overlap"):
            self.assertTrue(0 <= observed[k] <= 8)

    def test_training_excludes_the_concurrent_and_intervening_years(self):
        result = study.evaluate(self.data)
        for year, row in zip(YEARS, result["CN"], strict=True):
            if year < 2022:
                self.assertIsNone(row["train_end"])
            else:
                self.assertEqual(row["train_end"], year-2)
                self.assertEqual(row["train_n"], (year-2021)*34)
                for k in study.MODELS:
                    self.assertGreaterEqual(row[k], 0)
        changed = study.cohorts([dict(r, next_sales=800) if r["year"]=="2023" else r for r in self.raw])
        late = study.evaluate(changed)["US"]
        self.assertEqual(late[4], result["US"][4])
        self.assertEqual(late[2], result["US"][2])
        self.assertNotEqual(late[3]["mae_stock"], result["US"][3]["mae_stock"])

    def test_empty_columns_and_degenerate_forecasts(self):
        collinear = study.cohorts([dict(r, ps=float(r["sales"])) if r["market"]=="CN" else r for r in self.raw])
        self.assertIsNone(study.evaluate(collinear)["CN"][1]["ps_controlled"])
        rows = study.cohorts([dict(r, next_sales="", rd=0, rd1=0, rd2=0) for r in self.raw])
        result = study.evaluate(rows)["CN"][-1]
        for key in ("current", "controlled", "history", "size", "mae_history", "train_n"):
            self.assertIsNone(result[key])
        self.assertEqual(result["n"], 0)
        all_zero = study.cohorts([dict(r, rd=0, rd1=0, rd2=0) for r in self.raw])
        row = study.evaluate(all_zero)["US"][-1]
        for key in ("current", "controlled", "size"):
            self.assertIsNone(row[key])
        self.assertAlmostEqual(row["mae_history"], row["mae_stock"])

    def test_reject_duplicates_replacements_and_invalid_amounts(self):
        for key, value in (("market","JP"), ("year","2025"), ("industry"," "), ("symbol",""),
                           ("sales",0), ("sales1","NaN"), ("rd",-1), ("rd1",""), ("next_sales",-2),
                           ("next_sales","inf"), ("ps","12"), ("rd","1e309")):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                study.cohorts([self.raw[0] | {key:value}] + self.raw[1:])
        for invalid in [self.raw + self.raw[:1], self.raw[41:], self.raw[:-1]+[self.raw[-1]|{"ps":""}]]:
            with self.assertRaises(ValueError):
                study.cohorts(invalid)

    @staticmethod
    def audit_csv(data):
        out = StringIO()
        writer = csv.DictWriter(out, study.HEADER)
        writer.writeheader()
        for market in data:
            for row in data[market]:
                writer.writerow(dict(row, market=market))
        return out.getvalue()

    def test_only_publish_after_source_prior_study_and_independent_audit_agree(self):
        data = study.evaluate(self.data)
        old = {market: {"annual": [
            {k: r[k] for k in ("year", "formed", "n", "current", "own")}
            | {"valuation": {"current": r["ps_current"]}} for r in rows
        ]} for market, rows in data.items()}
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source, audit = root/"components.csv", root/"check.csv"
            with source.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, COLUMNS)
                writer.writeheader()
                writer.writerows(self.raw)
            with self.assertRaisesRegex(ValueError, "reviewed historical"):
                study.run(source, audit)
            previous = root/"docs/rd-results.mjs"
            previous.parent.mkdir()

            def write_earlier():
                previous.write_text("export const results = " + json.dumps(old) + ";", encoding="utf-8")

            with patch.object(study, "SOURCE", sha256(source.read_bytes()).hexdigest()), patch.object(study, "ROOT", root):
                write_earlier()
                checked = self.audit_csv(data)
                audit.write_bytes(checked.encode())
                self.assertEqual(study.run(source, audit), study.script(data))
                audit.write_bytes(checked.rsplit("\r\n", 2)[0].encode())
                with self.assertRaisesRegex(ValueError, "Incomplete independent audit"):
                    study.run(source, audit)
                audit.write_bytes(checked.encode())
                old["CN"]["annual"][0]["valuation"]["current"] = 0.5
                write_earlier()
                with self.assertRaisesRegex(ValueError, "Prior valuation"):
                    study.run(source, audit)
                old["CN"]["annual"][0]["n"] += 1
                write_earlier()
                with self.assertRaisesRegex(ValueError, "Prior study"):
                    study.run(source, audit)

    def test_verify_complete_aggregates_only(self):
        data = study.evaluate(self.data)
        self.assertNotIn("company", study.script(data))
        lines = self.audit_csv(data).splitlines()
        study.verify(data, lines)
        for bad in [lines[1:], lines[:-1], lines+lines[-1:], lines[:2]+lines[1:],
                    [lines[0].replace("history", "trend")] + lines[1:]]:
            with self.assertRaises(ValueError):
                study.verify(data, bad)
        for col, value in (("n", "33"), ("history", "NaN"), ("controlled", "inf"),
                           ("mae_stock", "0"), ("size", ""), ("ps_current", "0.4")):
            row = lines[1].split(",")
            row[study.HEADER.index(col)] = value
            with self.assertRaises(ValueError):
                study.verify(data, [lines[0], ",".join(row), *lines[2:]])
