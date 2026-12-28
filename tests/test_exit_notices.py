import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.quant_alternative_data.evaluation import exit_notices as n
from src.quant_alternative_data.paths import DELISTING_TERMS


class NoticeTests(unittest.TestCase):
    def setUp(self):
        with DELISTING_TERMS.open(encoding="utf-8", newline="") as stream:
            self.rows = list(csv.DictReader(stream))

    def read(self, rows):
        with TemporaryDirectory() as temp:
            file = Path(temp)/"terms.csv"
            with file.open("w", encoding="utf-8", newline="") as stream:
                out = csv.DictWriter(stream, fieldnames=list(rows[0]))
                out.writeheader()
                out.writerows(rows)
            return n.reviewed_terms(file)

    def test_source_ledger_is_separate_from_private_positions(self):
        published = n.public_notices()
        self.assertEqual(Path("docs/exit-notices.mjs").read_text(encoding="utf-8"), published+"\n")
        rows = json.loads(published.removeprefix("export const notices = ").removesuffix(";"))
        self.assertEqual(len(rows), 61)
        self.assertEqual({r["symbol"] for r in rows}, {r["symbol"] for r in self.rows})
        for r in rows:
            self.assertFalse(set(r) & {"entry","side","target","initial","study","original","proceeds"})
        self.assertEqual(sum(bool(r.get("board_code")) for r in rows), 55)
        self.assertFalse(any(r["form"]=="board_record" for r in rows))
        self.assertEqual(sum(r["form"]=="transfer_notice" for r in rows), 6)

    def test_original_board_notices_separate_issue_date_from_start(self):
        expected = {
            "400097": ("600687.SH","20210826","20210830"),
            "400099": ("600978.SH","20211206","20211208"),
            "400172": ("600242.SH","20230816","20230818"),
            "400191": ("600393.SH","20230906","20230908"),
        }
        board = {r["board_code"]: r for r in self.rows}
        for code, info in expected.items():
            row = board[code]
            self.assertEqual((row["symbol"],row["source_date"],row["announced_start"]),info)
            self.assertTrue(row["source"].startswith("https://www.neeq.com.cn/"))
            self.assertEqual(row["form"],"transfer_notice")
            self.assertTrue(row["context"])
            self.assertFalse(row["alternate_delisted"])
            with self.assertRaises(ValueError):
                self.read([row|dict(source_date="20210911")])
            with self.assertRaises(ValueError):
                self.read([row|dict(source=row["source"].replace("neeq.com.cn/","neeq.com.cn.evil/"))])

    def test_unsafe_or_incomplete_records_do_not_enter_site(self):
        a = next(r for r in self.rows if r["symbol"]=="600240.SH")
        for kw in [dict(source="https://x@www.citics.com/notice"), dict(context="http://www.citics.com/x"),
                   dict(source="https://www.citics.com.evil/notice"), dict(context=""), dict(target="secret"),
                   dict(symbol="600240.SZ"), dict(source_date="20200230"), dict(delisted="2020025"),
                   dict(board_code="600240"), dict(board_code=""), dict(alternate_delisted=a["delisted"]),
                   dict(cash_option_cny="0.60"), dict(announced_start="20210303"), dict(form="paid")]:
            with self.subTest(kw), self.assertRaises(ValueError):
                self.read([a|kw])
        for second in [a, a|dict(symbol="600241.SH"), a|dict(delisted="20200204",board_code="400081")]:
            with self.assertRaises(ValueError):
                self.read([a, second])
        with self.assertRaises(ValueError):
            self.read([next(r for r in self.rows if r["form"]=="registration")|dict(
                form="board_record",context="",alternate_delisted="")])

    def test_later_document_or_start_does_not_fill_price(self):
        row = next(r for r in self.rows if r["symbol"]=="600747.SH")
        cases = [dict(symbol=row["symbol"],evidence="delisted",entry="20190603",
                      delisted=row["delisted"], target="20200601",original="")]
        x = n.timing(self.read([row]), cases)
        self.assertEqual((x["sources_later"], x["starts_later"], x["board_codes"]), (1,1,1))
        self.assertEqual(cases[0]["original"], "")
        self.assertEqual(n.timing({}, cases)["unreviewed"], 1)
        with self.assertRaises(ValueError):
            self.read([row|dict(announced_start="20191022")])
        with self.assertRaises(ValueError):
            n.timing(self.read([row]), [cases[0]|dict(delisted="20191213")])

    def test_both_dates_must_be_after_entry_and_by_target(self):
        row = next(r for r in self.rows if r["symbol"]=="600240.SH")
        case = dict(symbol=row["symbol"],evidence="delisted",entry="20190603",
                    delisted=row["delisted"],target="20200601")
        self.assertEqual(n.timing(self.read([row]), [case])["date_conflicts"], 1)
        for target in ["20200204","20200205"]:
            with self.assertRaises(ValueError):
                n.timing(self.read([row]), [case|dict(target=target)])
        self.assertEqual(n.timing(self.read([row]), [case|dict(target="20200206")])["sources_later"],1)
        with self.assertRaises(ValueError):
            n.timing(self.read([row]), [case|dict(entry="20200205")])
