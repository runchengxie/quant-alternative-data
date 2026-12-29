from dataclasses import asdict, replace
from decimal import Decimal as D
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import revenue_pairs as pairs, revenue_rows as rows
from src.quant_alternative_data.evaluation.income_check import index_income


HEAD = "3、合并利润表\n单位：人民币元\n项目  附注  2025 年度   2024 年度\n"
TEXT = "\n" + HEAD + "营业总收入  3,000.00  1,290.00\n其中：营业收入  注释 61  2,900.01   (1,146.0)"
RECEIPT = dict(sha256="a" * 64, layout_sha256="b" * 64, pages="1")
PROFILE = "股票代码 600000\n公司中文名称 示例股份有限公司\n统一社会信用代码 910000000000000005\n"


def profile(text=PROFILE):
    return rows.profile([text], "600000", lambda s: s.endswith("5"))


def filing(year, text=PROFILE):
    return dict(year=str(year), url=f"https://static.cninfo.com.cn/finalpage/{year+1}-04-28/123.PDF",
                capture=dict(evidence="retrieved"), issuer=profile(text), currency=True, outcome="agree")


class RevenueRowsTest(unittest.TestCase):
    def test_fields_have_separate_scales_and_coordinates(self):
        d = rows.independent([TEXT], 2025)
        self.assertEqual((d.amount, d.prior), (D("2900.01"), D("-1146.0")))
        self.assertEqual((d.step, d.prior_step), (D("0.01"), D("0.1")))
        self.assertEqual((d.page, d.title_line, d.years_line, d.line), (1, 2, 4, 6))
        java = {k: str(v) for k, v in asdict(d).items()} | RECEIPT | dict(status="candidate")
        java.pop("pages")
        self.assertEqual(rows.java_result(java, RECEIPT), d)
        for bad in [dict(title_line="7"), dict(page="2"), dict(line=""),
                    dict(currency="USD"), dict(status="row"), dict(prior_step="0"),
                    dict(prior="3.459"), dict(layout_sha256="x"), dict(extra=""), dict(status="unknown")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                rows.java_result(java | bad, RECEIPT)
        blocked = {k: "" for k in java} | dict(sha256=RECEIPT["sha256"],
                                                layout_sha256=RECEIPT["layout_sha256"], status="split_page")
        self.assertIsNone(rows.java_result(blocked, RECEIPT))

    def test_keep_parent_totals_bad_amounts_and_other_years_out(self):
        for a, b in [("合并利润表", "母公司利润表"), ("2024", "2023"),
                     ("其中：营业收入", "营业总收入"), ("2024 年度", "2024 年度（重述）"),
                     ("人民币元", "美元"), ("1,146.0", "11,46.0"), ("(1,146.0)", "—")]:
            with self.subTest(a=a, b=b):
                self.assertIsNone(rows.independent([TEXT.replace(a, b)], 2025))
        self.assertIsNone(rows.independent([TEXT, TEXT], 2025))
        self.assertIsNone(rows.independent([HEAD, "营业收入   2.00  1.00"], 2025))

    def test_round_only_to_printed_step_in_either_direction(self):
        first = replace(rows.independent([TEXT], 2025), amount=D("1150"), step=D(10))
        later = replace(first, prior=D("1145.00"), prior_step=D(".01"))
        self.assertEqual(rows.compare(first, later), "rounded")
        self.assertEqual(rows.compare(first, replace(later, prior=D("1144.99"))), "different")
        self.assertEqual(rows.compare(replace(first, amount=D("-1150")), replace(later, prior=D("-1145"))), "rounded")
        self.assertEqual(rows.compare(replace(first, amount=D("1145"), step=D(1)),
                                      replace(later, prior=D("1150"), prior_step=D(10))), "rounded")
        self.assertEqual(rows.compare(first, replace(later, prior=D("1150.00"))), "equal")

    def test_currency_and_identity_require_positive_evidence(self):
        d = rows.independent([TEXT.replace("人民币", "")], 2025)
        self.assertFalse(rows.confirmed_currency(d, profile()))
        disclosed = profile(PROFILE + "元、万元 指 人民币元、人民币万元")
        self.assertTrue(rows.confirmed_currency(d, disclosed))
        self.assertFalse(rows.confirmed_currency(replace(d, scale=3), disclosed))
        self.assertEqual(rows.identity(disclosed, profile(), "600000", "示例股份有限公司"), "registration")
        for other, status in [(PROFILE.replace("00005", "00006"), "review"),
                              (PROFILE.replace("示例", "新示例"), "name_change"),
                              (PROFILE.replace("600000", "600001"), "review"),
                              (PROFILE.split("统一")[0], "name_only")]:
            self.assertEqual(rows.identity(disclosed, profile(other), "600000", "示例股份有限公司"), status)

    def test_checkbox_question_is_not_an_answer(self):
        prompt = "公司是否需追溯调整或重述以前年度会计数据\n"
        for answer, status in [("□是 \uf052否", "no"), ("☑是 □否", "yes"), ("□是 □否", "unknown"),
                               ("", "unknown"), ("是□否", "unknown"), ("是否", "unknown")]:
            self.assertEqual(rows.unique(profile(prompt + answer), "adjustment"), status)

    def test_layout_and_receipt_chronology(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            raw = (TEXT + "\f").encode()
            path = folder / (RECEIPT["sha256"] + ".txt")
            path.write_bytes(raw)
            r = RECEIPT | dict(layout_sha256=sha256(raw).hexdigest())
            self.assertEqual(pairs.read_page_data(folder, r), [TEXT])
            with self.assertRaises(ValueError):
                pairs.read_page_data(folder, RECEIPT)
            with self.assertRaises(ValueError):
                pairs.read_page_data(folder, r | dict(pages="2"))
        doc = filing(2024) | dict(code="600000", sha256="a" * 64)
        record = dict(processed="2026-12-24T10:00:00+00:00", retrieved="")
        seen = dict(code=doc["code"], year=doc["year"], sha256=doc["sha256"], url_day="2025-04-28",
                    evidence="no_receipt", retrieved="", other_first_seen="", processed_utc=record["processed"])
        pairs.verify_capture(doc, record, seen)
        for delta in [dict(evidence="retrieved"), dict(url_day="2025-04-29"),
                      dict(other_first_seen="2026-12-25T00:00:00Z", evidence="seen_only")]:
            with self.assertRaises(ValueError):
                pairs.verify_capture(doc, record, seen | delta)


class PairedSampleTest(unittest.TestCase):
    def test_pinned_input_rejects_later_corrections_and_links(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "columns.csv"
            source.write_bytes(b"status\r\nsplit_page\r\n")
            expected = sha256(source.read_bytes()).hexdigest()
            self.assertEqual(pairs.pinned(source, expected), [{"status": "split_page"}])
            link = source.with_name("substitute.csv")
            link.symlink_to(source)
            with self.assertRaises(ValueError):
                pairs.pinned(link, expected)
            source.write_bytes(b"status\r\nrow\r\n")
            with self.assertRaises(ValueError):
                pairs.pinned(source, expected)
        with self.assertRaises(ValueError):
            pairs.unique([{"sha256": "a"}] * 2, "sha256")

    def test_publish_only_nested_counts(self):
        document = dict(outcome="agree", java=dict(status="candidate"), capture=dict(evidence="retrieved"))
        entry = dict(code="600000", numeric="different", identity="registration", listed=True,
                     renamed=False, screened=True, comparable_currency=True, adjustment="no",
                     capture=["retrieved", "retrieved"], documents=[document, document])
        other = entry | dict(code="000111", numeric="equal", adjustment="yes", capture=["retrieved", "seen_only"])
        s = pairs.totals([entry, other, dict(code="000222", numeric="multi_version")])
        self.assertEqual(s["retrieved"], dict(equal=0, rounded=0, different=1))
        rendered = pairs.public_counts(s | dict(review=[entry], raw="private"))
        self.assertIn('"pairs":3,"single":2', rendered)
        self.assertNotIn("600000", rendered)
        self.assertNotIn("private", rendered)
        for n in (True, "2", 1.0, -1, 2, 3):
            with self.subTest(n=n), self.assertRaises(ValueError):
                pairs.public_counts(s | dict(retrieved=s["retrieved"] | dict(different=n)))
        with self.assertRaises(ValueError):
            pairs.public_counts(s | dict(adjustment=s["adjustment"] | dict(different={})))

    def test_ambiguous_pair_excludes_both_years(self):
        d = {k: dict(code="600000", year="2024" if k != "b" else "2025",
                     status="multi_version", id=k) for k in "abc"}
        self.assertEqual(len(pairs.groups(d, d)["600000"]), 3)
        with self.assertRaises(ValueError):
            pairs.groups(d, d | {"b": d["b"] | dict(status="saved")})
        with self.assertRaises(ValueError):
            pairs.groups(d, {"b": d["b"]})
        with self.assertRaises(ValueError):
            pairs.groups({"a": d["a"]}, {"a": d["a"]})

    def test_exact_document_dates_and_types_do_not_substitute_for_each_other(self):
        master = dict(ts_code="600000.SH", list_date="20151119", delist_date="", fullname="示例股份有限公司")
        origin = dict(ts_code="600000.SH", end_date="20241231", f_ann_date="20250428",
                      report_type="1", revenue="1024.00")
        current = origin | dict(end_date="20251231", f_ann_date="20260428", revenue="2900.01")
        comp = origin | dict(report_type="4", f_ann_date="20260428", revenue="1030.00")
        a = replace(rows.independent([TEXT], 2025), amount=D("1024.00"))
        b = replace(a, amount=D("2900.01"), prior=D("1030.00"), prior_step=D(".01"))
        docs = (filing(2024), filing(2025))

        def test(records, names=(), files=docs):
            return pairs.classify(files, (a, b), master, names, index_income(records))
        q = test([origin, current, comp])
        self.assertTrue(q["screened"])
        self.assertEqual(q["numeric"], "different")
        self.assertFalse(test([origin, current])["screened"])
        self.assertFalse(test([origin, current, comp | dict(f_ann_date="20260429")])["screened"])
        self.assertFalse(test([origin | dict(report_type="5"), current, comp])["screened"])
        self.assertFalse(test([origin, current, comp, origin | dict(revenue="1030")])["screened"])
        self.assertFalse(test([origin, current, comp], [dict(ts_code="600000.SH", start_date="20250702")])["screened"])
        skip = test([], files=(docs[0], docs[1] | dict(outcome="java_only")))
        self.assertEqual(skip["numeric"], "unreadable")

    def test_sample_uses_separate_deterministic_groups(self):
        records = [dict(code=f"{i:06d}", numeric="different" if i < 2 else "equal") for i in range(30)]
        result = pairs.sample(records)
        self.assertEqual(len(result["equal"]), 8)
        self.assertEqual(len(result["different"]), 2)
        self.assertEqual(result, pairs.sample(reversed(records)))
