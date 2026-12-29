"""Synthetic fixtures for the archived document screen. No blind PDFs or labels."""

import csv
import unittest
from collections import Counter
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from src.quant_alternative_data.evaluation import rd_archive as cli
from src.quant_alternative_data.evaluation import rd_coverage as study
from src.quant_alternative_data.evaluation import rd_inventory as intake
from src.quant_alternative_data.evaluation import rd_review as review
from src.quant_alternative_data.evaluation import rd_text as text


def stub(n, code="000001", year="2023"):
    return {"code": code, "year": year, "url": f"{n}.PDF", "sha256": f"{n:064x}", "batch": "base"}


def record(n, positive=False, code=None, year="2024", **extra):
    code = code or f"00{n:04}"
    return (
        dict(
            stub(n, code, year),
            status="ok",
            group="expansion",
            exchange=intake.exchange(code),
            sector="a",
            characters=2000,
            registration="unit",
            expense=1,
            progress=0,
            investment=0,
            heading_page=int(positive),
            nearby_page=0,
            outlook_page=0,
            pages="2",
        )
        | extra
    )


class Inventory(unittest.TestCase):
    def test_reserved_issuer_goes_no_further(self):
        with self.assertRaises(ValueError):
            intake.eligible([stub(1)], {"000001"}, [])
        with self.assertRaises(ValueError):
            intake.exchange("00001")
        with self.assertRaises(ValueError):
            intake.exchange("900001")

    def test_pilot_hash_vs_other_years_and_versions(self):
        docs = [stub(1), stub(2, year="2024"), stub(3, "688900"), stub(4, "688900"), stub(5, "600001")]
        result = intake.eligible(docs, set(), docs[:1])
        self.assertEqual(
            [r["group"] for r in result.values()],
            ["pilot", "other_pilot_year", "versions", "versions", "expansion"],
        )
        self.assertEqual(result[docs[-1]["sha256"]]["exchange"], "SH")
        for pilot in ([stub(3, "688900")], [stub(1, year="2021")], [stub(6)]):
            with self.assertRaises(ValueError):
                intake.eligible(docs, set(), pilot)

    def test_receipt_collision_and_unreadable(self):
        d = stub(1)
        docs = intake.eligible([d], set(), [])
        ok = dict(d, id="1", layout_sha256="0" * 64, pages="4", status="ok")
        with self.assertRaises(ValueError):
            intake.attach(docs, [dict(ok, id="2")], "saved")
        with self.assertRaises(ValueError):
            intake.attach(docs, [dict(ok, status="timeout")], "missing")
        intake.attach(docs, [dict(ok, status="timeout", layout_sha256="", pages="0")], "missing")
        with self.assertRaises(ValueError):
            intake.attach(docs, [ok], "saved")
        self.assertEqual(study.count(list(docs.values()))["failures"], {"timeout": 1})

    def test_blank_layout_is_a_retained_read_failure(self):
        d = record(1)
        blank = dict(d, status="blank")
        self.assertEqual(cli.verify([blank], {d["sha256"]: d}), [blank])
        self.assertEqual(study.count([blank])["read"], 0)
        for bad in ([], [dict(blank, code="000222")], [dict(blank, status="timeout")], [d, d]):
            with self.assertRaises(ValueError):
                cli.verify(bad, {d["sha256"]: d})


class Readers(unittest.TestCase):
    def test_whitespace_page_crossings_and_radii(self):
        got = text.locate(["", "研发费用\u3000主要研发项目名称", "项目目的项目进展拟达到"])
        self.assertEqual((got["heading_page"], got["nearby_page"], got["expense"]), (2, 0, 1))
        line = "主要研发" + "𠮷" * 36 + "研发目的" + "一" * 37 + "拟达到"
        self.assertEqual(text.locate(["", line])["nearby_page"], 2)
        self.assertEqual(text.locate([line.replace("拟", "又拟")])["nearby_page"], 0)

    def test_independent_outlook_rule(self):
        left = "项目 名 称"
        fields = "进展技术水平具体应用前景"
        line = left + "𠮷" * (120 - len(fields))
        self.assertEqual(text.locate([left + fields])["outlook_page"], 1)
        self.assertEqual(text.locate([left, line + fields])["outlook_page"], 2)
        self.assertEqual(text.locate([line + "过" + fields])["outlook_page"], 0)
        self.assertEqual(text.locate([left, fields])["outlook_page"], 0)
        self.assertEqual(text.locate([left + fields[2:]])["outlook_page"], 0)

    def test_registration_check(self):
        reg = "91" + "A" * 16
        paper = ["000005\n统一社会信用代码：" + reg]
        self.assertEqual(
            text.registration(paper, "000005", lambda n: n == reg), sha256(reg.encode()).hexdigest()
        )
        self.assertIsNone(text.registration(paper, "000005", lambda n: False))
        self.assertIsNone(text.registration(paper, "000009", lambda n: True))
        self.assertIsNone(text.registration(paper + ["证券代码：000888"], "000005", lambda n: True))

    def test_against_exact_bytes_and_java(self):
        with TemporaryDirectory() as t:
            folder = Path(t)
            raw = "项目进展\f".encode()
            d = dict(record(1), source="saved", pages="1", layout_sha256=sha256(raw).hexdigest())
            key = d["sha256"]
            path = folder / (key + ".txt")
            path.write_bytes(raw)
            java = {"sha256": key, "layout_sha256": d["layout_sha256"]} | {
                k: str(v) for k, v in text.locate(["项目进展"]).items()
            }

            def scan(values):
                return list(text.scan({key: d}, "saved", folder, values, bool, folder / "STOP"))

            self.assertEqual(scan({key: java})[0]["progress"], 1)
            for data in ({}, {key: dict(java, heading_page="1")}, {key: java, "extra": java}):
                with self.assertRaises(ValueError):
                    scan(data)
            path.write_bytes(b"wrong\f")
            with self.assertRaises(ValueError):
                scan({key: java})

            (folder / "STOP").touch()
            with self.assertRaises(InterruptedError):
                scan({key: java})


class Coverage(unittest.TestCase):
    def test_duplicate_or_stale_sector_assignments_are_unknown(self):
        import duckdb

        with TemporaryDirectory() as t, duckdb.connect(config={"threads": 1}) as db:
            path = str(Path(t) / "map.parquet")
            db.execute("""create table membership (symbol varchar,industry_system varchar,
                effective_date varchar, end_date varchar,industry_code varchar)""")
            db.executemany(
                "insert into membership values (?, 'sw2021_l3',?,?,?)",
                [
                    ("000001.SZ", "20240101", "20241231", "old"),
                    ("000001.SZ", "20241231", "", "a"),
                    ("000002.SZ", "20250101", "", "future"),
                    ("000003.SZ", "20010101", "", "b"),
                    ("000003.SZ", "20010101", "", "b"),
                    ("000004.SH", "20010101", "", "x"),
                ],
            )
            db.execute("copy membership to ? (format parquet)", [path])
            mapping = study.sector_map(db, [record(i) for i in range(1, 5)], [path])
        self.assertEqual(mapping, {("000001", "2024"): "a"})

    def test_venue_pairs_share_the_same_sector_and_year(self):
        rows = []
        for i in range(22):
            venue = "60" if i % 2 else "00"
            rows.append(
                record(i, i % 2 == 0 or i < 10, code=venue + f"{i:04}", sector="a" if i < 10 else "b")
            )
        rows.append(record(23, True, year="2022"))
        rows.append(record(24, False, sector=study.UNKNOWN))
        stats = study.matched(rows)
        self.assertEqual(stats["cells"], 2)
        self.assertEqual(stats["SH"]["hit"], 0.5)
        self.assertEqual(stats["SZ"]["hit"], 1)
        self.assertEqual(stats["SH"]["read"], 11)
        self.assertEqual(study.matched(rows[:4])["SZ"]["hit"], None)

    def test_missing_year_and_registration_change(self):
        rows = [
            record(1, True),
            record(2, False, "000001", "2025"),
            record(3, True),
            record(4, True),
            record(5, True, "000004", "2025", registration=None),
        ]
        fixed = study.fixed(rows, ["2024", "2025"], False)
        self.assertEqual((fixed["codes"], fixed["loss"], fixed["gain"], fixed["always"]), (2, 1, 0, 1))
        self.assertEqual(study.fixed(rows, ["2024", "2025"], True)["codes"], 1)
        rows[1]["registration"] = "other"
        self.assertEqual(study.fixed(rows, ["2024", "2025"], True)["codes"], 0)

    def test_candidates_not_counts_of_phrases(self):
        rows = [
            record(1, True, nearby_page=3, outlook_page=1),
            record(2, outlook_page=3),
            record(3),
            record(4, status="timeout"),
        ]
        stats = study.count(rows)
        self.assertEqual(
            [
                stats[k]
                for k in (
                    "files",
                    "read",
                    "hit",
                    "outlook",
                    "extended",
                    "expense_no_hit",
                    "expense_no_either",
                )
            ],
            [4, 3, 1, 2, 2, 2, 1],
        )
        self.assertEqual(study.summarize(rows)["assignment"]["expansion"]["files"], 4)


class Sample(unittest.TestCase):
    def test_stable_disjoint_draw_and_known_small_cells(self):
        rows = [record(i, positive=i < 24) for i in range(27)]
        rows.extend(
            [record(30, group="pilot"), record(31, status="blank"), record(32, group="other_pilot_year")]
        )
        sample = review.draw(rows)
        self.assertEqual(sample, review.draw(list(reversed(rows))))
        self.assertEqual(len(sample), 15)
        self.assertEqual([r["sample"] for r in sample], [f"R{i:02}" for i in range(1, 16)])
        order = [sha256(("filing-atlas-rd-v1\n" + r["sha256"]).encode()).digest() for r in sample]
        self.assertNotEqual(order, sorted(order))
        self.assertEqual(sum(d["positive"] for d in sample), 12)
        self.assertEqual(
            {d["sha256"] for d in sample if not d["positive"]}, {r["sha256"] for r in rows[24:27]}
        )
        with self.assertRaises(ValueError):
            review.draw(rows + rows)

    def test_precision_and_recall_use_inverse_sampling_probabilities(self):
        sample = review.draw([record(i, i < 24) for i in range(27)])
        labels = {d["sample"]: True for d in sample}
        rates = review.score(sample, labels)
        self.assertEqual(rates["precision"], 1)
        self.assertAlmostEqual(rates["recall"], 24 / 27)
        self.assertLess(rates["precision_bounds"][0], 1)
        self.assertAlmostEqual(rates["recall_bounds"][1], 24 / 27)
        with self.assertRaises(ValueError):
            review.score(sample, dict(labels, extra=False))

    def test_census_and_undefined_rates(self):
        sample = review.draw([record(1), record(2)])
        rates = review.score(sample, {d["sample"]: False for d in sample})
        self.assertIsNone(rates["precision"])
        self.assertIsNone(rates["recall"])
        self.assertEqual(rates["recall_bounds"], [None, None])
        self.assertEqual(review.bounds(4, 4, 3, 1), (3, 3))
        self.assertGreater(review.bounds(100, 12, 0, 1)[1], 0)
        self.assertLess(review.bounds(100, 12, 12, 1)[0], 100)
        self.assertGreaterEqual(review.bounds(100, 12, 1, 5)[1], review.bounds(100, 12, 1, 1)[1])

    def test_exact_coverage_across_every_possible_small_sample(self):
        outcomes = list(combinations(range(12), 5))
        for truth in range(13):
            counts = Counter(sum(i < truth for i in pick) for pick in outcomes)
            for groups in (1, 4):
                included = 0
                for value, frequency in counts.items():
                    low, high = review.bounds(12, 5, value, groups)
                    if low <= truth <= high:
                        included += frequency
                self.assertGreaterEqual(included / len(outcomes), 1 - 0.05 / groups)

    def test_review_needs_all_pages_and_an_identified_witness(self):
        sample = review.draw([record(1, True, pages="3")])
        key = sample[0]["sample"]
        with TemporaryDirectory() as t:
            path = Path(t) / "review.csv"
            review.template(path, sample)
            with path.open() as f:
                data = list(csv.reader(f))
            self.assertEqual(len(data), 4)
            self.assertNotIn("positive", data[0])
            with self.assertRaises(ValueError):
                review.manual(path, sample)
            for row in data[1:]:
                row[2:] = ["absent", "", "reader"]

            def load(rows):
                with path.open("w", newline="") as f:
                    csv.writer(f).writerows(rows)
                return review.manual(path, sample)

            self.assertEqual(load(data), {key: False})
            data[1][2] = "table"
            with self.assertRaises(ValueError):
                load(data)
            data[1][3] = "project with goal, first row"
            self.assertEqual(load(data), {key: True})
            for changed in (data[:-1], data + [data[-1]]):
                with self.assertRaises(ValueError):
                    load(changed)


class PublicCounts(unittest.TestCase):
    def test_only_intended_counts_reach_the_chart(self):
        from src.quant_alternative_data.evaluation.rd_public import release

        rows = [record(i, True, prefix + f"{i:04}") for i, prefix in enumerate(["00", "30", "60", "68"] * 5)]
        rows.extend([record(50, group="pilot"), record(51, group="other_pilot_year")])
        stats = study.summarize(rows)
        stats["draw"] = {"reports": 2, "pages": 10, "private": "ignored"}
        stats["all"]["extra_field"] = "ignored"
        public = release(stats)
        self.assertNotIn("ignored", repr(public))
        self.assertEqual(public["boards"]["68"], [5, 5, 5, 5, 5])
        self.assertEqual(public["paired"]["SH"], [10, 1.0, 1.0])
        stats["recent"]["read"] = "sensitive"
        with self.assertRaises(ValueError):
            release(stats)

    def test_committed_counts_match_the_reviewed_module(self):
        from src.quant_alternative_data.paths import ROOT

        page = ROOT / "docs" / "rd-screen-data.mjs"
        self.assertEqual(
            sha256(page.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
            "8ce93e9461aa8a5adee202552355f2932deedb78c78fd271cbfa9da12640e814",
        )
