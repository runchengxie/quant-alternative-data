import hashlib
from pathlib import Path
import tempfile
import unittest

from src.quant_alternative_data.evaluation import discussion_replay as replay
from src.quant_alternative_data.evaluation import discussion_text as reference


def layout(body, head="第 三 节 管理层讨论与分析", end="第四节 公司治理", tail=""):
    return ("\n".join([head, end, "目录"]) + "\f前文\n" + head + "\n" + body +
            "\f正文\f" + tail + "\n" + end + "\n后文\f").encode()


class Boundaries(unittest.TestCase):
    def test_contents_and_partial_pages(self):
        raw = layout("企业𠀀 \u3000" * 810, end="第4节、公司治理、环境和社会", tail="补充")
        info, text = reference.locate(raw.decode())
        self.assertEqual(text, "企业𠀀"*810+"正文补充")
        self.assertEqual(info, dict(status="candidate", kind="discussion", start_page=2,
                                   end_heading_page=4, characters=2434, han=2434))
        self.assertEqual(reference.grams("𠀀企业𠀀企"), {"𠀀企业", "企业𠀀", "业𠀀企"})

    def test_older_heading_and_digit_runs(self):
        raw = layout("数额９1年" * 800, "第四章 经营情况讨论与分析", "第五章．重要事项")
        info, body = reference.locate(raw.decode())
        self.assertEqual(info["kind"], "operations")
        self.assertEqual(reference.NUMBERS.sub("#", body), "数额#年"*800+"正文")
        a = reference.grams(body)
        b = reference.grams(body.replace("９1", "３"))
        self.assertGreater(reference.measure(a, b)[2], 0)
        self.assertEqual(reference.measure(a, a), (len(a), len(a), 0))

    def test_failures_never_become_zero_distances(self):
        base = layout("甲"*2300).decode()
        for raw, reason in [
            (base + "\n第四节 公司治理", "ambiguous"),
            (base.replace("甲", "a"), "sparse"),
            (base.replace("甲", "�", 1), "sparse"),
            (base.replace("第 三 节", "第二节"), "boundary"),
            (base.replace("第 三 节", "第 三 章"), "ambiguous"),
            (base.replace("正文\f", ""), "boundary"),
            (base.replace("甲", ""), "length"),
            (base.replace("甲", "甲"*220), "length"),
        ]:
            with self.subTest(reason=reason):
                info, body = reference.locate(raw)
                self.assertEqual(info["status"], reason)
                self.assertIsNone(body)
        with self.assertRaises(ValueError):
            reference.measure(set(), {"abc"})

    def test_missing_2021_and_unreadable_title_page(self):
        for first, last in [("第二章 管理层讨论与分析", "第三章 公司治理"),
                            ("03 第三节\n管理层讨论与分析", "04 第四节\n公司治理")]:
            self.assertEqual(reference.locate(layout("甲"*3000, first, last).decode()),
                             ({"status": "boundary"}, None))


class FixedSample(unittest.TestCase):
    def test_single_version_contiguous_pair_and_no_pilot_reuse(self):
        rows = [dict(code=f"{i:06d}", year=str(year), sha256=f"{i}-{year}")
                for i in range(6) for year in (2023, 2024, 2025)]
        rows.append(rows[1] | dict(sha256="revision"))
        pilot, selected = replay.pairs(rows, pilot_count=1, sample_size=5)
        self.assertEqual(replay.pairs(rows[::-1], 1, 5), (pilot, selected))
        self.assertEqual(len(pilot), 1)
        self.assertEqual(len(selected), 8)
        self.assertFalse(set(pilot + ["000000"]) & {r["code"] for r in selected})
        missing = [r for r in rows if r["year"] != "2024"]
        self.assertEqual(replay.pairs(missing), ([], []))

    def test_export_needs_a_complete_replay_and_keeps_item_keys_out(self):
        statistics = replay.distribution([dict(pair_status="candidate", distance=0.2,
                                                  masked_distance=0.1, characters=8219, code="SECRET")])
        sample = statistics | dict(entries=174)
        full = statistics | dict(entries=11457)
        obj = dict(sample=sample, all=full, verified={"files": 597, "comparisons": 1},
                   page_review=dict(entries=18), annual={"2023": statistics},
                   sample_years={"2023": statistics}, private="SECRET")
        with self.assertRaises(ValueError):
            replay.publish(obj)
        obj["verified"]["files"] = 11457
        self.assertNotIn("SECRET", replay.publish(obj))
        obj["verified"]["comparisons"] = 0
        with self.assertRaises(ValueError):
            replay.publish(obj)

    def test_no_score_without_comparability(self):
        prior = dict(code="000001", status="candidate", kind="operations", year="2020")
        current = prior | {"year": "2021"}
        versions = replay.Counter([("000001", y) for y in (2020, 2021)])
        for change, why in [({"code": "000002"}, "no_prior_year"), ({"year": "2022"}, "no_prior_year"),
                            ({"status": "boundary"}, "current_missing"), ({"kind": "discussion"}, "different_section")]:
            self.assertEqual(reference.status(versions, current | change, prior), why)
        self.assertEqual(reference.status(versions, current, prior | {"status": "timeout"}), "prior_missing")
        versions["000001", 2020] += 1
        self.assertEqual(reference.status(versions, current, prior), "multiple_prior")
        versions["000001", 2021] += 1
        self.assertEqual(reference.status(versions, current, prior), "multiple_current")
        empty = replay.distribution([dict(pair_status="different_section", distance="", masked_distance="")])
        self.assertEqual(empty["usable"], 0)
        self.assertIsNone(empty["rank"])
        self.assertIsNone(empty["raw"])

    def test_rank_and_median_change_use_observed_pairs_only(self):
        rows = [dict(pair_status="candidate", distance=a, masked_distance=b, characters=c)
                for a, b, c in [(0.6, 0.4, 4000), (0.9, 0.85, 4200), (0.1, 0.5, 2600)]]
        stats = replay.distribution([*rows, dict(pair_status="prior_missing")])
        self.assertEqual((stats["entries"], stats["decreased"], stats["increased"]), (4, 2, 1))
        self.assertEqual(stats["characters"], 4000)
        self.assertAlmostEqual(stats["median_difference"], .05)
        self.assertAlmostEqual(stats["raw"] - stats["masked"], .1)
        self.assertAlmostEqual(stats["rank"], .5)


class Reproduction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        (self.folder/"layout").mkdir()
        self.receipts, self.report = [], []
        self.chosen = set()
        for year in (2023, 2024):
            raw = layout(("甲乙丙" + str(year))*620)
            key = hashlib.sha256(str(year).encode()).hexdigest()
            self.chosen.add(key)
            path = self.folder / "layout" / (key+".txt")
            path.write_bytes(raw)
            row = dict(code="000001", year=str(year), id=str(year), sha256=key, status="ok",
                       processed_at="2026-12-27T22:00:01+00:00", pages="4",
                       layout_sha256=hashlib.sha256(raw).hexdigest())
            self.receipts.append(row)
            info, sets = reference.parse(self.folder, row)
            out = dict.fromkeys(replay.PAIRED, "") | row | info
            out.update(versions=1, layout_at=row["processed_at"], prior_id="",
                       pair_status="no_prior_year")
            if self.report:
                shared, union, distance = reference.measure(earlier, sets[0])
                out.update(prior_id="2023", pair_status="candidate", shared=shared,
                           union=union, distance=distance, masked_distance=0.0)
            earlier = sets[0]
            self.report.append({k: str(v) for k, v in out.items()})

    def run_replay(self, report=None):
        return replay.replay(self.receipts, report if report is not None else self.report,
                             self.folder, self.chosen)

    def test_raw_and_masked_values_and_physical_bounds(self):
        self.assertEqual(self.run_replay(), dict(files=2, comparisons=1))
        for key, value in [("start_page", "1"), ("end_heading_page", "3"), ("distance", "NaN"),
                           ("masked_distance", "0.0001"), ("shared", "1"), ("id", "2234"),
                           ("prior_id", ""), ("pair_status", "different_section")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.run_replay([self.report[0], self.report[1] | {key: value}])
        with self.assertRaises(ValueError):
            self.run_replay(self.report[1:])
        with self.assertRaises(ValueError):
            self.run_replay(self.report[::-1])
        with self.assertRaises(ValueError):
            self.run_replay([self.report[0] | {"distance": "0"}, self.report[1]])

    def test_receipt_failure_layout_or_input_substitution(self):
        r = self.receipts[0]
        with self.assertRaises(ValueError):
            reference.parse(self.folder, r | {"pages": "3"})
        failed = r | {"status": "timeout", "layout_sha256": "", "pages": "0"}
        with self.assertRaises(ValueError):
            reference.parse(self.folder, failed)
        path = self.folder / "layout" / (r["sha256"]+".txt")
        path.write_bytes(layout("乙"*3000))
        with self.assertRaises(ValueError):
            self.run_replay()
        path.unlink()
        self.assertEqual(reference.parse(self.folder, failed), ({"status": "timeout"}, None))
        with self.assertRaises((ValueError, FileNotFoundError)):
            replay.frozen(self.folder, self.folder)
