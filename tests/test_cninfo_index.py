"""Every announcement, security and timestamp used here is SYNTHETIC."""
import copy
import json
import unittest

from src.quant_alternative_data.processing.cninfo_index import parse

TIME = 1_700_000_000_000


def record(number="1001", **changes):
    return dict(dict(announcementId=number, secCode="000001", announcementTitle="合成年度报告",
                     announcementTime=TIME, adjunctUrl=f"finalpage/2000-01-01/{number}.PDF"),
                **changes)


def page(*records, **changes):
    return dict(dict(totalAnnouncement=len(records), totalRecordNum=len(records),
                     announcements=list(records)), **changes)


class CninfoIndexTests(unittest.TestCase):
    def assertRejected(self, message, payload):
        with self.assertRaisesRegex(ValueError, message):
            parse(payload)

    def test_flat_json_row_without_changing_input(self):
        payload = page(record(announcementTitle=" 合成<em>年度</em><EM class='x'>报告</EM> "))
        before = copy.deepcopy(payload)
        rows = parse(payload)
        self.assertEqual(rows, [dict(
            security_code="000001", announcement_id="1001", title="合成年度报告",
            announcement_time_ms=TIME, adjunct_path="finalpage/2000-01-01/1001.PDF",
            revision_hint="")])
        self.assertEqual(json.loads(json.dumps(rows)), rows)
        self.assertEqual(payload, before)

    def test_sorted_by_time_then_numeric_id_and_code(self):
        records = [record("1001"), record("999"), record("5", announcementTime=TIME + 1)]
        rows = parse(page(*records))
        self.assertEqual([r["announcement_id"] for r in rows], ["999", "1001", "5"])
        self.assertEqual(parse(page(*records[::-1])), rows)

    def test_revisions_are_all_kept(self):
        rows = parse(page(record("1"), record("2", announcementTitle="合成年度报告（修订版）"),
                          record("3", announcementTitle="合成年度报告（已取消）")))
        self.assertEqual([r["revision_hint"] for r in rows], ["", "修订", "已取消"])

    def test_revision_hint_wording(self):
        for title, hint in (("关于<em>更</em>正的补充公告", "更正,补充"), ("业绩预告修正公告", "修正"),
                            ("更新后，再次更新", "更新"), ("使用资金补充流动资金的公告", ""),
                            ("关于取消会议的公告", "")):
            with self.subTest(title=title):
                self.assertEqual(parse(page(record(announcementTitle=title)))[0]["revision_hint"], hint)

    def test_multiple_securities_in_one_or_several_records(self):
        joined = parse(page(record(secCode="200001,000001,000001")))
        self.assertEqual([r["security_code"] for r in joined], ["000001", "200001"])
        self.assertEqual(parse(page(record(), record(secCode="200001"))), joined)

    def test_identical_duplicates_merge(self):
        again = record(announcementId=1001, announcementTitle="合成<em>年度报告</em>")
        self.assertEqual(len(parse(page(record(), again))), 1)

    def test_conflicting_id_is_rejected(self):
        for change in ({"announcementTitle": "其他"}, {"announcementTime": TIME + 1},
                       {"adjunctUrl": "finalpage/other.pdf"},
                       {"announcementTitle": "其他", "secCode": "200001"}):
            with self.subTest(change=change):
                self.assertRejected("conflicting content for ID 1001", page(record(), record(**change)))

    def test_malformed_record_rejects_page(self):
        cases = {
            "announcementId": (None, "", "0", "1a", " 1", "1\n", "１", True, 1.0),
            "secCode": (None, "", 1, "1", "000001,", "000001, 200001", "000001;200001"),
            "announcementTitle": (None, "", 1, "<em> </em>"),
            "announcementTime": (None, True, str(TIME), float(TIME), TIME // 1000, TIME * 1000, -TIME),
            "adjunctUrl": (None, "", "a.html", "/a.pdf", "//x.org/a.pdf", "https://x.org/a.pdf",
                           "../a.pdf", "a/../b.pdf", "a/./b.pdf", "a//b.pdf", "a\\b.pdf",
                           "%2e%2e/a.pdf", "a.pdf?x=1", "a.pdf#x", "a.pdf\n", ".pdf",
                           "\u212a.pdf"),
        }
        for key, values in cases.items():
            missing = record()
            del missing[key]
            for bad in [missing, *(record(**{key: value}) for value in values)]:
                with self.subTest(key=key, bad=bad):
                    self.assertRejected(f"Announcement 1: .*{key}", page(record("7"), bad))
        self.assertRejected("Announcement 0: record is not an object", page(None))

    def test_empty_requires_explicit_zero(self):
        for empty in ([], None):
            self.assertEqual(parse(page(announcements=empty)), [])
            for bad in (dict(announcements=empty), page(announcements=empty, totalAnnouncement=3),
                        page(announcements=empty, hasMore=True)):
                with self.subTest(bad=bad):
                    self.assertRejected("explicit zero", bad)

    def test_malformed_page_is_rejected(self):
        for bad in (None, [], "{}", {}, {"totalAnnouncement": 0}):
            with self.subTest(bad=bad):
                self.assertRejected("Expected a JSON object", bad)
        for value in ({}, "", 0, False):
            self.assertRejected("must be a list", page(announcements=value))
        for total in ("0", -1, False, 0.0):
            self.assertRejected("Invalid total", page(totalAnnouncement=total))
        self.assertRejected("contradicts", page(record(), totalAnnouncement=0))


if __name__ == "__main__":
    unittest.main()
