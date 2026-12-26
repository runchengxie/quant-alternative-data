import csv
import json
import re
import unittest
from src.quant_alternative_data.paths import ROOT
from src.quant_alternative_data.research.cn_rd.audit_filings import flags, INDEX


class CoverageTests(unittest.TestCase):
    def test_matching(self):
        self.assertTrue(flags('主要研发项目名称 项目目的\n项目进展')['heading'])
        self.assertFalse(flags('目标 项目进展')['heading'])

    def test_panel_and_chart(self):
        with INDEX.open(encoding='utf-8') as source:
            rows = list(csv.DictReader(source))
        codes = {r['code'] for r in rows}
        years = list(map(str, range(2021, 2026)))
        self.assertEqual(len(codes), 20)
        self.assertEqual(len(rows), 100)
        self.assertEqual({(r['code'], r['year']) for r in rows},
                         {(c, y) for c in codes for y in years})
        self.assertEqual(len({r['sha256'] for r in rows}), 100)
        for r in rows:
            self.assertRegex(r['url'], r'^https://static\.cninfo\.com\.cn/finalpage/[0-9-]+/\d+\.PDF$')
        by_year = [[sum(int(r[k]) for r in rows if r['year'] == y) for y in years]
                   for k in ['heading', 'progress', 'investment']]
        html = (ROOT / 'docs/projects.html').read_text(encoding='utf-8')
        self.assertEqual(json.loads(re.search('const values=(.*?);', html)[1]), by_year)
        self.assertEqual(sum(all(r['heading'] == '1' for r in rows if r['code'] == c)
                             for c in codes), 8)
