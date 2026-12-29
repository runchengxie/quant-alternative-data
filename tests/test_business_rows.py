from decimal import Decimal
import unittest

from src.quant_alternative_data.evaluation import business_rows as br

NOTE = """61、营业收入和营业成本
单位：元
本期发生额 上期发生额
项目
收入 成本 收入 成本
主营业务 880.00 730.00 1,500.00 1,296.00
其他业务 120.00 110.00 (100.00) 10.00
合 计 1,000.00 840.00 1,400.00 1,306.00"""
INCOME = """3、合并利润表
单位：人民币元
项目 2025年度 2024年度
一、营业总收入 1,000.00 1,400.00
其中：营业收入 1,000.00 1,400.00
利息收入
已赚保费
手续费及佣金收入
二、营业总成本 905.00 1,380.00
其中：营业成本 七、61 840.00 1,306.00"""
ASSETS = """1、合并资产负债表
编制单位：示例股份有限公司
2025 年 12 月 31 日
单位：元
项目 期末余额 期初余额
流动资产：
资产总计 2000.00 1960.00"""
BANNER = "82\n示例股份有限公司 2025 年年度报告全文\n"


class BusinessRowsTest(unittest.TestCase):
    def test_exact_cells_not_a_derived_remainder(self):
        values, explicit = br.note(NOTE, 2025)
        self.assertFalse(explicit)
        self.assertEqual(len(values), 12)
        self.assertEqual(values[6], (Decimal("-100.00"), Decimal(".01")))
        for field in ("本期发生额", "上期发生额", "收入 成本 收入 成本", "主营业务",
                      "其他业务", "合 计", "120.00", "110.00", "(100.00)"):
            self.assertIsNone(br.note(NOTE.replace(field, ""), 2025))
        for a,b in (("本期发生额", "上期发生额"), ("120.00", "129.00"), ("元", "美元"),
                    ("单位：元", "单位：万元"), ("项目", "（经重述）"), ("110.00", "—"),
                    ("项目", "母公司报表"), ("合 计", "业务合计")):
            self.assertIsNone(br.note(NOTE.replace(a, b), 2025))
        self.assertIsNone(br.note(NOTE + "\n" + NOTE, 2025))

    def test_full_year_not_just_a_repeated_label(self):
        sample = NOTE.replace("本期发生额 上期发生额", "2025年度 2024年度").replace("单位：元", "单位:元币种:人民币")
        self.assertTrue(br.note(sample, 2025)[1])
        self.assertIsNone(br.note(sample, 2024))
        self.assertEqual(br.note(NOTE.replace("其他业务", BANNER + "其他业务"), 2025), br.note(NOTE, 2025))

    def test_two_statements_and_two_different_years(self):
        values, cny = br.income(INCOME, 2025)
        self.assertTrue(cny)
        self.assertEqual(values, br.note(NOTE, 2025)[0][-4:])
        self.assertIsNone(br.income(INCOME.replace("营业成本", "营业总成本"), 2025))
        self.assertIsNone(br.income(INCOME.replace("合并利润", "母公司利润"), 2025))
        self.assertIsNone(br.income(INCOME.replace("二、营业总成本", "母公司利润表\n二、营业总成本"), 2025))
        self.assertIsNone(br.income(INCOME, 2026))
        self.assertEqual(br.income(INCOME.replace("二、营业总成本", BANNER + "二、营业总成本"), 2025),
                         br.income(INCOME, 2025))

    def test_assets_must_be_the_consolidated_closing_balance(self):
        self.assertEqual(br.assets(ASSETS, 2025), ((Decimal("2000"), Decimal(".01")), False))
        long = ASSETS.replace("2025 年 12 月 31 日\n", "").replace("期末余额 期初余额", "2025年12月31日 2024年12月31日")
        self.assertEqual(br.assets(long, 2025), br.assets(ASSETS, 2025))
        for a,b in (("合并","母公司"), ("2025","2024"), ("12 月","6 月"),
                    ("期末余额 期初余额","期初余额 期末余额"), ("单位：元","单位：万元"),
                    ("资产总计","资产合计"), ("2000.00",""), ("流动资产","母公司资产负债表")):
            self.assertIsNone(br.assets(ASSETS.replace(a,b), 2025), a)

    def test_dated_balance_sheet_header_may_share_the_preparer_line(self):
        attached = ASSETS.replace("有限公司\n2025", "有限公司 2025").replace("日\n单位", "日  单位")
        explicit = ASSETS.replace("期末余额 期初余额", "2025年12月31日 2025年1月1日")
        for variant in [attached, attached.replace("日  单位", "日\n单位"), explicit,
                        explicit.replace("2025 年 12 月 31 日\n","")]:
            self.assertEqual(br.assets(variant, 2025), br.assets(ASSETS, 2025))
        for variant in [attached.replace("2025","2024"), attached.replace("12 月","9 月"),
                        attached.replace("日  单位","日  母公司单位"),
                        attached.replace("单位：元","单位：元 单位：万元"), attached.replace("单位：元","币种：美元"),
                        explicit.replace("2025年1月1日","2024年1月1日"),
                        explicit.replace("12 月 31 日","6 月 30 日"),
                        explicit.replace("2025年1月1日","2025年1月1日（调整后）")]:
            self.assertIsNone(br.assets(variant, 2025))

    def test_header_ends_when_balance_sheet_body_starts(self):
        border = ASSETS.replace("流动资产：", "流动资产：\n示例股份有限公司 2025 年年度报告全文")
        self.assertEqual(br.assets(border, 2025), br.assets(ASSETS, 2025))
        after = ASSETS.replace("单位：元\n", "").replace("流动资产：", "流动资产：\n单位：元")
        self.assertIsNone(br.assets(after, 2025))
        self.assertIsNone(br.assets(ASSETS.replace("流动资产：", "项目 期末余额 期初余额\n流动资产："), 2025))

    def test_banner_between_a_complete_header_and_current_assets(self):
        before = ASSETS.replace("流动资产：", "示例股份有限公司2025年年度报告全文\n流动资产：")
        self.assertEqual(br.assets(before, 2025), br.assets(ASSETS, 2025))
        for banner in ("2024年年度报告全文", "2025年年度报告全文更正后", "2025年母公司年度报告全文"):
            self.assertIsNone(br.assets(before.replace("2025年年度报告全文", banner), 2025))
