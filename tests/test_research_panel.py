import csv
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.quant_alternative_data.evaluation import research_panel as panel


def entry(year, **changes):
    return dict(code="000001", year=year, status="ok", sha256=str(year)) | changes


class PanelTests(unittest.TestCase):
    def test_pairs_require_neighbors_and_distinct_years(self):
        rows = [entry(2020),entry(2020,sha256="second"),entry(2022),entry(2021,status="missing")]
        report = panel.coverage(rows)
        self.assertEqual(report["multiple_versions"],1)
        self.assertEqual(report["years"][-1]["pairs"],0)
        self.assertEqual(panel.coverage([entry(y) for y in range(2020,2025)])["years"][-1]["five"],1)

    def test_no_blind_failed_or_ambiguous_backfill(self):
        have = [entry(y) for y in range(2020,2024)]
        candidate = dict(code="000001", year=2024, announcement_id="13")
        plan = panel.completion_plan
        self.assertEqual(plan(have,[candidate],set())[0]["missing"],1)
        self.assertFalse(plan(have,[candidate],{"000001"}))
        self.assertFalse(plan(have,[candidate,candidate],set()))
        self.assertFalse(plan(have+[entry(2024,status="mismatch")],[candidate],set()))

    def test_mismatched_or_excluded_audit(self):
        source = dict(code="000001",year="2024",sha256="a",url="https://example.org/1.pdf")
        audited = dict(code="000001",year="2024",id="1",expected_sha256="a",
                       actual_sha256="a",status="ok",bytes="100")
        for audit in ([],[audited,audited],[audited|{"year":"2025"}],[audited|{"actual_sha256":"b"}]):
            with self.assertRaises(ValueError):
                panel.reconcile([source],audit,set())
        with self.assertRaises(ValueError):
            panel.reconcile([source],[audited],{"000001"})

    def test_no_training_with_outcome_in_test_year(self):
        def sample(y,x,z):
            return dict(year=y,error=z,rd=x,inventory=x,supplier_concentration=0)
        rows = [sample(2021,1,2),sample(2021,2,4),sample(2022,9,100),sample(2023,3,6)]
        result = panel.diagnostic(rows)
        self.assertEqual([r["name"] for r in result],["rd","inventory"])
        self.assertEqual(result[0]["train"],2)
        self.assertEqual(result[0]["mae_pp"],0)

    @unittest.skipUnless(find_spec("duckdb"), "requires optional DuckDB")
    def test_evidence_refuses_unknown_and_preserves_amounts(self):
        import duckdb
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            facts = p/"facts.csv"
            facts.write_text("id,code,year,result,unit,version,versions,page,revenue,previous_revenue,profit,adjusted\n"
                             "1,000001,2023,parsed,元,candidate,1,7,110.23,100,4,3\n", encoding="utf-8")
            src = dict(code="000001",year="2023",url="https://example.org/1.pdf")
            text = dict(sha256="hash",status="ok",characters=10000,rd=2,inventory=3,
                        supplier_concentration=4)
            with duckdb.connect(str(p/"db")) as db:
                db.execute("""CREATE TABLE filings AS SELECT '000001' code, 2023 AS year, '1' id,
                              'https://example.org/1.pdf' url, 'hash' sha256, 'ok' status""")
                with patch.object(panel,"read",side_effect=[[src],list(csv.DictReader(facts.read_text(encoding="utf-8").splitlines()))]), \
                        patch.object(panel,"extract",return_value=[text]):
                    panel.development(db,[],p,facts)
            answer = panel.ask(p/"db", "000001 2023至2024年营收是多少？")
            self.assertEqual(answer["available"], 1)
            self.assertEqual(str(answer["years"][0]["value"]), "110.23")
            self.assertEqual(answer["years"][1]["status"], "insufficient_evidence")
            self.assertEqual(panel.ask(p/"db", "000001 2019至2024年营收")["status"], "unsupported_window")
            self.assertEqual(panel.ask(p/"db", "预测股价")["status"], "unsupported_question")
            result=panel.lookup(p/"db","000001",2023)
            self.assertEqual(str(result["revenue"]),"110.23")
            self.assertTrue(result["source"].endswith("#page=7"))
            self.assertEqual(panel.lookup(p/"db","000001",2024)["status"],"insufficient_evidence")
    def test_incremental_replay_and_revisions(self):
        a = entry(2020, url="https://example.org/1.pdf")
        b = entry(2020, url="https://example.org/2.pdf")
        c = entry(2021, url="https://example.org/3.pdf")
        self.assertFalse(any(panel.diff([a], [a]).values()))
        self.assertEqual(panel.diff([a, c], [a | {"sha256": "new"}, b]),
                         dict(added=["2"], removed=["3"], changed=["1"], possible_revisions=["2"]))
        with self.assertRaises(ValueError):
            panel.diff([], [a, a])

    def test_no_same_code_history_in_self_exclusion(self):
        rows = [dict(code=c, year=y, error=z, rd=x, inventory=0, supplier_concentration=0)
                for c,y,x,z in [("a",2021,1,2), ("b",2021,2,4), ("c",2021,3,500), ("c",2024,3,6)]]
        result = panel.exclude_self(rows)
        self.assertEqual(result[0]["min_train"], 2)
        self.assertEqual(result[0]["mae_pp"], 0)

    def test_model_column_order(self):
        from unittest.mock import Mock
        db = Mock()
        db.execute.return_value.fetchall.return_value = [("a", 2024, -5, 2, 3, 4)]
        row, = panel.model_samples(db)
        self.assertEqual((row["code"], row["error"], row["rd"]), ("a", -5, 2))
