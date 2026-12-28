import csv
import json
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.quant_alternative_data.evaluation import statement_recovery as audit


def document(code="000123", group="both"):
    return dict(sha256=sha256(code.encode()).hexdigest(), code=code, year="2024",
                url=f"https://static.cninfo.com.cn/finalpage/2025-04-16/{code}.PDF",
                path=code + ".pdf", group=group)


def table(path, keys, rows):
    with path.open("w", newline="") as out:
        writer = csv.DictWriter(out, keys)
        writer.writeheader()
        writer.writerows(rows)


class ReferenceTest(unittest.TestCase):
    def compare(self, *records, amount="1024.00", step="0.01", field="revenue"):
        base = dict(ts_code="000123.SZ", report_type="1", end_date="20241231",
                    revenue="1024.00", total_revenue="2000", rd_exp="12.00",
                    ann_date="20250416", f_ann_date="20250416")
        index = audit.index_income(base | row for row in records)
        return audit.compare(document(), field, Decimal(amount), Decimal(step), index)

    def test_requires_same_current_row(self):
        self.assertEqual(self.compare({}), "same")
        self.assertEqual(self.compare({"f_ann_date": "20260417"}, {"report_type": "5"}), "different_date")
        self.assertEqual(self.compare({"report_type": "4"}, {"report_type": "5"}), "no_reference")
        self.assertEqual(self.compare({"end_date": "20231231"}), "no_reference")
        self.assertEqual(self.compare({"ts_code": "000124.SZ"}), "no_reference")
        self.assertEqual(self.compare({}, {"ts_code": "000123.SH"}), "ambiguous_security")
        self.assertEqual(self.compare({}, {"revenue": "1023.99", "f_ann_date": "20260417"}),
                         "conflicting_reference")
        self.assertEqual(self.compare({"revenue": ""}, {"report_type": "4"}), "no_reference")
        self.assertEqual(self.compare({"revenue": "0"}, amount="0"), "same")

    def test_sign_units_and_revenue_are_not_interchangeable(self):
        self.assertEqual(self.compare({}, amount="1000", step="100"), "rounded")
        self.assertEqual(self.compare({}, amount="2000"), "different_amount")
        self.assertEqual(self.compare({}, amount="2000", field="total_revenue"), "same")
        self.assertEqual(self.compare({}, amount="-12", field="rd_expenses"), "opposite_sign")
        self.assertEqual(self.compare({}, amount="-1024"), "different_amount")
        self.assertEqual(self.compare({"revenue": "1024.005"}, amount="1024.01"), "same")
        with self.assertRaises(ValueError):
            self.compare({"revenue": "NaN"})

    def test_requires_original_link_and_real_publication_day(self):
        for url in ("https://example.org/finalpage/2025-04-16/123.PDF",
                    "https://static.cninfo.com.cn/finalpage/2025-02-29/123.PDF"):
            with self.assertRaises(ValueError):
                audit.published({"url": url})

    def test_page_is_a_private_data_allowlist(self):
        result = dict(revenue_partition={"java": 179, "visual": 13, "total_java": 45, "total_visual": 2,
                                         "no_heading": 3, "different_date": 1}, visual_documents=17,
                      original_gaps={f: {} for f in audit.FIELDS}, reference={f: {} for f in audit.FIELDS},
                      visual={}, fingerprints={"input": "private"}, review=[{"code": "private"}])
        result["visual"]["rd_expenses"] = {"same": 10, "opposite_sign": 3}
        result["original_gaps"]["rd_expenses"] = {"same": 13, "opposite_sign": 5}
        text = audit.page_module(result)
        self.assertNotIn("private", text)
        self.assertEqual(json.loads(text.split(" = ")[1][:-1])["fields"]["rd_expenses"],
                         {"visual": 10, "java": 13, "opposite": 8, "unavailable": 0})
        result["revenue_parts"] = {"queue": {"confirmed": 4, "other_layout": 43},
                                   "crosscheck": {"private": 100}}
        text = audit.page_module(result)
        self.assertNotIn("private", text)
        self.assertEqual(json.loads(text.split(" = ")[1][:-1])["parts"],
                         {"checked": 47, "confirmed": 4})
        result["revenue_parts"]["queue"]["confirmed"] = 3
        with self.assertRaises(ValueError):
            audit.page_module(result)
        del result["revenue_parts"]
        result["revenue_partition"]["java"] -= 1
        result["revenue_partition"]["unknown"] = 1
        with self.assertRaises(ValueError):
            audit.page_module(result)

    def test_command_is_wired_up(self):
        result = subprocess.run([sys.executable, "-B", "-m", "src.quant_alternative_data",
                                 "statement-recovery", "compare", "--help"],
                                check=True, capture_output=True, text=True)
        self.assertIn("--visual", result.stdout)
        self.assertIn("--parts", result.stdout)


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.docs = [document(code, status) for code, status in (
            ("000001", "candidate"), ("000002", "needs_review"),
            ("000003", "needs_review"), ("000004", "needs_review"))]
        self.readers = {name: [{"sha256": d["sha256"]} for d in self.docs]
                        for name in ("ashare", "moqian", "local", "docling")}
        for tool in ("ashare", "moqian"):
            self.readers[tool][3].update(field="revenue", value="123", page=5)
        self.statements = {"statements": [{"error": "reader"}, {}, {"error": "reader"}, {}]}
        self.sizes = {"both": 1, "income": 1, "statements": 1}

    def select(self):
        with patch.object(audit, "GROUPS", self.sizes), patch.object(audit, "sample", return_value=self.docs), \
                patch.object(audit, "completed", side_effect=[self.readers, self.statements]):
            return audit.selected(None, None, None)

    def test_union_is_disjoint_and_prioritizes_double_failures(self):
        selected = self.select()
        self.assertEqual([row["code"] for row in selected], ["000003", "000002", "000001"])
        self.assertEqual([row["group"] for row in selected], list(self.sizes))
        self.assertEqual(self.docs[0]["group"], "candidate")

    def test_incomplete_earlier_batches_or_changed_strata_stop(self):
        self.statements["statements"][0] = {}
        with self.assertRaisesRegex(ValueError, "strata"):
            self.select()
        self.readers["docling"].pop()
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.select()
        self.docs[1]["code"] = self.docs[0]["code"]
        with self.assertRaisesRegex(ValueError, "versions"):
            self.select()

    def test_original_denominators_do_not_shrink_or_double_count(self):
        docs = self.select()
        def rows():
            for doc in docs:
                for field in audit.COLUMNS:
                    status = "same" if field == "total_revenue" or doc["group"] == "statements" else "no_heading"
                    yield doc, field, {"page": ""}, status

        reading = (docs[0], "revenue", {"page": "1"}, "same")
        with patch.object(audit, "GROUPS", self.sizes):
            report = audit.summary(rows(), [reading], detailed=True)
            self.assertEqual(report["revenue_partition"], {"visual": 1, "total_java": 1})
            self.assertEqual(report["visual_documents"], 1)
            self.assertEqual(report["original_gaps"]["revenue"], {"no_heading": 2})
            self.assertEqual(report["original_gaps"]["rd_expenses"], {"no_heading": 1, "same": 1})
            self.assertEqual(len(report["review"]), 7)
            self.assertNotIn("review", audit.summary(rows()))
            with self.assertRaises(ValueError):
                audit.summary(rows(), [reading, reading])
            with self.assertRaises(ValueError):
                audit.summary(rows(), [(docs[0], "total_revenue", {}, "same")])
            with self.assertRaises(ValueError):
                audit.summary(list(rows())[:-1])
            with self.assertRaises(ValueError):
                audit.summary([*rows(), next(rows())])


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.folder = self.root / "trial"
        self.candidate = self.root / "results.csv"
        self.doc = document()
        self.source = self.root / self.doc["path"]
        self.source.write_bytes(self.doc["code"].encode())
        self.text = "合并利润表\n营业收入  1.00  2.00\n\f".encode()
        self.receipt = audit.receipt(self.doc, self.text)
        self.indexes = {t: {} for t, _ in audit.COLUMNS.values()}
        self.rows = [dict(sha256=self.doc["sha256"], layout_sha256=self.receipt["layout_sha256"],
                          field=f, status="no_heading") for f in audit.COLUMNS]
        self.rows[0].update(status="candidate", page="1", line="2", heading_page="1", columns="2",
                            scale="0", amount="1.00", step="0.01")

    def prepare(self, verify=False):
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0, self.text)) as run:
            result = audit.prepare([self.doc], self.root, self.folder, verify=verify)
            self.assertIn("--unshare-all", run.call_args.args[0])
            self.assertEqual(run.call_args.kwargs["input"], self.source.read_bytes())
            return result

    def result(self, rows):
        table(self.candidate, audit.RESULT, rows)
        return list(audit.verified_rows([self.doc], self.folder, self.candidate, self.indexes))

    def test_prepare_replay_and_immutable_inputs(self):
        first = self.prepare()
        self.assertEqual(self.prepare(True), first | {"replayed": True})
        with self.assertRaises(FileExistsError):
            self.prepare()
        self.assertEqual(self.result(self.rows)[0][-1], "no_reference")
        self.source.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "Changed original"):
            self.prepare(True)
        audit.layout_file(self.folder, self.doc).write_bytes(b"changed\f")
        with self.assertRaisesRegex(ValueError, "receipt"):
            self.result(self.rows)

    def test_path_links_git_and_state_checks(self):
        link = self.root / "link"
        link.symlink_to(self.source)
        for path in ("link", "../other", str(self.source)):
            with self.assertRaises(ValueError):
                audit.extract(self.root, self.doc | {"path": path})
        with self.assertRaises(ValueError):
            audit.layout_file(self.folder, {"sha256": "../file"})
        self.prepare()
        (self.folder / "STOP").touch()
        with self.assertRaises(InterruptedError):
            self.prepare(True)
        path = audit.layout_file(self.folder, self.doc)
        other = path.rename(self.folder / "other")
        path.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "symlink"):
            self.result(self.rows)
        (self.root / ".git").mkdir()
        with self.assertRaisesRegex(ValueError, "outside Git"):
            self.prepare(True)

    def test_incomplete_or_misordered_output_is_rejected(self):
        self.prepare()
        for rows in (self.rows[:-1], self.rows[::-1], [*self.rows, self.rows[-1]],
                     [self.rows[0], self.rows[1] | {"page": "1"}, *self.rows[2:]]):
            with self.assertRaises(ValueError):
                self.result(rows)
        for key, value in (("status", "invented"), ("sha256", "b" * 64), ("layout_sha256", "c" * 64),
                           ("columns", "3"), ("line", "3"), ("line", "0"), ("step", "0"),
                           ("heading_page", "2"), ("page", "2"), ("scale", "2"), ("step", "0.1e-1"),
                           ("step", "0.03"), ("amount", "NaN"), ("amount", "1.001")):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.result([self.rows[0] | {key: value}, *self.rows[1:]])

    def test_visual_values_need_same_pdf_page_scope_and_precision(self):
        self.prepare()
        path = self.root / "visual.csv"
        row = dict(sha256=self.doc["sha256"], year="2024", field="rd_expenses", page="1",
                   basis="consolidated", currency="CNY", scale="3", amount="-22000", step="1000")
        table(path, audit.VISUAL, [row])
        self.assertEqual(list(audit.visual_rows(path, [self.doc], self.folder, self.indexes))[0][-1],
                         "no_reference")
        for key, value in (("year", "2023"), ("page", "2"), ("field", "rd_investment"),
                           ("basis", "parent"), ("currency", "USD"), ("amount", "-22001"),
                           ("sha256", "1" * 64)):
            table(path, audit.VISUAL, [row | {key: value}])
            with self.assertRaises(ValueError):
                list(audit.visual_rows(path, [self.doc], self.folder, self.indexes))
