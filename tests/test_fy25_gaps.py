from hashlib import sha256
import json
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from src.quant_alternative_data.collection import fy25_batch as batch, fy25_gaps as gaps
from src.quant_alternative_data.collection import cn_collect as ci

JOB = dict(code="000001", org="test1", fy25=True, start="2026-01-01")
FORM = dict(stock="000001,test1", seDate="2026-01-01~2026-12-24")


def record(n=1, suffix=""):
    return dict(announcementId=str(n), secCode=JOB["code"], orgId=JOB["org"],
                announcementTime=int(datetime(2026, 4, n, tzinfo=ci.CHINA).timestamp()*1000),
                adjunctUrl=f"finalpage/2026-04-0{n}/{n}.PDF", announcementTitle="2025年年度报告"+suffix)


def page(*records):
    return dict(announcements=list(records), totalAnnouncement=len(records), hasMore=False)


class GapTests(unittest.TestCase):
    def test_held_and_conflict(self):
        for held, ids, expected in [({}, set(), "missing_original"), ({}, {"1"}, "id_conflict"),
                                    ({("000001", "2025"): {"2"}}, {"2"}, "held_other_version"),
                                    ({("000001", "2025"): {"1"}}, {"1"}, "held")]:
            self.assertEqual(gaps.assess(JOB, [page(record())], held, ids)["status"], expected)

    @patch.object(ci, "build_form", return_value=FORM)
    def test_supplement_avoids_duplicate_across_archives(self, _form):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            base, extra = folder/"base.csv", folder/"extra.csv"
            base.write_text("code,year,url,sha256,path\n")
            pdf = folder/"1.PDF"
            pdf.write_bytes(b"%PDF-1.4\n%%EOF")
            url = "https://static.cninfo.com.cn/" + record()["adjunctUrl"]
            extra.write_text(base.read_text() +
                             f"000001,2025,{url},{sha256(pdf.read_bytes()).hexdigest()},{pdf}\n")
            with patch.object(ci, "fetch", return_value=json.dumps(page(record())).encode()):
                ci.collect(FORM, folder/"000001")
            def result():
                return gaps.audit([JOB], folder, gaps.combined_registry(base, [extra]))[0]
            self.assertEqual(result()["status"], "held")
            pdf.write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "hash mismatch"):
                result()

    def test_versions_and_owner(self):
        for item, expected in [(record(2), "several_clean_titles"),
                               (record(2, "（已取消）"), "cancelled"),
                               (dict(record(2), orgId="other"), "check_org")]:
            result = gaps.assess(JOB, [page(record(), item)], {}, set())
            self.assertEqual(result["status"], expected)

    def test_competing_filename_stops_collection(self):
        duplicate = record(2, "_20260428_195531")
        for documents in ([record(), duplicate], [duplicate, record()]):
            result = gaps.assess(JOB, [page(*documents)], {}, set())
            self.assertEqual(result["status"], "unclear_title")
            self.assertNotIn("adjunct_path", result)
            self.assertEqual(len(result["versions"]), 2)

    def test_page_integrity(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()/"000001"
            with patch.object(ci, "fetch", return_value=json.dumps(page(record())).encode()):
                ci.collect(FORM, folder)
            self.assertEqual(len(gaps.pages_for(folder, FORM, set())), 1)
            with self.assertRaisesRegex(ValueError, "Excluded"):
                gaps.pages_for(folder, FORM, {"000001"})
            with (folder/"page-0001.json").open("ab") as f:
                f.write(b" ")
            with self.assertRaisesRegex(ValueError, "Receipt mismatch"):
                gaps.pages_for(folder, FORM, set())

    def test_refusal_stops_after_checkpoint(self):
        rows = [dict(gaps.assess(JOB, [page(record(i))], {}, set()), code=f"{i:06d}") for i in (1, 2, 3)]
        with TemporaryDirectory() as tmp, patch.object(batch.cn_pdf, "download",
                side_effect=[b"%PDF-1.4\n%%EOF", ValueError("429")]) as download, \
                patch.object(batch.shutil, "disk_usage") as disk:
            disk.return_value.free = 200 * 1024**3
            output = Path(tmp).resolve()
            pauses = []
            with self.assertRaisesRegex(ValueError, "429"):
                batch.collect(rows, output, set(), lambda *a: None, pauses.append)
            self.assertEqual(len((output/"events.jsonl").read_text().splitlines()), 1)
            self.assertEqual(pauses, [2.2, 2.2])
            with self.assertRaises(FileExistsError):
                batch.collect(rows, output, set(), lambda *a: None)
            self.assertEqual(download.call_count, 2)

    def test_limits(self):
        with TemporaryDirectory() as tmp:
            for rows in [[dict(code="000001", status="pending")],
                         [dict(code=f"{i:06d}", status="held") for i in range(batch.LIMIT+1)]]:
                with self.assertRaises(ValueError):
                    batch.collect(rows, Path(tmp), set(), lambda *a: None)
            with self.assertRaises(ValueError):
                batch.collect([], Path("relative"), set(), lambda *a: None)

    def test_predecessor(self):
        progress = dict(state="complete", unique=10000, index_queries=5483, error="")
        self.assertTrue(batch.ready(progress))
        self.assertFalse(batch.ready(dict(progress, state="index")))
        for update in [dict(state="stopped"), dict(error="403"), dict(index_queries=5482), dict(unique=9999)]:
            with self.assertRaises(ValueError):
                batch.ready(dict(progress, **update))

    def test_empty_queue_cannot_write_in_git(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root/".git").mkdir()
            with self.assertRaisesRegex(ValueError, "outside Git"):
                batch.collect([], root, set(), lambda *a: None)
            self.assertFalse((root/"pdf").exists())
