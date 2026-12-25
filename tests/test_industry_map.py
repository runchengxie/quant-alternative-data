"""Keep the published snapshot aligned with the public X1 records."""
import json
import re
import unittest

from src.quant_alternative_data.paths import ARTIFACTS, ROOT


class IndustryMapTests(unittest.TestCase):
    def test_source_links(self):
        sources = {}
        for name in ["public", "hynix-unreviewed", "annual-unreviewed"]:
            case = json.loads((ARTIFACTS / "x1" / f"{name}.json").read_text(encoding="utf-8"))
            self.assertFalse(case["synthetic"])
            for row in case["events"] + case["links"]:
                self.assertIsNone(row["reviewer"], "Revisit the snapshot after independent review")
                sources[row["id"]] = row["source"]
        html = (ROOT / "docs/industry.html").read_text(encoding="utf-8")
        data = html.split('id="records">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(data), sources)
        script = (ROOT / "docs/industry.js").read_text(encoding="utf-8")
        ids = re.findall(r"\['([a-z0-9-]+)'(?:,\d+)?\]", script)
        self.assertEqual(set(ids), set(sources))
