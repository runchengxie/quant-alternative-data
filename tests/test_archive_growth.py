import csv
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import archive_growth as growth


class ArchiveGrowthTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.run = self.root / "audit"
        self.base = self.root / "base.csv"
        self.supplement = self.root / "supplement.csv"
        self.a = [
            self.record(code, y)
            for code, years in {
                "600001": [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024],
                "600002": [2021, 2024],
                "600003": [2023],
                "600004": [2024, 2025],
            }.items()
            for y in years
        ]
        self.b = [self.record(c, 2025, True) for c in ("600001", "600002", "600003", "600005")]
        self.write(self.base, self.a)
        self.write(self.supplement, self.b)

    def record(self, code, year, absolute=False, version=0):
        number = f"{code}{year}{version}"
        name = f"{number}.PDF"
        data = b"%PDF-" + number.encode()
        (self.root / name).write_bytes(data)
        return dict(
            code=code,
            year=str(year),
            sha256=sha256(data).hexdigest(),
            url=f"https://static.cninfo.com.cn/finalpage/{year + 1}-04-02/{number}.pdf",
            path=str(self.root / name) if absolute else name,
        )

    def write(self, p, rows):
        with p.open("w", newline="") as f:
            out = csv.DictWriter(f, fieldnames=list(rows[0]))
            out.writeheader()
            out.writerows(rows)

    def prepare(self):
        growth.prepare(
            self.root,
            self.base,
            self.supplement,
            self.run,
            growth.digest(self.base),
            growth.digest(self.supplement),
        )

    def test_stage_only_the_two_approved_registries_without_copying_pdfs(self):
        self.prepare()
        rows = growth.read(self.run / "registry.csv")
        self.assertEqual(len(rows), 18)
        self.assertTrue(all(not Path(r["path"]).is_absolute() for r in rows))
        self.assertFalse(list(self.run.glob("*.PDF")))
        with self.assertRaises(FileExistsError):
            self.prepare()

    def test_refuse_unapproved_or_unsafe_registry(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            growth.prepare(
                self.root, self.base, self.supplement, self.run, "0" * 64, growth.digest(self.supplement)
            )
        for change in [
            dict(path="../other.pdf"),
            dict(path=str(self.root.parent / "x.pdf")),
            dict(url=self.a[0]["url"]),
            dict(code="600004"),
            dict(year="2024"),
            dict(sha256=self.a[0]["sha256"]),
            dict(url="https://example.org/f.pdf"),
        ]:
            self.write(self.supplement, [self.b[0] | change])
            with self.subTest(change), self.assertRaises(ValueError):
                self.prepare()
            self.assertFalse(self.run.exists())

    def audited(self):
        self.prepare()
        return [
            dict(
                code=r["code"],
                year=r["year"],
                id=Path(r["url"]).stem,
                status="ok",
                actual_sha256=r["sha256"],
                expected_sha256=r["sha256"],
                bytes="100",
                ignored="DO NOT PUBLISH",
            )
            for r in self.a + self.b
        ]

    def test_additions_are_a_partition_and_year_runs_cannot_skip_a_year(self):
        rows = self.a + [self.record("600001", 2024, version=1)]
        self.a = rows
        self.write(self.base, rows)
        audited = self.audited()
        report = growth.compare(self.run, audited)
        self.assertEqual(report["added"], dict(first=1, interrupted=1, short=1, long=1))
        base, updated = report["base"], report["updated"]
        self.assertEqual((base["files"], updated["files"]), (15, 19))
        self.assertEqual((base["code_years"], updated["code_years"]), (14, 18))
        self.assertEqual((base["multi"], updated["multi"]), (1, 1))
        self.assertEqual(updated["bytes"], 1900)
        self.assertEqual(
            updated["years"][-1], dict(year=2025, files=5, bytes=500, codes=5, pairs=3, five=1, ten=1)
        )
        self.assertEqual(updated["years"][0]["ten"], None)
        self.assertEqual(updated["years"][-2]["ten"], None)
        self.assertEqual(updated["years"][4]["five"], 1)
        text = growth.export(report)
        self.assertNotIn("600001", text)
        self.assertNotIn("DO NOT PUBLISH", text)
        self.assertEqual(report, json.loads(text.removeprefix("const archiveGrowth = ").removesuffix(";")))

    def test_no_partial_results_or_silent_revisions(self):
        audit = self.audited()
        for bad in [
            audit[:-1],
            audit + [audit[0]],
            audit[1:] + [audit[-1]],
            audit[1:] + [audit[0] | dict(status="missing")],
            audit[1:] + [audit[0] | dict(bytes="0")],
            audit[1:] + [audit[0] | dict(actual_sha256="0" * 64)],
        ]:
            with self.assertRaises(ValueError):
                growth.compare(self.run, bad)
        (self.run / "registry.csv").write_text("oops")
        with self.assertRaisesRegex(ValueError, "registry"):
            growth.compare(self.run, audit)

    def test_eligibility_is_only_a_proxy_and_missing_dates_stay_unknown(self):
        eligible = {f"60000{i}" for i in range(1, 10)}
        keys = {("600001", 2016), ("600001", 2018), ("600001", 2019)}
        listing = [
            ("600001.SH", "20161231", None),
            ("600002.SH", "20170101", ""),
            ("600003.SH", "20010101", "20251231"),
            ("600004.SH", "20161232", None),
            ("600005.SH", None, None),
            ("600006.SH", "20150403", None),
            ("600006.SZ", "20150303", None),
            ("600007.BJ", "20261231", None),
            ("600008.XX", "20140101", None),
            ("999999.SH", "20000101", None),
        ]
        self.assertEqual(
            growth.cohort(keys, eligible, listing),
            dict(early=1, later=1, unknown=7, missing=[0, 1, 0, 0, 1], distribution=[0, 0, 1, 0, 0, 0]),
        )

    def test_local_projection_matches_only_the_five_year_codes_and_pins_the_snapshot(self):
        import duckdb

        audit = self.audited()
        path = self.root / "codes.parquet"
        with duckdb.connect() as db:
            db.execute(
                """copy (select * from (values ('600001.SH','20160327',NULL::varchar),
                ('600002.SH','20010201',NULL),('888888.SH','20180610',NULL))
                as t(ts_code,list_date,delist_date)) to ? (format parquet)""",
                [str(path)],
            )
        with self.assertRaisesRegex(ValueError, "verified"):
            growth.listing_dates(path, "a" * 64, {"600001"})
        with self.assertRaisesRegex(ValueError, "both"):
            growth.compare(self.run, audit, path)
        self.assertEqual(len(growth.listing_dates(path, growth.digest(path), {"600001"})), 1)
        report = growth.compare(self.run, audit, path, growth.digest(path))
        self.assertEqual(
            report["cohort"],
            dict(early=1, later=0, unknown=0, missing=[0] * 5, distribution=[1, 0, 0, 0, 0, 0]),
        )
        self.assertNotIn("600001", growth.export(report))
        with self.assertRaisesRegex(ValueError, "fields"):
            growth.export(report | {"path": "private"})
        report["updated"]["years"][0]["codes"] = True
        with self.assertRaisesRegex(ValueError, "integer"):
            growth.export(report)

    def test_zero_after_a_full_decade_is_distinct_from_a_short_range(self):
        self.a = [row for row in self.a if row["year"] != "2017"]
        self.write(self.base, self.a)
        report = growth.compare(self.run, self.audited())
        records = report["updated"]["years"]
        self.assertEqual(len(records), 10)
        self.assertEqual((records[1]["year"], records[1]["codes"]), (2017, 0))
        self.assertIsNone(records[-2]["ten"])
        self.assertEqual(records[-1]["ten"], 0)
        self.assertEqual(records[-1]["five"], 1)

    def history(self, *new):
        self.run.mkdir()
        previous = [r for r in self.a if r["year"] != "2017"] + [self.record("600001", 2025)]
        self.write(self.base, previous)
        rows = previous + list(new)
        self.write(self.run / "registry.csv", rows)
        self.write(self.run / "audit.csv", [
            dict(code=r["code"], year=r["year"], id=Path(r["url"]).stem,
                 status="ok", actual_sha256=r["sha256"], expected_sha256=r["sha256"], bytes="100")
            for r in rows])
        return {"previous": growth.digest(self.base), "registry": growth.digest(self.run / "registry.csv"),
                "audit": growth.digest(self.run / "audit.csv")}

    def test_backfilled_files_only_export_annual_counts(self):
        proof = self.history(self.record("600001", 2017))
        years = growth.backfill(self.run, self.base, proof, set())
        self.assertEqual(years[-1]["ten"], 1)
        self.assertEqual(years[-1]["pairs"], 2)
        text = growth.yearly_export(years)
        self.assertNotIn("600001", text)
        self.assertTrue(text.startswith("const annualCounts = "))
        for data in [{"path": "private"}, {"review": 1}, {"cohort": 0}, {"year": True}, {"files": -1}]:
            with self.subTest(field=data), self.assertRaises(ValueError):
                growth.yearly_export([years[-1] | data])
        for field in ["previous", "registry", "audit"]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                growth.backfill(self.run, self.base, proof | {field: "0" * 64}, set())
        with self.assertRaises(ValueError):
            growth.backfill(self.run, self.base, proof, {"600001"})

    def test_backfill_rejects_mixed_snapshots_and_replacements(self):
        proof = self.history(self.record("600001", 2016, version=1))
        with self.assertRaisesRegex(ValueError, "existing"):
            growth.backfill(self.run, self.base, proof, set())
        self.write(self.base, list(reversed(growth.read(self.base))))
        with self.assertRaisesRegex(ValueError, "baseline"):
            growth.backfill(self.run, self.base, proof | {"previous": growth.digest(self.base)}, set())
