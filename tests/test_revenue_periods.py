import csv
import json
import unittest
from dataclasses import asdict, replace
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.quant_alternative_data.evaluation import period_columns as cols
from src.quant_alternative_data.evaluation import revenue_periods as study
from src.quant_alternative_data.paths import REVENUE_PERIODS
from tests.test_revenue_pairs import RECEIPT, filing

CAPTION = "合并利润表\n编制单位：示例公司  2025 年度\n单位：人民币千元\n"
YEARS = "项目 附注五  2025 年度  2024 年度\n"
PAIR = "项目 注释号  本期金额   上期金额\n"
ROW = "一、营业总收入  14.00    10.01\n其中：营业收入  6  13.00  （8.0）\n"
SPLIT = "第 13 页\n\f示例公司 2025 年年度报告全文\n"


class PeriodsTest(unittest.TestCase):
    def test_annual_caption_and_labelled_note_column(self):
        for date in ("2025年度", "2025年1至12月", "2025年1月1日—2025年12月31日", "2025年12月31日止年度"):
            mode, cell = cols.alternate(CAPTION.replace("2025 年度", date) + PAIR + ROW, 2025, False)
            self.assertEqual(mode, "relative")
            self.assertEqual(
                (cell.amount, cell.step, cell.prior, cell.prior_step),
                (Decimal(13000), Decimal(10), Decimal(-8000), Decimal(100)),
            )
        for bad in ("2025", "2025年", "2025年1至9月", "2025年6月30日", "2024年度", "2025年度上半年"):
            self.assertIsNone(cols.alternate(CAPTION.replace("2025 年度", bad) + PAIR + ROW, 2025, False)[1])

    def test_unlabelled_third_cell_mixed_basis_extra_row_and_total_only_block(self):
        source = CAPTION + PAIR + ROW
        for bad in (
            source.replace("注释号", ""),
            source.replace("上期金额", "上期数"),
            source.replace("13.00", "13.00  9.00"),
            source.split("其中：")[0],
            source.replace("营业总收入", "合计"),
            source.replace("人民币", "美元"),
            source.replace("合并", "母公司"),
            source.replace("项目", "追溯调整\n项目"),
            source.replace("6  13", "(1.25)  13"),
            source + "其中：营业收入  7  2  1\n",
            source + source,
        ):
            with self.subTest(bad=bad):
                self.assertEqual(cols.alternate(bad, 2025, False), (None, None))
        self.assertIsNone(cols.alternate(source, 2025, True)[1])

    def test_adjacent_pages_must_repeat_the_same_year_labels(self):
        original = CAPTION + YEARS
        self.assertEqual(cols.alternate(original + ROW, 2025, False)[0], "years")
        self.assertEqual(cols.alternate(original + SPLIT + YEARS + ROW, 2025, True)[0], "repeated")
        for second in (
            PAIR,
            YEARS.replace("附注五", "附注六"),
            YEARS.replace("2024", "2023"),
            YEARS * 2,
            "合并现金流量表\n" + YEARS,
            "单位：万元\n" + YEARS,
        ):
            self.assertIsNone(cols.alternate(original + SPLIT + second + ROW, 2025, True)[1])
        self.assertIsNone(cols.alternate(original + YEARS + ROW, 2025, False)[1])

    def test_differences_in_either_reader_do_not_fill_the_gap(self):
        text = CAPTION + PAIR + ROW
        mode, cell = cols.alternate(text, 2025, False)
        key = (mode, cell, {"first": 1, "last": 1})

        def check(a, b, columns=key):
            with patch.object(study.pairs, "read_page_data", return_value=[a]):
                return study.inspect(filing(2025), RECEIPT, columns, None, {"status": "ok", "text": b})

        self.assertEqual(check(text, text), "agree")
        self.assertEqual(check("missing", text), "layout_only")
        self.assertEqual(check(text, ""), "second_missing")
        self.assertEqual(check(text, text.replace("13.00", "13.0")), "conflict")
        self.assertEqual(check(text, text.replace("8.0", "9.0")), "conflict")
        self.assertEqual(check(text, text.replace(PAIR, YEARS)), "conflict")
        self.assertEqual(check(text, text, (mode, replace(cell, scale=0), key[2])), "conflict")

    def test_fixed_file_receipts_and_manifest(self):
        proof = json.loads(REVENUE_PERIODS.read_bytes())
        self.assertEqual(len(proof), 8)
        for v in proof.values():
            self.assertRegex(v, r"^[a-f0-9]{64}$")
        with TemporaryDirectory() as root:
            p = Path(root).resolve() / "saved.csv"
            source = RECEIPT | {"code": "600000", "year": "2025"}
            study.manifest([source], p)
            with self.assertRaises(ValueError):
                study.manifest([source], p)
            with p.open() as f:
                self.assertEqual(list(csv.DictReader(f)), [source | {"group": "income"}])

    def test_rejects_a_changed_file_and_split_relative_columns(self):
        mode, cell = cols.alternate(CAPTION + PAIR + ROW, 2025, False)
        source = RECEIPT | {"pages": "2"}
        record = (
            {k: format(v, "f") if isinstance(v, Decimal) else str(v) for k, v in asdict(cell).items()}
            | source
            | {
                "basis": mode,
                "status": "candidate",
                "page": "1",
                "title_page": "1",
                "title_line": "1",
                "years_page": "1",
                "years_line": "4",
                "line": "6",
            }
        )
        record.pop("pages")
        with TemporaryDirectory() as root:
            p = Path(root) / "columns.csv"

            def write(row):
                with p.open("w", newline="") as f:
                    w = csv.DictWriter(f, list(row))
                    w.writeheader()
                    w.writerow(row)
                return {"columns": sha256(p.read_bytes()).hexdigest()}

            pins = write(record)
            idx = study.candidates(p, pins, [source])
            self.assertEqual(idx[source["sha256"]][1].prior, cell.prior)
            changed = write(record | {"page": "2"})
            for seal in (pins, changed):
                with self.assertRaises(ValueError):
                    study.candidates(p, seal, [source])

    def test_retains_a_control_without_relabelling_and_checks_the_comparative(self):
        master = {
            "ts_code": "600000.SH",
            "list_date": "20151119",
            "delist_date": "",
            "fullname": "示例股份有限公司",
        }
        original = {
            "ts_code": "600000.SH",
            "end_date": "20241231",
            "f_ann_date": "20250428",
            "report_type": "1",
            "revenue": "1024.00",
        }
        current = original | {"end_date": "20251231", "f_ann_date": "20260428", "revenue": "13000"}
        comparative = original | {"report_type": "4", "f_ann_date": "20260428", "revenue": "-8000"}
        data = {"names": [], "listings": [master], "references": [original, current, comparative]}
        docs = [
            filing(2024) | {"sha256": "a", "java": {"status": "candidate"}},
            filing(2025) | {"sha256": "b", "java": {"status": "year_labels"}},
        ]
        pair = {"code": "600000", "documents": docs, "numeric": "unreadable"}
        _, b = cols.alternate(CAPTION + PAIR + ROW, 2025, False)
        a = replace(b, amount=Decimal("1024.00"), step=Decimal("0.01"))
        old = {"control": True, "status": "unresolved", "basis": "unresolved"}
        new = {"control": False, "status": "agree", "basis": "relative"}
        decisions = {"a": old, "b": new}
        trial = list(study.evaluate(data, [pair], decisions, {"a": a, "b": b}))
        summary = study.summarize(decisions, trial)
        self.assertEqual(summary["relative"]["baseline"]["retrieved"], [0, 0, 1])
        self.assertEqual(summary["controls"]["unresolved"], 1)
        self.assertEqual(summary["sides"], [0, 0, 1])
        self.assertEqual(pair["numeric"], "unreadable")
        for private in ("600000", "1024", "8000", "20250428", "sha256", "revenue"):
            self.assertNotIn(private, json.dumps(summary))
        with self.assertRaises(ValueError):
            list(study.evaluate(data, [pair], {"a": old, "b": old}, {"a": a, "b": b}))
        with self.assertRaises(ValueError):
            study.summarize({"a": old}, trial)
        data["references"].pop()
        result = list(study.evaluate(data, [pair], decisions, {"a": a, "b": b}))
        self.assertEqual(study.summarize(decisions, result)["relative"]["dated"]["screened"], [0, 0, 0])

    def test_single_and_empty_sides_stay_in_the_sample(self):
        data = {"names": [], "listings": [], "references": []}
        blocked = {"control": False, "status": "unresolved", "basis": "unresolved"}
        pair = {"code": "600000", "documents": [{"sha256": k, "java": {"status": "row"}} for k in ("a", "b")]}
        for actual in (0, 1):
            sides = {"a": object()} if actual else {}
            decisions = {"a": blocked | {"control": bool(actual)}, "b": blocked}
            trial = list(study.evaluate(data, [pair], decisions, sides))
            result = study.summarize(decisions, trial)
            self.assertEqual(result["initial"]["row"], [1 - actual, actual, 0])
            for b in study.BASES:
                self.assertEqual(result[b]["baseline"]["numeric"], [0, 0, 0])

    def test_unverified_report_outputs_never_go_inside_git(self):
        with self.assertRaises(ValueError):
            study.private(Path(__file__).resolve().with_name("sample.csv"))
        with self.assertRaises(ValueError):
            study.private(Path("relative.csv"))
