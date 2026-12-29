import hashlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import UTC, date, datetime
from pathlib import Path

from src.quant_alternative_data.collection.tw_audit import audit, compare_history
from src.quant_alternative_data.collection.tw_daily import store


def snapshot(issued="1151228", title="A & B", body="detail"):
    item = {
        "出表日期": issued,
        "發言日期": "1151227",
        "發言時間": "71903",
        "公司代號": "0001",
        "主旨": title,
        "說明": body,
    }
    return json.dumps([item, item]).encode()


def row(day="115/12/27", market="sii", title="A&amp;B", number=0):
    return (
        f"<tr><td>&nbsp;{day}</td><td>07:19:03</td><td><pre>0001</pre></td>"
        f"<td>Issuer</td><td>{title}</td><td><form name='{market}_fm{number}'>"
        "<input type='hidden' value='detail'></form></td></tr>"
    )


class TaiwanArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = self.root / "daily.sqlite"
        self.receipt = datetime(2026, 12, 27, 17, tzinfo=UTC)
        self.digest = store(self.root, snapshot(), self.receipt)["sha256"]

    def test_repeated_receipt_and_changed_detail(self):
        store(self.root, snapshot(), self.receipt)
        store(self.root, snapshot(body="revised"), self.receipt)
        before = self.db.read_bytes()
        report, events = audit(self.root)
        self.assertEqual(before, self.db.read_bytes())
        self.assertEqual(len(events), 2)
        self.assertEqual([p["added"] for p in report["pulls"]], [1, 0, 1])
        self.assertEqual(report["pulls"][0]["received_taipei"], "2026-12-28T01:00:00+08:00")
        self.assertEqual(report["pulls"][0]["announced"], {"2026-12-27": 1})
        self.assertEqual(report["pulls"][0]["sha256"], self.digest)
        result = compare_history(events, date(2026, 12, 27), row().encode())
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["daily_collisions"], 1)

    def test_missing_issue_day_does_not_imply_a_missing_announcement(self):
        store(self.root, snapshot(issued="1151230"), datetime(2026, 12, 30, tzinfo=UTC))
        report, events = audit(self.root)
        self.assertEqual(report["unobserved_issue_dates"], ["2026-12-29"])
        self.assertEqual(len(events), 1)
        self.assertEqual(report["pulls"][-1]["added"], 0)

    def test_distinct_clocks_and_same_count_different_members(self):
        _, events = audit(self.root)
        raw = (row(market="otc") + row("115/12/26", number=1) + row()).encode()
        result = compare_history(events, date(2026, 12, 27), raw)
        self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["other_dates"], 1)
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["history_only"], 0)
        self.assertEqual(result["daily_only"], 0)
        different = compare_history(events, date(2026, 12, 27), row(title="Changed").encode())
        self.assertEqual(different["matched"], 0)
        self.assertEqual(different["history_only"], 1)
        self.assertEqual(different["daily_only"], 1)

    def test_invalid_or_incomplete_history_does_not_claim_an_empty_day(self):
        _, events = audit(self.root)
        for raw in (
            "",
            row(market="otc"),
            row()[:-6],
            row(day="115/13/01"),
            row(title=" "),
            row(day="115/12/26"),
            row().replace("07:19", "27:19"),
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                compare_history(events, date(2026, 12, 27), raw.encode())

    def test_decode_daily_character_references_only_for_visible_comparison(self):
        store(self.root, snapshot(title="X &#12040;"), self.receipt)
        _, events = audit(self.root)
        raw = (row() + row(title="X&#12040;", number=1)).encode()
        result = compare_history(events, date(2026, 12, 27), raw)
        self.assertEqual(result["matched"], 2)
        self.assertEqual(result["matched_before_daily_decode"], 1)
        self.assertIn("X &#12040;", {r[2] for r in events.values()})

    def test_changed_content_or_index_fails_closed(self):
        path = self.root / (self.digest + ".json")
        path.write_bytes(snapshot(title="edited"))
        with self.assertRaisesRegex(ValueError, "digest"):
            audit(self.root)
        path.write_bytes(snapshot())
        for sql in (
            "UPDATE members SET id='unrelated'",
            "UPDATE pulls SET records=2",
            "UPDATE pulls SET added=0",
            "UPDATE pulls SET issued='2026-12-27'",
            "UPDATE pulls SET received='2026-12-28T00:00:00'",
            "UPDATE events SET first_seen='2026-12-26T00:00:00+00:00'",
            "UPDATE events SET title='edited'",
            "UPDATE events SET source='unrelated'",
            "INSERT INTO members VALUES ('unused', 'unused')",
            "DELETE FROM pulls",
        ):
            with self.subTest(sql=sql), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                store(root, snapshot(), self.receipt)
                with closing(sqlite3.connect(root / "daily.sqlite")) as db, db:
                    db.execute(sql)
                with self.assertRaises(ValueError):
                    audit(root)

    def test_missing_index_is_not_created(self):
        root = self.root / "absent"
        root.mkdir()
        with self.assertRaises((FileNotFoundError, sqlite3.OperationalError)):
            audit(root)
        self.assertFalse((root / "daily.sqlite").exists())
