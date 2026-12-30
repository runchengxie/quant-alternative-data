"""Exercise replay with synthetic, unreserved document bytes and toy receipts."""

import json
import subprocess
import tempfile
import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.quant_alternative_data.evaluation import rd_grid_counts as counts
from src.quant_alternative_data.evaluation import rd_isolated, rd_ocr
from src.quant_alternative_data.evaluation import rd_pages as pages
from src.quant_alternative_data.paths import RD_COVERAGE, RD_PAGES


def scan(text, i, key="img"):
    return {
        "page": i,
        "status": "timeout" if text is None else ("ok" if text.strip() else "empty"),
        "chars": len("".join((text or "").split())),
        "text": text,
        "sha256": key,
        "engine": "image",
    }


def example():
    doc = {"pages": 2, "sha256": "one", "heading_page": 1, "nearby_page": 0, "outlook_page": 0}
    found = {
        "page": 1,
        "status": "found",
        "context": True,
        "table": 2,
        "tables": 2,
        "header": 2,
        "row": 3,
        "name": 1,
        "description": 3,
    }
    record = {
        "reader": "grid",
        "sha256": "one",
        "status": "ok",
        "pages": 2,
        "checks": [found, {"page": 2, "status": "blank", "context": False}],
    }
    return doc, record


class Grade(unittest.TestCase):
    def test_locator_requires_agreement_on_the_same_page(self):
        doc, record = example()
        r = counts.match(doc, record, "grid")
        self.assertTrue(r["witness"] and r["same"])
        self.assertFalse(r["uncertain"] or r["new_format"])
        doc.update(heading_page=2, outlook_page=1)
        r = counts.match(doc, record, "grid")
        self.assertTrue(r["new_format"] and r["witness"])
        self.assertFalse(r["same"])
        record["checks"][0] = {"status": "no_grid", "tables": 0, "page": 1, "context": True}
        r = counts.match(doc, record, "grid")
        self.assertFalse(r["witness"])
        self.assertTrue(r["uncertain"])

    def test_needs_consistent_identity_and_evidence(self):
        doc, record = example()
        for key, value in (
            ("sha256", "bad"),
            ("reader", "wrong"),
            ("status", "timeout"),
            ("checks", record["checks"][:1]),
            ("text", "unexpected"),
            ("pages", 2.0),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                counts.match(doc, dict(record, **{key: value}), "grid")
        for key, value in (
            ("table", 3),
            ("row", 2),
            ("context", False),
            ("tables", True),
            ("page", False),
            ("page", 2),
            ("name", 3),
            ("text", "leak"),
            ("status", "read"),
        ):
            d = deepcopy(record)
            d["checks"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                counts.match(doc, d, "grid")
        record["checks"][1]["context"] = True
        with self.assertRaises(ValueError):
            counts.match(doc, record, "grid")

    def test_two_census_groups_and_a_reader_failure(self):
        doc, record = example()
        sample = [
            {
                "sample": name,
                "sha256": name,
                "positive": hit,
                "selected": 1,
                "population": 1,
                "pages": 2,
                "stratum": cell,
            }
            for name, hit, cell in (("one", True, "SZ-recent-1"), ("two", False, "SH-early-0"))
        ]
        docs = {"one": doc, "two": dict(doc, sha256="two", heading_page=0)}
        tests = {"one": record, "two": dict(record, sha256="two")}
        r = counts.grids(docs, sample, tests, "grid")
        self.assertEqual(r["outcomes"]["selected_given_grid"], [0.5] * 3)
        self.assertEqual(r["outcomes"]["grid_given_selected"], [1.0] * 3)
        self.assertEqual(r["strata"]["SH-early-0"], [1, 1, 0, 0])
        self.assertEqual(r["pages"]["blank"], 2)
        tests["two"].pop("checks")
        tests["two"]["status"] = "timeout"
        r = counts.grids(docs, sample, tests, "grid")
        self.assertEqual(r["pages"]["failed"], 2)
        self.assertEqual(r["outcomes"]["other"]["failed"], 1)
        self.assertNotIn("selected_given_grid", r["outcomes"])
        with self.assertRaises(ValueError):
            counts.grids(docs, sample, dict(tests, extra={}), "grid")

    def test_a_split_literal_never_bridges_a_blank_or_failed_scan(self):
        for text, expected in (("目", 1), (" ", 0), (None, 0)):
            rows = [
                scan(t, i + 1) for i, t in enumerate(("研发费用 主要研发项", text, "名称项目目的项目进展"))
            ]
            r = counts.image_counts(
                {"img": {"sha256": "img", "pages": 3, "status": "blank"}}, {"img": rows}, "image"
            )
            self.assertEqual(r["literal"], expected)
            self.assertEqual(r["original"], expected)
            self.assertEqual(r["partial"], 1 - expected)
            self.assertEqual(r["thin"], 2 + expected)
            self.assertEqual(r["expense"], 1)
            self.assertNotIn("研发费用", json.dumps(r, ensure_ascii=False))

    def test_reject_stale_or_incomplete_scans(self):
        doc = {"sha256": "img", "status": "blank", "pages": 1}
        row = scan("字", 1)
        for key, value in (
            ("chars", True),
            ("chars", 2),
            ("status", "empty"),
            ("text", None),
            ("engine", "other"),
            ("page", True),
            ("sha256", "bad"),
            ("extra", 1),
        ):
            with self.subTest(key=key), self.assertRaises(ValueError):
                counts.image_text(doc, [dict(row, **{key: value})], "image")
        with self.assertRaises(ValueError):
            counts.image_text(doc, [], "image")
        with self.assertRaises(ValueError):
            counts.image_counts({"img": doc}, {}, "image")

    def test_ocr_arguments_and_outcomes(self):
        page = Mock()
        page.get_size.return_value = (2000, 1600)
        img = page.render.return_value.to_pil.return_value.convert.return_value
        img.size = (3, 2)
        img.width, img.height = img.size
        img.tobytes.return_value = b"123456"
        with patch.object(subprocess, "run") as launch:
            launch.return_value = SimpleNamespace(returncode=0, stdout=b"test")
            self.assertEqual(rd_ocr.recognize(page), ("ok", "test"))
            page.render.assert_called_once_with(scale=1.6, grayscale=True)
            self.assertEqual(launch.call_args.kwargs["input"], b"P5\n3 2\n255\n123456")
            self.assertEqual(launch.call_args.args[0][-1], "115")
            self.assertEqual(launch.call_args.kwargs["timeout"], 55)
            launch.return_value = SimpleNamespace(returncode=2)
            self.assertEqual(rd_ocr.recognize(page), ("engine", None))
            launch.side_effect = subprocess.TimeoutExpired(["test"], 55)
            self.assertEqual(rd_ocr.recognize(page), ("timeout", None))


class Sealed(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.out = self.root / "receipts"
        self.key = sha256(b"artificial").hexdigest()
        (self.root / "input").write_bytes(b"artificial")
        self.pins = {"grid": "grid", "image": "image", "original": "first"}
        self.doc = {"sha256": self.key, "status": "blank", "pages": 4, "path": "input"}

    def test_private_lock_stop_links_and_hash(self):
        with pages.receipts(self.out, True), self.assertRaises(BlockingIOError), pages.receipts(self.out):
            pass
        with self.assertRaises(FileExistsError), pages.receipts(self.out, True):
            pass
        with self.assertRaises(ValueError):
            pages.original(self.root, dict(self.doc, path="../input"))
        link = self.root / "link"
        link.symlink_to(self.root / "input")
        with self.assertRaises(ValueError):
            pages.original(self.root, dict(self.doc, path="link"))
        with self.assertRaises(ValueError):
            pages.original(self.root, dict(self.doc, sha256="wrong"))
        (self.out / "STOP").touch()
        with self.assertRaises(InterruptedError), pages.receipts(self.out):
            pass
        (self.root / ".git").touch()
        with self.assertRaises(ValueError), pages.receipts(self.root / "new", True):
            pass

    def test_resume_checks_every_image_and_rejects_mixed_workers(self):
        args = (self.root, {self.key: self.doc}, self.out, self.pins)

        def extract(_args, _raw, _n, indices):
            return [scan("字", i, self.key) for i in indices]

        with (
            pages.receipts(self.out, True),
            patch.object(rd_isolated, "extract", side_effect=extract) as start,
        ):
            first = pages.inspect_images(*args, ["worker"])
            self.assertEqual(start.call_count, 2)
            p = self.out / self.key / "2.json"
            p.unlink()
            self.assertEqual(first, pages.inspect_images(*args, ["worker"]))
            self.assertEqual(start.call_args.args[-1], [2])
            p.write_text(json.dumps(dict(scan("字", 2, self.key), engine="first")))
            with self.assertRaises(ValueError):
                pages.inspect_images(*args)
            p.unlink()
            p.symlink_to(self.root / "input")
            with self.assertRaises(ValueError):
                pages.inspect_images(*args)

    def test_replay_preserves_existing_inputs_and_rejects_changes(self):
        doc, record = example()
        sample = [
            {
                "pages": 2,
                "sample": "P",
                "sha256": self.key,
                "population": 1,
                "selected": 1,
                "stratum": "SZ-recent-1",
                "positive": True,
            }
        ]
        docs = {self.key: dict(doc, sha256=self.key, path="input")}
        pins = {"inputs": self.pins}
        with (
            patch.object(pages, "inputs", return_value=(docs, sample)),
            patch.object(rd_isolated, "command", return_value=["tool"]),
            patch.object(rd_isolated, "extract", return_value=record["checks"]) as extract,
        ):
            args = ("grids", self.root, self.root, self.out, pins, {})
            pins["grids"] = counts.grids(docs, sample, {"P": dict(record, sha256=self.key)}, "grid")
            self.assertEqual(pages.replay(*args, runtime=self.root), pages.replay(*args))
            extract.assert_called_once()
            (self.out / "unknown").touch()
            with self.assertRaises(ValueError):
                pages.replay(*args)
            with self.assertRaises(ValueError):
                pages.replay(*args, resume=True)

    def test_exclusions_precede_draw_and_pdf_access(self):
        data = [{"code": "reserved"}]
        with (
            patch.object(pages.holdout, "load_protocol"),
            patch.object(pages.holdout, "digest", return_value="p"),
            patch.object(pages.holdout, "frozen_sample", return_value=["reserved", *map(str, range(9))]),
            patch.object(pages, "locked", return_value=data) as locked,
        ):
            with self.assertRaisesRegex(ValueError, "boundary"):
                pages.inputs(self.root, {"sample": "s", "reports": "r"}, {"draw": "s", "protocol": "p"})
            locked.assert_called_once()

    def test_worker_bytes_and_reference_draw_are_sealed(self):
        data = json.loads(RD_PAGES.read_bytes())
        proof = data["inputs"]
        self.assertEqual(proof["sample"], json.loads(RD_COVERAGE.read_bytes())["draw"])
        for name, path in (("image", "rd_ocr.py"), ("grid", "rd_grid.py")):
            raw = Path(pages.__file__).with_name(path).read_bytes()
            self.assertEqual(proof[name], sha256(raw).hexdigest())
        self.assertEqual(sum(data["grids"]["pages"].values()), 15210)
        self.assertEqual(sum(data["ocr"]["pages"].values()), 1259)
