import copy
import unittest

from src.quant_alternative_data.evaluation.jp_statements import statement

REPORT = {
    "issuer": "E12345",
    "doc": "S1234567",
    "filed": "2023-06-30",
    "start": "2022-04-01",
    "end": "2023-03-31",
}


def sample(scope="true", standard="Japan GAAP"):
    meta = {
        "EDINETCode": REPORT["issuer"],
        "CurrentFiscalYearStartDate": REPORT["start"],
        "CurrentFiscalYearEndDate": REPORT["end"],
        "AmendmentFlag": "false",
        "AccountingStandards": standard,
        "WhetherConsolidatedFinancialStatementsArePrepared": scope,
    }
    rows = [
        {
            "要素ID": f"jpdei_cor:{key}DEI",
            "コンテキストID": "FilingDateInstant",
            "instant": REPORT["filed"],
            "nil": False,
            "値": value,
        }
        for key, value in meta.items()
    ]
    for label, kind, value in (
        ("Assets", "Instant", "3000"),
        ("ProfitLoss", "Duration", "-1000"),
        ("NetCashProvidedByUsedInOperatingActivities", "Duration", "0"),
    ):
        for suffix in ("", "_NonConsolidatedMember"):
            rows.append(
                {
                    "要素ID": "jppfs_cor:" + label,
                    "コンテキストID": "CurrentYear" + kind + suffix,
                    "ユニットID": "JPY",
                    "nil": False,
                    "値": value if not suffix else "2000",
                    "instant": REPORT["end"],
                    "period_start": REPORT["start"],
                    "period_end": REPORT["end"],
                    "decimals": "-3",
                }
            )
    return [{"filename": "example_E12345-000_2023-03-31_01.xbrl", "data": rows}]


class PilotTest(unittest.TestCase):
    def test_distinguish_group_standalone_and_other_standards(self):
        self.assertEqual("-1000", statement(REPORT, sample())[0]["profit"])
        self.assertEqual("0", statement(REPORT, sample())[0]["cash"])
        self.assertEqual("2000", statement(REPORT, sample("false"))[0]["profit"])
        self.assertEqual("", statement(REPORT, sample(standard="IFRS"))[0]["profit"])
        missing = sample()
        missing[0]["data"].pop(-2)
        self.assertEqual("", statement(REPORT, missing)[0]["cash"])

    def test_identity_conflicts_and_equal_repeats(self):
        package = sample()
        rows = package[0]["data"]
        rows.append(copy.deepcopy(rows[-2]))
        self.assertEqual(1, statement(REPORT, package)[1]["cash"])
        for key, value in (
            ("値", "1"),
            ("decimals", "-6"),
            ("nil", True),
            ("ユニットID", "USD"),
            ("period_end", "2022-03-31"),
            ("period_start", "2022-06-30"),
        ):
            bad = copy.deepcopy(package)
            bad[0]["data"][-1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                statement(REPORT, bad)
        with self.assertRaises(ValueError):
            statement({**REPORT, "filed": "2023-06-29"}, package)
        with self.assertRaises(ValueError):
            statement(REPORT, package + package)
