"""Only synthetic pages, distinct from the private development draw."""

import unittest
from types import SimpleNamespace

from src.quant_alternative_data.evaluation import rd_grid as grid


class PageChecks(unittest.TestCase):
    def test_project_rows_need_a_separate_description_under_the_header(self):
        first = ["主要研发项目\n名称", "项 目 目的", "项目进展", "拟达到的目标"]
        second = ["序号", "项目名称", "本期投入", "进展或阶段性成果", "技术水平"]
        self.assertTrue(grid.selected(grid.compact("".join(first))))
        self.assertTrue(grid.selected(grid.compact("".join(second))))
        table = [first, ["合计", "金额", "-", "-"], ["项目A", None, "完成验证", "-"]]
        self.assertEqual(
            grid.inspect_table(table, True), {"header": 1, "row": 3, "name": 1, "description": 3}
        )
        self.assertFalse(grid.inspect_table(table, False))
        value = grid.inspect_table([second, ["1", "乙", "31", "开发", "一级"]], True)
        self.assertEqual((value["name"], value["description"]), (2, 4))

    def test_rejects_funding_total_only_merged_and_empty_grids(self):
        for header in (
            ["项目名称", "进度", "募集资金"],
            ["项目名称", "金额", "预算"],
            ["项目名称", "项目进展目标"],
            ["项目名称", "进展", "投资进度"],
            ["项目名称", "项目名称", "目标", "项目进展"],
        ):
            self.assertIsNone(grid.inspect_table([header, ["甲", "描述", "目标", "开发"]], True))
        for body in ([], [["-", "x", "y"]], [["甲", "-", "金额"]], [["总计", "目标", "进展"]], [["乙"]]):
            self.assertIsNone(grid.inspect_table([["项目内容", "项目目标", "技术水平"], *body], True))

    def test_pages_are_numbered_from_the_original(self):
        class Fake:
            page_number = 3

            def extract_tables(self):
                return [[], [["研发项目名称", "目标", "项目进展"], ["乙", "更快", "验证"]]]

            def close(self):
                self.closed = True

        page = Fake()
        rows = [{"status": "no_heading"}, {"status": "blank"}, {"status": "inspect", "context": True}]
        with self.assertRaises(ValueError):
            grid.inspect_grids(rows, SimpleNamespace(pages=[]))
        grid.inspect_grids(rows, SimpleNamespace(pages=[page]))
        self.assertEqual(rows[2]["table"], 2)
        self.assertEqual(rows[2]["row"], 2)
        self.assertTrue(page.closed)
        with self.assertRaises(ValueError):
            grid.inspect_grids(rows, SimpleNamespace(pages=[page]))

    def test_preserves_blank_pages_and_does_not_mix_pages(self):
        class Page:
            def __init__(self, body):
                self.body = body

            def get_textpage(self):
                return self

            def get_text_bounded(self):
                return self.body

            def close(self):
                pass

        pages = [Page(s) for s in ("　", "研发 项目 名称", "募集资金项目名称 进度", "项目内容 目标", "费用")]
        results = grid.page_index(pages)
        self.assertEqual(
            [r["status"] for r in results], ["blank", "inspect", "no_heading", "inspect", "no_heading"]
        )
        self.assertFalse(results[3]["context"])
