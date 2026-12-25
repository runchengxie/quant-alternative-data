import csv
import unittest

from src.quant_alternative_data.research.cn_rd.review_headers import INDEX, candidate_page


class HeaderChecks(unittest.TestCase):
    def test_wrapped(self):
        self.assertEqual(candidate_page("封面\f主要研发项 序号 研发目的 项目进展 拟达到的目标\n目名称"), 2)

    def test_page_boundary(self):
        self.assertIsNone(candidate_page("主要研发项目\f项目目的拟达到"))

    def test_incidental_question(self):
        self.assertIsNone(candidate_page("用地项目进展如何？"))

    def test_review_coverage(self):
        with INDEX.open(encoding="utf-8") as stream:
            misses = {(r["code"], r["year"]) for r in csv.DictReader(stream)
                      if r["heading"] == "0"}
        with INDEX.with_name("exceptions.csv").open(encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len(rows), 27)
        self.assertEqual(misses, {(r["code"], r["year"]) for r in rows})
        self.assertEqual(sum(bool(r["table_page"]) for r in rows), 22)
