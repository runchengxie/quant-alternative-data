"""Run explicitly with DuckDB installed to exercise real parquet files."""
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.universe.coverage import run


@unittest.skipUnless(find_spec("duckdb"), "requires optional DuckDB")
class CoverageIntegration(unittest.TestCase):
    def setUp(self):
        import duckdb
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = duckdb.connect()
        self.addCleanup(self.db.close)
        self.contract = self.root / "contract.json"
        keys = ["daily_basic", "daily", "adj_factor", "instruments", "trade_cal", "universe_by_date"]
        for k in ("daily", "adj_factor"):
            (self.root / k).mkdir()
        paths = {k: dict(resolved_path=str(self.root / k)) for k in keys}
        self.contract.write_text(json.dumps({"assets": paths}))
        self.days = [f"2020{m:02d}28" for m in range(1, 13)]
        sessions = ",".join(f"('{d}')" for d in self.days + ["20210104"])
        self.parquet(f"SELECT 'SSE' AS exchange, d AS cal_date, 1 AS is_open FROM (VALUES {sessions}) x(d)",
                     self.root / "trade_cal")
        self.parquet("SELECT 'A' AS ts_code, '20190101' AS list_date, '20210301' AS delist_date",
                     self.root / "instruments")
        self.liquidity = self.root / "universe_by_date"
        self.liquidity.write_text("trade_date,symbol,selected,liq_metric\n" +
                                  "".join(f"{d},A,1,2\n" for d in self.days))
        for d in self.days:
            self.make_day(d, d)

    def parquet(self, query, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db.sql(query).write_parquet(str(path))

    def make_day(self, day, stamp):
        self.file = self.root / "daily_basic/data" / f"trade_date={day}" / "part.parquet"
        self.parquet(f"SELECT 'A' AS ts_code, '{stamp}' AS trade_date, 2 AS close, "
                     "5 AS free_share, 20 AS circ_mv", self.file)

    def audit(self):
        return run(self.contract, self.root / "result", 2020, 2020, 1)

    def test_wrong_internal_stamp(self):
        self.file.unlink()
        self.make_day(self.days[-1], "20200128")
        with self.assertRaisesRegex(ValueError, "Unexpected date"):
            self.audit()

    def test_nan_liquidity(self):
        self.liquidity.write_text(self.liquidity.read_text().replace(",1,2", ",1,nan"))
        with self.assertRaisesRegex(ValueError, "liquidity"):
            self.audit()

    def test_coverage_audit(self):
        summary = self.audit()
        self.assertEqual(summary["subsequently_delisted"], 1)
        self.assertEqual(summary["mean_overlap"], 1)
        self.assertEqual(summary["missing_partitions"]["daily"], self.days)
        with self.assertRaises(FileExistsError):
            self.audit()
