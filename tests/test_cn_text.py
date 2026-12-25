"""Every text used here is SYNTHETIC."""
import json
import unittest

from src.quant_alternative_data.processing.cn_text import PATTERNS, features


def padded(text, size=10_000):
    """Fill `text`, which must be all Chinese, to `size` characters."""
    return text + "文" * (size - len(text))


class TextTests(unittest.TestCase):
    def assertTerms(self, group, text, **expected):
        found = features(text)["terms"][group]
        self.assertEqual({name: n for name, n in found.items() if n}, expected, text)

    def test_output_contract(self):
        result = features(padded("研发存货研发前五名供应商", 20_000))
        self.assertEqual(result, dict(
            status="ok", flags=[], chinese_chars=20_000,
            terms=dict(rd=dict(研究开发=0, 研发=2, 开发支出=0), inventory=dict(库存=0, 存货=1),
                       supplier_concentration=dict(前N名供应商=1, 最大供应商=0, 供应商集中=0,
                                                   采购集中=0, 依赖供应商=0)),
            counts=dict(rd=2, inventory=1, supplier_concentration=1),
            per_10000=dict(rd=1.0, inventory=0.5, supplier_concentration=0.5)))
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_rd_wording(self):
        self.assertTerms("rd", "研发投入、研发人员", 研发=2)
        self.assertTerms("rd", "研究与开发，研究开发支出，开发支出", 研究开发=2, 开发支出=1)
        self.assertTerms("rd", "调研发现，钻研发展，科研发明，教研发布，研究，开发")

    def test_inventory_wording(self):
        self.assertTerms("inventory", "存货跌价准备，库存商品，库存货物", 存货=1, 库存=2)
        self.assertTerms("inventory", "库存股，库存现金，保存货物，留存货币资金")

    def test_supplier_wording(self):
        self.assertTerms("supplier_concentration", "前五名供应商，前５大供应商，前10名供应商，前五供应商",
                         前N名供应商=4)
        self.assertTerms("supplier_concentration", "供应商集中度，供应商较为集中，采购集中度",
                         供应商集中=2, 采购集中=1)
        self.assertTerms("supplier_concentration", "不依赖单一供应商，第一大供应商，依赖少数供应商",
                         最大供应商=2, 依赖供应商=1)
        self.assertTerms("supplier_concentration", "供应商管理，前五名客户，主要供应商，集中采购")

    def test_layout_and_compatibility_characters_are_normalized(self):
        self.assertTerms("rd", "研\n  发 \f研\u3000发", 研发=2)
        self.assertEqual(features("⼀⽤")["chinese_chars"], 2)

    def test_only_chinese_characters_are_in_the_denominator(self):
        text = padded("研发")
        self.assertEqual(features(text + "ABC 123,456.78% ，。\n" * 50)["per_10000"],
                         features(text)["per_10000"])

    def test_short_text_is_flagged_but_keeps_its_rate(self):
        self.assertEqual(features(padded("研发"))["status"], "ok")
        result = features(padded("研发", 9_999))
        self.assertEqual((result["status"], result["flags"]), ("sparse", ["short_text"]))
        self.assertEqual(result["per_10000"]["rd"], 10_000 / 9_999)

    def test_low_chinese_share_is_flagged(self):
        self.assertEqual(features(padded("") + "1" * 40_000)["flags"], [])
        self.assertEqual(features(padded("") + "1" * 40_001)["flags"], ["low_chinese_share"])

    def test_invalid_text_has_no_rates(self):
        for text, flag in (("", "no_chinese"), (" \n\f", "no_chinese"), ("R&D 12%", "no_chinese"),
                           (padded("研发") + "\ufffd" * 200, "garbled"),
                           (padded("研发") + "\ue001" * 200, "garbled"),
                           (padded("研发") + "(cid:12)" * 200, "garbled"),
                           (padded("研发") + "锟斤拷" * 200, "garbled"),
                           (padded("研發存貨"), "traditional_chinese")):
            with self.subTest(flag=flag, text=text[-10:]):
                result = features(text)
                self.assertEqual((result["status"], result["flags"][0]), ("invalid", flag))
                self.assertEqual(result["per_10000"], dict.fromkeys(PATTERNS))
        self.assertEqual(features(padded("研发") + "\ue001" * 200)["counts"]["rd"], 1)

    def test_a_few_broken_characters_are_tolerated(self):
        self.assertEqual(features(padded("研发") + "\uf0fe" * 50)["status"], "ok")

    def test_non_text_is_flagged(self):
        for value in (None, b"text", 1, ["研发"]):
            with self.subTest(value=value):
                result = features(value)
                self.assertEqual((result["status"], result["flags"]), ("invalid", ["not_text"]))
                self.assertEqual((result["terms"], result["counts"]), (None, None))
                self.assertEqual(result.keys(), features("研发").keys())


if __name__ == "__main__":
    unittest.main()
