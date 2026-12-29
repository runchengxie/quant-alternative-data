from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.quant_alternative_data.evaluation import revenue_pages as pages


class OtherReaderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.path = self.root / 'source.pdf'
        self.path.write_bytes(b'placeholder')
        self.key = sha256(self.path.read_bytes()).hexdigest()
        self.file = dict(path=self.path.name, bytes=str(self.path.stat().st_size), sha256=self.key)
        self.window = dict(sha256=self.key, first=12, last=13)

    def test_only_adjacent_or_same_page(self):
        reading = dict(page="13", heading_page="12", columns="2", status="candidate", sha256=self.key)
        self.assertEqual(pages.window(reading, "split_page", 13), self.window)
        self.assertEqual(pages.window(reading | dict(heading_page="13"), "candidate", 13)["first"], 13)
        for delta in [dict(heading_page="11"), dict(page="12"), dict(columns="4"),
                      dict(status="conflict"), dict(page="14", heading_page="13")]:
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                pages.window(reading | delta, "split_page", 13)

    def test_no_escaping_or_changed_original(self):
        (self.root / "link.pdf").symlink_to(self.path)
        with pages.source(self.root, self.file) as stream:
            self.assertEqual(stream.read(), self.path.read_bytes())
        for delta in [dict(path="../source.pdf"), dict(path=str(self.path)), dict(path="link.pdf"),
                      dict(sha256="0" * 64), dict(bytes="1")]:
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                pages.source(self.root, self.file | delta)

    def test_only_use_committed_content(self):
        dest = self.root / "result.json"
        receipt = pages.record(self.window, "ok", "1 2")
        dest.write_text(json.dumps(receipt))
        self.assertEqual(pages.verified(self.window, dest), receipt)
        for delta in [dict(text="1 3"), dict(first=9), dict(sha256="0"*64),
                      dict(status="timeout"), dict(status="unexpected"), dict(unlisted=True)]:
            dest.write_text(json.dumps(receipt | delta))
            with self.subTest(delta=delta), self.assertRaises(ValueError):
                pages.verified(self.window, dest)

    @unittest.skipUnless(os.name == "posix", "Unix resource limits")
    def test_the_isolated_copy_fits_the_large_pdf(self):
        with self.path.open('r+b') as stream, patch.object(subprocess, "run") as run:
            stream.truncate(9968803)
            run.return_value = subprocess.CompletedProcess([], 0, b"annual", b"")
            self.assertEqual(pages.extract(stream, self.window, "runtime", "app.jar"), ("ok", "annual"))
            self.assertEqual(tuple(run.call_args.kwargs["pass_fds"]), (stream.fileno(),))
            self.assertIn("--ro-bind-data", run.call_args.args[0])
            self.assertIn("--unshare-all", run.call_args.args[0])
            with patch("resource.setrlimit") as setlimit:
                import resource
                run.call_args.kwargs["preexec_fn"]()
                setlimit.assert_any_call(resource.RLIMIT_FSIZE, (9968803, 9968803))

    def test_resume_uses_each_file_once_and_rechecks_its_source(self):
        output = self.root / "run"
        entries = [(self.file, self.window)]
        with patch.object(pages, "extract", return_value=("ok", "ab")) as fn, \
                patch.object(pages, "git_marker", return_value=False):
            output.mkdir()
            (output / 'STOP').touch()
            ready = {"source": "test"}
            (output / 'inputs.json').write_text(json.dumps(ready))
            with self.assertRaises(InterruptedError):
                pages.run(entries, self.root, output, None, None, ready, resume=True)
            fn.assert_not_called()
            (output / "STOP").unlink()
            with self.assertRaises(ValueError):
                pages.run(entries, self.root, output, None, None, {"source": "other"}, resume=True)
            receipt = pages.record(self.window, "ok", "ab")
            (output / (self.key + ".json")).write_text(json.dumps(receipt))
            self.assertEqual(pages.run(entries, self.root, output, None, None, ready, resume=True), {"ok": 1})
            fn.assert_not_called()
            with self.assertRaises(ValueError):
                pages.run(entries, self.root, output, None, None, ready, resume=True)
