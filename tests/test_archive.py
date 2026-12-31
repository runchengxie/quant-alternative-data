import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.quant_alternative_data.collection.archive import (
    Source, check, default_config, fetch, inventory, load_paths, manifest_sources,
)


class Response(io.BytesIO):
    status = 200
    headers = {}


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "100.pdf"
        self.body = b"%PDF-1.7\nexample\n%%EOF\n"
        self.source = Source(self.file, hashlib.sha256(self.body).hexdigest(),
                             "https://static.cninfo.com.cn/finalpage/2020-01-02/100.PDF")

    def test_missing_and_corrupt_do_not_pass(self):
        self.assertEqual(check(self.source), "missing")
        self.file.write_bytes(b"other")
        self.assertEqual(check(self.source), "mismatch")
        with self.assertRaises(ValueError):
            fetch(self.source)
        self.assertEqual(self.file.read_bytes(), b"other")

    def test_resume_and_repeat_without_network(self):
        self.file.with_suffix(".pdf.part").write_bytes(self.body[:5])
        reply = Response(self.body[5:])
        reply.status = 206
        reply.headers = {"Content-Range": f"bytes 5-{len(self.body)-1}/{len(self.body)}"}
        with patch("src.quant_alternative_data.collection.archive.request", return_value=reply) as get:
            fetch(self.source)
            fetch(self.source)
            get.assert_called_once_with(self.source.url, 5)
        self.assertEqual(self.file.read_bytes(), self.body)

    def test_ignored_range_and_corrupt_response(self):
        self.file.with_suffix(".pdf.part").write_bytes(b"partial")
        with patch("src.quant_alternative_data.collection.archive.request", return_value=Response(b"bad")):
            with self.assertRaises(ValueError):
                fetch(self.source)
        self.assertFalse(self.file.exists())
        with patch("src.quant_alternative_data.collection.archive.request", return_value=Response(self.body)):
            fetch(self.source)
        self.assertEqual(check(self.source), "ok")

    def test_bad_range_preserves_partial(self):
        partial = self.file.with_suffix(".pdf.part")
        partial.write_bytes(b"abc")
        reply = Response(b"def")
        reply.status = 206
        reply.headers = {"Content-Range": "bytes 0-2/8"}
        with patch("src.quant_alternative_data.collection.archive.request", return_value=reply):
            with self.assertRaises(ValueError):
                fetch(self.source)
        self.assertEqual(partial.read_bytes(), b"abc")

    def test_manifest_rejects_escape_and_duplicate(self):
        p = self.root / "index.json"
        for names in [["../other"], ["/outside"], ["one", "one"], []]:
            p.write_text(json.dumps({"files": [{"path": n, "sha256": self.source.sha256}
                                               for n in names]}))
            with self.assertRaises(ValueError):
                manifest_sources(self.root, p)

    def test_explicit_config_and_domain_separation(self):
        c = self.root / "settings.toml"
        c.write_text('project = "quant/quant-alternative-data"\ndevelopment = "tasks/baseline"\n')
        paths = load_paths(self.root, c)
        self.assertEqual(paths.development, self.root/"quant/quant-alternative-data/tasks/baseline")
        c.write_text('project = "quant/quant-fundamental-research"\ndevelopment = "tasks/baseline"\n')
        paths = load_paths(self.root, c)
        self.assertEqual(paths.development, self.root/"quant/quant-fundamental-research/tasks/baseline")
        c.write_text('project = "quant-fundamental-research"\ndevelopment = "tasks/baseline"\n')
        paths = load_paths(self.root, c)
        self.assertEqual(paths.development, self.root/"quant-fundamental-research/tasks/baseline")
        for val in ["../bad", "quant/other", "/outside", "quant/quant-alternative-data/extra",
                    "quant/quant-fundamental-research/extra", "other/quant-fundamental-research"]:
            c.write_text(f'project = "{val}"\n')
            with self.assertRaises(ValueError):
                load_paths(self.root, c)

    def test_default_config_prefers_new_and_falls_back_to_old(self):
        config_root = self.root / "config"
        new = config_root / "projects/quant-fundamental-research/archive.toml"
        old = config_root / "projects/quant-alternative-data/archive.toml"
        self.assertEqual(default_config(config_root), new)
        old.parent.mkdir(parents=True)
        old.write_text('project = "quant-alternative-data"\n')
        self.assertEqual(default_config(config_root), old)
        new.parent.mkdir(parents=True)
        new.write_text('project = "quant/quant-fundamental-research"\n')
        self.assertEqual(default_config(config_root), new)

    def test_invalid_new_config_does_not_silently_switch_archives(self):
        new = self.root / "projects/quant-fundamental-research/archive.toml"
        old = self.root / "projects/quant-alternative-data/archive.toml"
        old.parent.mkdir(parents=True)
        old.touch()
        new.mkdir(parents=True)
        self.assertEqual(default_config(self.root), new)

    def test_private_project_root_without_workspace_relocation(self):
        config = self.root / "archive.toml"
        volume = self.root / "disk" / "quant-alternative-data"
        volume.mkdir(parents=True)

        def configure(root, batch="raw/intake"):
            config.write_text('project = "quant/quant-fundamental-research"\n'
                              'development = "tasks/dev"\n'
                              f'batch = "{batch}"\nproject_root = {json.dumps(str(root))}\n')

        configure(volume)
        paths = load_paths(self.root, config)
        self.assertEqual(paths.project, volume)
        self.assertEqual(paths.manifest, volume / "raw/intake/verified-sources.json")
        self.assertEqual(paths.development, volume / "tasks/dev")
        for invalid in ("quant-alternative-data", self.root, volume / "missing/quant-alternative-data"):
            configure(invalid)
            with self.assertRaises(ValueError):
                load_paths(self.root, config)
        configure(volume, "../escape")
        with self.assertRaises(ValueError):
            load_paths(self.root, config)
        configure(volume)
        (volume.parent / ".git").mkdir()
        with self.assertRaises(ValueError):
            load_paths(self.root, config)

        renamed = self.root / "disk2" / "quant-fundamental-research"
        renamed.mkdir(parents=True)
        configure(renamed)
        paths = load_paths(self.root, config)
        self.assertEqual(paths.project, renamed)
        self.assertEqual(paths.development, renamed / "tasks/dev")
        for invalid in ("quant-fundamental-research", self.root,
                        renamed / "missing/quant-fundamental-research",
                        self.root / "disk/quant/quant-fundamental-research"):
            configure(invalid)
            with self.assertRaises(ValueError):
                load_paths(self.root, config)

    def test_development_registry(self):
        sources = inventory(self.root)
        self.assertEqual(len(sources), 100)
        self.assertEqual(len({s.path for s in sources}), 100)
