import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from src.quant_alternative_data.collection.cn_queue import plan
from src.quant_alternative_data.storage import git_marker


class QueueTests(unittest.TestCase):
    def test_scope(self):
        rows = [dict(as_of="20160429", security=f"00000{i}.SZ") for i in range(1, 5)]
        directory = [dict(category="A股", code=f"00000{i}", orgId=str(j))
                     for j, i in enumerate((1, 2, 3, 3))]
        self.assertEqual([r[-1] for r in plan(rows, directory, {("000001", "0")})],
                         ["pilot", "query", "ambiguous", "unmapped"])
        with self.assertRaises(ValueError):
            list(plan(rows * 2, directory))

    def test_only_empty_home_marker_is_exempt(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d).resolve()
            marker = root / ".git"
            marker.mkdir()
            self.assertTrue(git_marker(root))
            with patch.object(Path, "home", return_value=root):
                self.assertFalse(git_marker(root))
                (marker / "HEAD").touch()
                self.assertTrue(git_marker(root))
