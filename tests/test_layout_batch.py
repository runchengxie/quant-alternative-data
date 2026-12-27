import csv
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from src.quant_alternative_data.evaluation import layout_batch as batch


@skipUnless(sys.platform.startswith("linux"), "Local staging uses Linux directory locks")
class LayoutBatch(TestCase):
    def setUp(self):
        self.enterContext(patch.object(batch.subprocess, "check_output", return_value=b"pdftotext test\n"))
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.out = self.base / "run"
        self.registry = self.base / "registry.csv"
        self.audit = self.base / "audit.csv"
        rows, audit = [], []
        for i in (1, 2, 3):
            pdf = self.base / f"{i}.pdf"
            pdf.write_bytes(bytes([i]))
            h = sha256(pdf.read_bytes()).hexdigest()
            code = f"{min(i, 2):06}"
            url = f"https://static.cninfo.com.cn/finalpage/2025-03-31/{i}.PDF"
            rows.append([code, "2024", url, h, pdf.name])
            audit.append([code, "2024", str(i), "ok", h, h, 1])
        for file, header, data in (
            (self.registry, "code,year,url,sha256,path", rows),
            (self.audit, "code,year,id,status,actual_sha256,expected_sha256,bytes", audit),
        ):
            with file.open("w", newline="") as f:
                csv.writer(f).writerows([header.split(","), *data])
        self.digest = sha256(self.registry.read_bytes()).hexdigest()

    def prepare(self, resume=False):
        return batch.prepare(self.registry, self.audit, self.base, self.out, self.digest, 1, resume)

    def test_isolated_receipts_and_multiple_versions(self):
        def extract(root, doc):
            if doc["path"] == "1.pdf":
                raise subprocess.TimeoutExpired("test", 1)
            return b"test\f"
        with patch.object(batch, "extract", side_effect=extract):
            self.prepare()
        rows = batch.read(self.out / "layouts.csv")
        self.assertEqual([r["status"] for r in rows], ["timeout", "ok", "ok"])
        self.assertEqual([r["id"] for r in rows], ["1", "2", "3"])
        self.assertTrue(all(r["processed_at"].endswith("+00:00") for r in rows))
        with self.assertRaises(FileExistsError):
            self.prepare()
        with self.assertRaises(ValueError):
            self.prepare(resume=True)

    def test_resume_verifies_receipts(self):
        with patch.object(batch, "extract", side_effect=[b"x\f", ValueError("changed"), b"z\f"]):
            with self.assertRaises(ValueError):
                self.prepare()
        self.assertFalse((self.out / "layouts.csv").exists())
        with patch.object(batch, "extract", return_value=b"y\f") as extract:
            self.prepare(True)
            self.assertLess(extract.call_count, 3)
        self.assertEqual(len(batch.read(self.out / "layouts.csv")), 3)

    def test_changed_partial_rejected(self):
        with patch.object(batch, "extract", side_effect=[b"x\f", ValueError("fail"), b"z\f"]):
            with self.assertRaises(ValueError):
                self.prepare()
        next((self.out / "layout").glob("*.txt")).write_bytes(b"tampered\f")
        with self.assertRaises(ValueError):
            self.prepare(True)

    def test_reader_error_and_oversize_are_explicit(self):
        error = subprocess.CalledProcessError(1, "test", stderr=b"PDF syntax error")
        with patch.object(batch, "extract", side_effect=[error, b"big\f", b"x\f"]), \
                patch.object(batch, "MAX_BYTES", 3):
            self.prepare()
        results = batch.read(self.out / "layouts.csv")
        self.assertEqual([r["status"] for r in results], ["reader_error", "oversize", "ok"])
        self.assertTrue(all((r["pages"], r["layout_sha256"]) == ("0", "") for r in results[:2]))

    def test_no_completion_on_sandbox_error_or_empty_batch(self):
        error = subprocess.CalledProcessError(1, "test", stderr=b"bwrap: no namespace")
        with patch.object(batch, "extract", side_effect=error):
            with self.assertRaises(subprocess.CalledProcessError):
                self.prepare()
        with patch.object(batch, "extract", side_effect=subprocess.TimeoutExpired("test", 1)):
            with self.assertRaisesRegex(ValueError, "No readable PDFs"):
                self.prepare(True)
        self.assertFalse((self.out / "layouts.csv").exists())

    def test_resume_rejects_changed_original_and_failure_receipt(self):
        with patch.object(batch, "extract", side_effect=[subprocess.TimeoutExpired("test", 1), ValueError()]):
            with self.assertRaises(ValueError):
                self.prepare()
        original = self.base / "1.pdf"
        original.write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "Changed original"):
            self.prepare(True)
        original.write_bytes(b"\x01")
        receipt = next((self.out / "receipts").glob("*.json"))
        receipt.write_text(json.dumps(json.loads(receipt.read_bytes()) | {"pages": 1}))
        with self.assertRaisesRegex(ValueError, "Invalid failure"):
            self.prepare(True)

    def test_stop_and_interrupted_layout(self):
        def first(root, doc):
            (self.out / "STOP").touch()
            return b"first\f"
        with patch.object(batch, "extract", side_effect=first):
            with self.assertRaises(InterruptedError):
                self.prepare()
        self.assertEqual(len(list((self.out / "receipts").glob("*.json"))), 1)
        self.assertFalse((self.out / "layouts.csv").exists())
        (self.out / "STOP").unlink()
        next((self.out / "receipts").glob("*.json")).unlink()
        with patch.object(batch, "extract", return_value=b"different\f"):
            with self.assertRaisesRegex(ValueError, "Uncommitted layout"):
                self.prepare(True)
        with patch.object(batch, "extract", return_value=b"first\f"):
            self.prepare(True)
        self.assertEqual(len(batch.read(self.out / "layouts.csv")), 3)

    def test_rejects_unreviewed_input_before_extraction(self):
        with patch.object(batch, "extract") as extract:
            self.digest = "a"*64
            with self.assertRaises(ValueError):
                self.prepare()
            self.digest = sha256(self.registry.read_bytes()).hexdigest()
            self.audit.write_text(self.audit.read_text().replace("ok", "missing"))
            with self.assertRaises(ValueError):
                self.prepare()
            self.assertFalse(extract.called)
