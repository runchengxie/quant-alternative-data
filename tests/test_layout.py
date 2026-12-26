"""Offline public entry points and the checkout's versioned input paths."""
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from urllib.parse import unquote, urlsplit

from src.quant_alternative_data.__main__ import COMMANDS
from src.quant_alternative_data.paths import ARTIFACTS, ROOT, example_path


def output(*args):
    return subprocess.check_output([sys.executable, "-B", *args], cwd=ROOT)


class LayoutTests(unittest.TestCase):
    def test_no_root_launchers_or_study_inputs(self):
        self.assertEqual(list(ROOT.glob("*.py")), [])
        for name in ("studies", "cn1_holdout"):
            self.assertFalse((ROOT / name).exists())
            self.assertTrue((ARTIFACTS / name).is_dir())

    def test_each_command_has_help(self):
        for name in COMMANDS:
            with self.subTest(command=name):
                self.assertIn(b"--help", output("-m", "src.quant_alternative_data", name, "--help"))

    def test_checkout_commands(self):
        def run(*args):
            return output("-m", "src.quant_alternative_data", *args)

        self.assertEqual(json.loads(run("cn1"))["before"]["issuer"], "300124")
        self.assertTrue(json.loads(run("commercial"))["projects"])
        self.assertEqual(json.loads(run("us1", "--ticker", "AMD"))["ticker"], "AMD")
        public = run("x1", "artifacts/x1/public.json", "--as-of", "2026-12-25T09:00:00+08:00")
        self.assertFalse(json.loads(public)["synthetic"])
        csv = run("milestones", "artifacts/examples/disclosures.csv", "--as-of", "2024-07-09")
        self.assertIn(b"batch_delivery", csv)

    def test_legacy_modules_share_state(self):
        for old, new in [
            ("archive", "collection.archive"),
            ("cninfo_index", "processing.cninfo_index"),
            ("coverage", "universe.coverage"),
            ("factor_probe", "evaluation.factor_probe"),
            ("cn1_holdout.development.evidence", "research.cn_rd.evidence"),
            ("us1.pilot", "research.us_earnings.pilot"),
            ("x1.compare", "research.cross_market.compare"),
        ]:
            with self.subTest(module=old):
                self.assertIs(import_module("src.quant_alternative_data." + old),
                              import_module("src.quant_alternative_data." + new))

    def test_previous_universe_imports(self):
        from src.quant_alternative_data.universe import _aware, _text, build_universe, selection
        self.assertIs(_aware, selection._aware)
        self.assertIs(_text, selection._text)
        self.assertIs(build_universe, selection.build_universe)

    def test_holdout_identity_survives_layout_change(self):
        draw = json.loads(output("-m", "src.quant_alternative_data", "holdout", "draw"))
        self.assertEqual(draw["protocol_sha256"],
                         "6551aec36df21613ab5b9afe8352516b942c86e452dee4849f00411235d1e51d")

    def test_only_bundled_names_have_a_fallback(self):
        other = Path("x1/custom.json")
        self.assertEqual(example_path(other), other)
        self.assertTrue((ARTIFACTS / "x1/synthetic.json").is_file())

    def test_local_links(self):
        for page in [*ROOT.glob("README*.md"), *(ROOT / "docs").glob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
                if not link.startswith(("https://", "http://", "#")):
                    path = unquote(urlsplit(link).path)
                    self.assertTrue(path and not Path(path).is_absolute(), link)
                    target = page.parent / path
                    self.assertTrue(target.exists(), f"{page.name} links to missing {link}")
