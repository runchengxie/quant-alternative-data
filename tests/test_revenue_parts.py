import csv
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from src.quant_alternative_data.evaluation import revenue_parts as parts
from src.quant_alternative_data.evaluation import statement_recovery as recovery
from src.quant_alternative_data.evaluation.income_check import index_income


class Components(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.source = self.folder / "parts.csv"

        def line(label, first="", second=""):
            return f"{label:<24}{first:>18}{second:>18}".rstrip()

        self.text = "\n".join(["合并利润表", "单位：人民币千元", "项目 附注 2024年度 2023年度",
                               line("一、营业总收入", "2,000.25", "950.00"),
                               line("其中：营业收入 （十）", "1,900.00"),
                               line("利息收入", "101.00", "80.00"), line("已赚保费"),
                               line("手续费及佣金收入", "(0.75)", "0.20"),
                               line("二、营业总成本", "800.00", "700.00")]) + "\f"
        self.doc = dict(code="000123", year="2024", sha256="a"*64, group="income",
                        url="https://static.cninfo.com.cn/finalpage/2025-04-23/123.PDF")
        folder = self.folder / "layout"
        folder.mkdir()
        self.layout = folder / (self.doc["sha256"] + ".txt")
        self.layout.write_bytes(self.text.encode())
        self.key = dict(sha256=self.doc["sha256"], layout_sha256=sha256(self.text.encode()).hexdigest())
        self.row = dict(self.key, status="balanced", page="1", scale="3", total_line="4",
                        total="2000250", revenue_line="5", revenue="1900000", interest="101000",
                        premium="", fees="-750")
        self.baseline = dict(self.key, status="candidate", page="1", columns="2", heading_page="1",
                             line="4", scale="3", amount="2000250")
        self.record = dict(ts_code="000123.SZ", report_type="1", end_date="20241231",
                           revenue="1900000", total_revenue="2000250", f_ann_date="20250423")

    def run_parts(self, rows, *records, old="row"):
        with self.source.open("w", newline="") as f:
            out = csv.DictWriter(f, parts.HEADER)
            out.writeheader()
            out.writerows(rows)
        data = [(self.doc, "revenue", self.key, old),
                (self.doc, "total_revenue", self.baseline, "same")]
        index = index_income(self.record | r for r in records)
        return parts.assess(self.source, self.folder, data, [], index, recovery.published)

    def test_printed_amounts_and_totals_require_same_record_and_actual_date(self):
        summary = self.run_parts([self.row], {})
        self.assertEqual(summary["queue"], {"confirmed": 1})
        self.assertEqual(summary["crosscheck"], {"confirmed": 1})
        for edits in [({"f_ann_date": "20250424"},), ({"report_type": "5"},),
                      ({"revenue": ""}, {"total_revenue": ""}),
                      ({}, {"revenue": "0"}), ({"ts_code": "000123.SH"}, {}),
                      ({"revenue": "2000250"},)]:
            self.assertEqual(self.run_parts([self.row], *edits)["queue"], {"reference_check": 1})
        matched = self.run_parts([self.row], {}, old="same")
        self.assertEqual(matched["queue"], {})
        self.assertEqual(matched["crosscheck"], {"confirmed": 1})

    def test_rejects_changed_sources_coordinates_and_arithmetic(self):
        for change in ({"layout_sha256": "b"*64}, {"sha256": "c"*64}, {"total_line": "5"},
                       {"premium": "0"}, {"page": "2"}, {"scale": "0"}, {"revenue_line": "6"},
                       {"revenue": "NaN"}, {"revenue": "1900000.001"}, {"interest": "101000.01"},
                       {"interest": "100999", "fees": "-749"}, {"status": "unbalanced"},
                       {"total": "2000251"}, {"status": "unknown"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_parts([self.row | change], {})
        self.layout.write_text(self.text.replace("营业收入", "主营业务收入"))
        with self.assertRaises(ValueError):
            self.run_parts([self.row], {})

    def test_no_imputation_or_duplicate_documents(self):
        for rows in [[], [self.row]*2]:
            with self.assertRaises(ValueError):
                self.run_parts(rows, {})
        for status in ("empty_revenue", "ambiguous", "no_total", "main_business", "other_layout"):
            result = self.run_parts([self.key | {"status": status}], {})
            self.assertEqual(result["queue"], {status: 1})
            self.assertEqual(result["crosscheck"], {})

    def test_rejects_a_prior_value_shift_and_wrong_total_anchor_even_with_updated_hash(self):
        for bad in (self.text.replace("      1,900.00\n","      1,900.00                  1,900.00\n").replace(
                "1,900.00", "        ", 1),
                self.text.replace("一、营业总收入", "其中营业收入"),
                self.text.replace("一、营业总收入 ", "一、营业总收入增"),
                self.text.replace("950.00", "950.00 未核对"),
                self.text.replace("950.00", "95,000"),
                self.text.replace("项目 附注", "项目 编号"),
                self.text.replace("   80.00", "   80.00)"),
                self.text.replace("      101.00", " 错行   101.00"),
                self.text.replace("0.20", "0.20\t"),
                self.text.replace("利息收入", "利息支出")):
            self.layout.write_text(bad)
            digest = sha256(bad.encode()).hexdigest()
            self.baseline["layout_sha256"] = digest
            with self.subTest(layout=bad), self.assertRaises(ValueError):
                self.run_parts([self.row | {"layout_sha256": digest}], {})
