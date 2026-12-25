"""Every instrument, price, session and holiday used here is SYNTHETIC."""
import contextlib
import copy
from datetime import date, datetime
import io
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from src.quant_alternative_data.market_baselines import __main__ as cli
from src.quant_alternative_data.market_baselines import synthetic
from src.quant_alternative_data.market_baselines.engine import Dataset, Withheld, forecast, read_tables

TABLES, CONFIG = synthetic.build()
M1, M2 = CONFIG["tasks"]


class MarketTests(unittest.TestCase):
    def setUp(self):
        self.tables, self.config = copy.deepcopy((TABLES, CONFIG))

    def dataset(self):
        return Dataset(self.tables, self.config)

    def rows(self, table="observations", **match):
        found = [r for r in self.tables[table] if all(r[k] == v for k, v in match.items())]
        self.assertTrue(found, match)
        return found

    def drop(self, table="observations", **match):
        for row in self.rows(table, **match):
            self.tables[table].remove(row)

    def signal(self, task, decision_id, data=None):
        data = data or self.dataset()
        decision, = [d for d in data.decisions if d.decision_id == decision_id]
        return data.signal(task, decision)

    def member(self, instrument, decision_id):
        return next(c for c in self.signal(M1, decision_id)["components"]
                    if c["instrument"] == instrument)

    def assert_invalid(self, message):
        with self.assertRaisesRegex(ValueError, message):
            self.dataset()


class CutoffTests(MarketTests):
    def test_pre_open_and_intraday_use_different_prints(self):
        before = self.member("SYN-JP-CHIP", "2019-03-05-pre_open")
        during = self.member("SYN-JP-CHIP", "2019-03-05-intraday")
        self.assertEqual(before["latest"]["event_time"].isoformat(), "2019-03-05T08:55:00+08:00")
        self.assertEqual(during["latest"]["event_time"].isoformat(), "2019-03-05T10:15:00+08:00")
        self.assertEqual(before["base"], during["base"])
        self.assertEqual(before["base"]["trading_date"], date(2019, 3, 4))
        self.assertAlmostEqual(
            before["value"], before["latest"]["value"] / before["base"]["value"] - 1)

    def test_nothing_received_at_or_after_the_cutoff_is_used(self):
        baseline = self.dataset().run()["signals"]
        for row in self.tables["observations"]:
            if row["available_at"] and datetime.fromisoformat(
                    row["available_at"]) >= datetime.fromisoformat("2019-03-14T10:20:00+08:00"):
                row["value"] = "1"
        changed = self.dataset().run()["signals"]
        for old, new in zip(baseline, changed):
            if old["decision_id"] <= "2019-03-14-intraday":
                self.assertEqual(old, new)
        self.assertNotEqual(baseline, changed)

    def test_availability_at_the_cutoff_is_too_late(self):
        row, = self.rows(instrument="SYN-JP-CHIP", trading_date="2019-03-05",
                         event_time="2019-03-05T08:55:00+08:00")
        row["available_at"] = "2019-03-05T09:00:00+08:00"
        self.assertEqual(self.member("SYN-JP-CHIP", "2019-03-05-pre_open")["status"], "stale")

    def test_daylight_saving_shifts_the_us_close(self):
        winter = self.member("SYN-US-CHIP", "2019-03-05-pre_open")["latest"]["event_time"]
        summer = self.member("SYN-US-CHIP", "2019-03-12-pre_open")["latest"]["event_time"]
        self.assertEqual([t.astimezone(synthetic.CHINA).hour for t in (winter, summer)], [5, 4])

    def test_mode_must_match_the_cutoff(self):
        for mode, clock in [("pre_open", "09:30"), ("intraday", "09:29"), ("intraday", "15:00")]:
            with self.subTest(mode=mode, clock=clock):
                self.tables, _ = copy.deepcopy((TABLES, CONFIG))
                row, = self.rows("decisions", decision_id=f"2019-03-05-{mode}")
                row["cutoff"] = f"2019-03-05T{clock}:00+08:00"
                self.assert_invalid("Cutoff does not fit")

    def test_midday_cutoff_starts_after_the_break(self):
        row, = self.rows("decisions", decision_id="2019-03-05-intraday")
        row["cutoff"] = "2019-03-05T12:00:00+08:00"
        data = self.dataset()
        decision, = [d for d in data.decisions if d.decision_id == row["decision_id"]]
        self.assertEqual(data.tradable_from(decision).isoformat(), "2019-03-05T13:00:00+08:00")
        opened, = self.rows(instrument="SYN-CN-SEMI", trading_date="2019-03-05",
                            segment="pm", field="open")
        closed, = self.rows(instrument="SYN-CN-SEMI", trading_date="2019-03-05",
                            segment="pm", field="close")
        self.assertAlmostEqual(data.outcome(M1, decision),
                               float(closed["value"]) / float(opened["value"]) - 1)

    def test_naive_wrong_offset_and_reversed_times_are_rejected(self):
        for table, column, value, message in [
            ("observations", "available_at", "2019-03-05T09:00:00", "UTC offset"),
            ("observations", "available_at", "2019-01-01T09:00:00+08:00", "Expected event"),
            ("decisions", "cutoff", "2019-03-04T01:00:00+00:00", "does not match"),
            ("calendar", "open_at", "2019-02-27T09:30:00+09:00", "does not match"),
        ]:
            with self.subTest(table=table, value=value):
                self.tables, _ = copy.deepcopy((TABLES, CONFIG))
                self.tables[table][0][column] = value
                self.assert_invalid(message)


class GapTests(MarketTests):
    def test_foreign_holiday_is_not_a_zero_or_repeated_return(self):
        result = self.signal(M1, "2019-03-14-pre_open")
        us = result["components"][0]
        self.assertEqual((us["status"], us["value"]), ("no_new_session", None))
        self.assertEqual((result["status"], result["members_used"]), ("ok", 2))

    def test_domestic_holiday_accumulates_every_foreign_session(self):
        us = self.member("SYN-US-CHIP", "2019-03-20-pre_open")
        self.assertEqual((us["base"]["trading_date"], us["latest"]["trading_date"]),
                         (date(2019, 3, 14), date(2019, 3, 19)))

    def test_missing_stale_and_undated_members_withhold_the_theme(self):
        for decision_id, instrument, reason in [
            ("2019-03-07-pre_open", "SYN-US-CHIP", "missing"),
            ("2019-03-12-intraday", "SYN-JP-CHIP", "stale"),
            ("2019-03-22-pre_open", "SYN-US-CHIP", "undated"),
        ]:
            with self.subTest(reason=reason):
                self.assertEqual(self.member(instrument, decision_id)["status"], reason)
                result = self.signal(M1, decision_id)
                self.assertEqual((result["status"], result["value"]), (reason, None))

    def test_blank_value_and_carried_forward_price(self):
        row, = self.rows(instrument="SYN-US-CHIP", trading_date="2019-03-04", field="close")
        row["value"] = ""
        self.assertEqual(self.member("SYN-US-CHIP", "2019-03-05-pre_open")["status"], "missing")
        row |= {"value": "100", "event_time": "2019-03-01T16:00:00-05:00"}
        self.assertEqual(self.member("SYN-US-CHIP", "2019-03-05-pre_open")["status"], "stale")

    def test_print_from_before_the_session_is_stale_even_if_recent(self):
        row, = self.rows("decisions", decision_id="2019-03-05-pre_open")
        row["cutoff"] = "2019-03-05T08:05:00+08:00"
        opened, = self.rows(instrument="SYN-JP-CHIP", trading_date="2019-03-05",
                            segment="am", field="open")
        opened["event_time"] = opened["published_at"] = "2019-03-05T08:59:00+09:00"
        self.assertEqual(self.member("SYN-JP-CHIP", "2019-03-05-pre_open")["status"], "stale")

    def test_unlisted_calendar_date_is_unknown(self):
        self.drop("calendar", market="SYN-US", trading_date="2019-03-13")
        self.assertEqual(self.member("SYN-US-CHIP", "2019-03-14-pre_open")["status"],
                         "calendar_gap")

    def test_correction_replaces_the_price_only_once_received(self):
        early = self.member("SYN-KR-CHIP", "2019-03-15-pre_open")["base"]
        self.assertEqual(early["revision"], 1)
        data = self.dataset()
        segment = data.calendar.index["SYN-KR", date(2019, 3, 14), "day"]
        at = datetime.fromisoformat("2019-03-15T15:30:00+09:00")
        self.assertEqual(data.quote("SYN-KR-CHIP", "", segment, at).revision, 1)
        later = data.quote("SYN-KR-CHIP", "", segment, at.replace(minute=31))
        self.assertEqual(later.revision, 2)
        self.assertNotEqual(later.value, early["value"])

    def test_change_of_unit_or_price_basis_is_not_a_return(self):
        for column in ("unit", "basis"):
            with self.subTest(column=column):
                self.tables, _ = copy.deepcopy((TABLES, CONFIG))
                row, = self.rows(instrument="SYN-US-CHIP", trading_date="2019-03-04",
                                 field="close")
                row[column] = "other"
                self.assertEqual(self.member("SYN-US-CHIP", "2019-03-05-pre_open")["status"],
                                 "incomparable")

    def test_invalid_observations_are_rejected(self):
        first = self.tables["observations"][0]
        for changes, message in [({"value": "nan"}, "positive"), ({"value": "-1"}, "positive"),
                                 ({"trading_date": "2019-03-02"}, "outside the calendar"),
                                 ({"source": ""}, "Missing source"), ({}, "duplicate")]:
            with self.subTest(changes=changes):
                self.tables["observations"] = TABLES["observations"] + [first | changes]
                self.assert_invalid(message)


class CopperTests(MarketTests):
    def test_friday_night_belongs_to_monday(self):
        result = self.signal(M2, "2019-03-11-pre_open")
        for leg in result["components"]:
            latest = leg["latest"]
            self.assertEqual((latest["segment"], latest["trading_date"]),
                             ("night", date(2019, 3, 11)))
            self.assertEqual(latest["event_time"].isoformat(), "2019-03-09T01:00:00+08:00")
            self.assertEqual(leg["base"]["trading_date"], date(2019, 3, 8))
        intraday = self.signal(M2, "2019-03-11-intraday")
        self.assertEqual(intraday["components"][0]["latest"]["segment"], "am")

    def test_night_print_filed_under_the_calendar_date_is_rejected(self):
        row = self.rows(instrument="SYN-CU", trading_date="2019-03-11", segment="night")[0]
        row |= {"trading_date": "2019-03-08", "segment": "pm", "field": "last"}
        self.assert_invalid("check the trading date")

    def test_cancelled_night_is_explicit(self):
        self.assertEqual(self.signal(M2, "2019-03-20-pre_open")["status"], "no_new_session")
        self.drop("calendar", market="SYN-FUT", trading_date="2019-03-20", segment="night")
        self.assert_invalid("State whether a night session ran")

    def test_roll_compares_the_new_pair_with_itself(self):
        result = self.signal(M2, "2019-03-26-pre_open")
        self.assertTrue(result["rolled"])
        price = {}
        for contract in "ABC":
            for name, day, segment in (("old", "2019-03-25", "pm"), ("new", "2019-03-26", "night")):
                row, = self.rows(contract=f"SYN-CU-{contract}", trading_date=day,
                                 segment=segment, field="close")
                price[contract, name] = float(row["value"])
        old, new = (price["B", n] - price["C", n] for n in ("old", "new"))
        self.assertAlmostEqual(result["spread_change"], new - old)
        self.assertAlmostEqual(result["value"], (new - old) / price["B", "old"])
        spliced = new - (price["A", "old"] - price["B", "old"])
        self.assertGreater(abs(spliced - result["spread_change"]), 1)
        self.assertFalse(self.signal(M2, "2019-03-25-pre_open")["rolled"])

    def test_roll_without_the_new_pairs_base_is_withheld(self):
        self.drop(contract="SYN-CU-C", trading_date="2019-03-25", segment="pm", field="close")
        result = self.signal(M2, "2019-03-26-pre_open")
        self.assertEqual((result["status"], result["value"]), ("roll_base_missing", None))

    def test_unknown_late_or_expired_roll_is_withheld(self):
        for changes, reason in [
            ({"available_at": "2019-03-26T09:00:00+08:00"}, "roll_not_available"),
            ({"available_at": ""}, "roll_not_available"),
            ({"effective_from": "2019-03-27"}, "roll_unmapped"),
        ]:
            with self.subTest(changes=changes):
                self.tables, _ = copy.deepcopy((TABLES, CONFIG))
                self.tables["rolls"][1] |= changes
                self.assertEqual(self.signal(M2, "2019-03-26-pre_open")["status"], reason)

    def test_missing_leg_mixed_units_and_overlapping_rolls(self):
        leg = {"contract": "SYN-CU-B", "trading_date": "2019-03-05", "segment": "night",
               "field": "close"}
        row, = self.rows(**leg)
        row["unit"] = "OTHER/t"
        self.assertEqual(self.signal(M2, "2019-03-05-pre_open")["status"], "incomparable")
        self.drop(**leg)
        self.assertEqual(self.signal(M2, "2019-03-05-pre_open")["status"], "missing")
        self.tables["rolls"][1]["effective_from"] = "2019-03-25"
        self.assert_invalid("overlap")


class ComparisonTests(MarketTests):
    def test_models_share_decisions_and_every_decision_is_counted(self):
        for row in self.dataset().run()["comparison"]:
            with self.subTest(task=row["task"], mode=row["mode"]):
                self.assertGreater(row["scored"], 5)
                total = sum(d["mode"] == row["mode"] for d in self.tables["decisions"])
                self.assertEqual(row["scored"] + sum(row["excluded"].values()), total)
                for item in row["forecasts"]:
                    self.assertGreaterEqual(item["train"], CONFIG["min_train"])

    def test_later_outcomes_do_not_change_earlier_forecasts(self):
        baseline = self.dataset().run()["comparison"]
        for row in self.rows(instrument="SYN-CN-SEMI", trading_date="2019-03-27", field="close"):
            row["value"] = "1"
        changed = self.dataset().run()["comparison"]
        for old, new in zip(baseline[:2], changed[:2]):
            for a, b in zip(old["forecasts"], new["forecasts"]):
                if a["decision_id"] < "2019-03-28":
                    self.assertEqual((a["baseline"], a["augmented"]),
                                     (b["baseline"], b["augmented"]))
        self.assertNotEqual(baseline, changed)

    def test_same_day_close_cannot_train_a_same_day_decision(self):
        data = self.dataset()
        first = next(d for d in data.decisions if d.mode == "pre_open")
        with self.assertRaisesRegex(Withheld, "missing"):
            data.outcome(M1, first, datetime.fromisoformat("2019-03-01T14:00:00+08:00"))

    def test_outcome_received_late_trains_only_later_decisions(self):
        def train_sizes():
            forecasts = self.dataset().run()["comparison"][0]["forecasts"]
            return {f["decision_id"][:10]: f["train"] for f in forecasts}

        before = train_sizes()
        row, = self.rows(instrument="SYN-CN-SEMI", trading_date="2019-03-27", segment="am",
                         field="open")
        row["available_at"] = "2019-04-02T08:00:00+08:00"
        after = train_sizes()
        self.assertEqual(after["2019-04-01"], before["2019-04-01"] - 1)
        self.assertEqual(after["2019-04-02"], before["2019-04-02"])

    def test_missing_entry_is_not_replaced_by_a_later_price(self):
        self.drop(instrument="SYN-CN-SEMI", trading_date="2019-03-29",
                  event_time="2019-03-29T10:21:00+08:00")
        result = self.dataset().run()["comparison"][1]
        self.assertEqual(result["excluded"]["outcome:stale"], 1)

    def test_least_squares_recovers_known_coefficients(self):
        xs = [(1, 2), (2, 1), (3, 5), (4, 3), (5, 8)]
        ys = [1 + 2 * a - 3 * b for a, b in xs]
        self.assertAlmostEqual(forecast(xs, ys, (6, 7)), -8)
        self.assertAlmostEqual(forecast([(a,) for a, _ in xs], [2 * a for a, _ in xs], (6,)), 12)
        self.assertIsNone(forecast([(1, 2), (2, 4), (3, 6), (4, 8)], [1, 2, 3, 4], (5, 10)))
        self.assertIsNone(forecast([(1,)] * 4, [1, 2, 3, 4], (1,)))


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("sys.argv", ["market_baselines", *map(str, args)]), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            cli.main()
        return out.getvalue()

    def test_fixture_and_output_are_reproducible(self):
        with tempfile.TemporaryDirectory() as root:
            outputs = []
            for name in ("a", "b"):
                folder = Path(root, name)
                synthetic.write(folder)
                self.assertEqual(read_tables(folder), (TABLES, CONFIG))
                outputs.append(self.run_cli(folder, "--json"))
            self.assertEqual(*outputs)
            self.assertIn('"synthetic": true', outputs[0])
            self.assertIn("synthetic=True", self.run_cli(Path(root, "a")))

    def test_changed_columns_fail_with_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            synthetic.write(folder)
            path = Path(folder, "rolls.csv")
            path.write_text(path.read_text().replace("available_at", "seen_at"))
            with self.assertRaises(SystemExit) as error:
                self.run_cli(folder)
            self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
