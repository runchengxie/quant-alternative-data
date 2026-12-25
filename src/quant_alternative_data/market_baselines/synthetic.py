"""Write a SYNTHETIC fixture. Instruments, prices, sessions, holidays and defects are fictional."""
import argparse
import csv
from datetime import date, datetime, time, timedelta
import json
from pathlib import Path
from random import Random
from zoneinfo import ZoneInfo

from .engine import COLUMNS

SOURCE = {"source": "SYNTHETIC-GENERATOR", "source_version": "1"}
START, END = date(2019, 2, 27), date(2019, 4, 5)
SESSIONS = {
    "SYN-CN": ("Asia/Shanghai", {"am": ("09:30", "11:30"), "pm": ("13:00", "15:00")}),
    "SYN-US": ("America/New_York", {"day": ("09:30", "16:00")}),
    "SYN-JP": ("Asia/Tokyo", {"am": ("09:00", "11:30"), "pm": ("12:30", "15:00")}),
    "SYN-KR": ("Asia/Seoul", {"day": ("09:00", "15:30")}),
    "SYN-HK": ("Asia/Hong_Kong", {"am": ("09:30", "12:00"), "pm": ("13:00", "16:00")}),
    "SYN-FUT": ("Asia/Shanghai", {"night": ("21:00", "01:00"), "am": ("09:00", "11:30"),
                                  "pm": ("13:30", "15:00")}),
}
CLOSED = {("SYN-US", date(2019, 3, 13)), ("SYN-JP", date(2019, 3, 20)),
          ("SYN-CN", date(2019, 3, 18)), ("SYN-CN", date(2019, 3, 19)),
          ("SYN-FUT", date(2019, 3, 18)), ("SYN-FUT", date(2019, 3, 19))}
NO_NIGHT = {date(2019, 3, 20)}
ROLL_DATE = date(2019, 3, 26)
FOREIGN = ("SYN-US-CHIP", "SYN-JP-CHIP", "SYN-KR-CHIP", "SYN-HK-CHIP")
INSTRUMENTS = {i: i.rsplit("-", 1)[0] for i in FOREIGN} | {
    "SYN-CN-SEMI": "SYN-CN", "SYN-CN-COPPER": "SYN-CN", "SYN-CU": "SYN-FUT"}
CHINA = ZoneInfo("Asia/Shanghai")


def build_calendar():
    rows = []
    for market, (zone, hours) in SESSIONS.items():
        previous = None
        for n in range((END - START).days + 1):
            day = START + timedelta(n)
            common = {"market": market, "timezone": zone, "trading_date": str(day), **SOURCE}
            closed = {"status": "closed", "open_at": "", "close_at": ""}
            if day.weekday() > 4 or (market, day) in CLOSED:
                rows.append(common | {"segment": "all"} | closed)
                continue
            for name, (start, end) in hours.items():
                if name == "night" and (previous is None or day in NO_NIGHT):
                    rows.append(common | {"segment": name} | closed)
                    continue
                opened = previous if name == "night" else day
                ended = opened + timedelta(name == "night")
                rows.append(common | {"segment": name, "status": "open"} | {
                    key: datetime.combine(d, time.fromisoformat(t), ZoneInfo(zone)).isoformat()
                    for key, d, t in (("open_at", opened, start), ("close_at", ended, end))})
            previous = day
    return rows


def build_ticks(calendar):
    """Session opens and closes, plus prints near the two decision cutoffs."""
    ticks = []
    for row in calendar:
        if row["status"] == "closed":
            continue
        opened, closed = map(datetime.fromisoformat, (row["open_at"], row["close_at"]))
        ticks += [(opened, "open", row), (closed, "close", row)]
        for clock in ("08:55", "10:15", "10:21"):
            moment = datetime.combine(date.fromisoformat(row["trading_date"]),
                                      time.fromisoformat(clock), CHINA)
            if opened < moment < closed:
                ticks.append((moment, "last", row))
    return sorted(ticks, key=lambda t: (t[0], t[2]["market"]))


def build_observations(calendar):
    rng, rows = Random(20190301), []
    prices = {(i, ""): 100.0 for i in INSTRUMENTS if i != "SYN-CU"}
    prices |= {("SYN-CU", c): p for c, p in
               (("SYN-CU-A", 50000.0), ("SYN-CU-B", 50300.0), ("SYN-CU-C", 50500.0))}
    pending = 0.0
    for moment, field, session in build_ticks(calendar):
        for (instrument, contract), price in prices.items():
            if INSTRUMENTS[instrument] != session["market"]:
                continue
            step = (rng.random() - 0.5) * (0.004 if instrument in ("SYN-CN-SEMI", "SYN-CU")
                                           else 0.02)
            if instrument in FOREIGN:
                pending += step / len(FOREIGN)
            elif instrument == "SYN-CN-SEMI" and field != "open":
                step += 0.3 * pending  # Planted effect; SYN-CN-COPPER has none.
            price *= 1 + step
            prices[instrument, contract] = price
            rows.append({
                "instrument": instrument, "contract": contract,
                "trading_date": session["trading_date"], "segment": session["segment"],
                "field": field, "value": f"{price:.4f}",
                "unit": "SYN/t" if contract else "SYN", "basis": "unadjusted",
                "event_time": moment.isoformat(), "published_at": moment.isoformat(),
                "available_at": (moment + timedelta(minutes=1)).isoformat(),
                "revision": "1", **SOURCE})
        if (session["market"], session["segment"], field) == ("SYN-CN", "pm", "close"):
            pending = 0.0
    return inject_defects(rows)


def inject_defects(rows):
    """One missing close, one stale print, one undated close and one late correction."""
    def is_row(row, instrument, day, field, clock=""):
        return ((row["instrument"], row["trading_date"], row["field"]) ==
                (instrument, day, field) and clock in row["event_time"])

    kept = []
    for row in rows:
        if is_row(row, "SYN-US-CHIP", "2019-03-06", "close"):
            continue
        if is_row(row, "SYN-JP-CHIP", "2019-03-12", "last", "T10:15"):
            continue
        if is_row(row, "SYN-US-CHIP", "2019-03-21", "close"):
            row = row | {"available_at": ""}
        kept.append(row)
        if is_row(row, "SYN-KR-CHIP", "2019-03-14", "close"):
            later = (datetime.fromisoformat(row["event_time"]) + timedelta(days=1)).isoformat()
            kept.append(row | {"value": f"{float(row['value']) * 1.01:.4f}", "revision": "2",
                               "published_at": later, "available_at": later})
    return kept


def build():
    calendar = build_calendar()
    trading = sorted({r["trading_date"] for r in calendar
                      if r["market"] == "SYN-CN" and r["status"] == "open"})
    decisions = [{"decision_id": f"{day}-{mode}", "mode": mode, "trading_date": day,
                  "cutoff": f"{day}T{clock}:00+08:00"}
                 for day in trading[2:]
                 for mode, clock in (("pre_open", "09:00"), ("intraday", "10:20"))]
    rolls = [
        {"series": "SYN-CU", "near": "SYN-CU-A", "far": "SYN-CU-B",
         "effective_from": str(START), "effective_to": str(ROLL_DATE - timedelta(1)),
         "available_at": "2019-02-26T18:00:00+08:00", **SOURCE},
        {"series": "SYN-CU", "near": "SYN-CU-B", "far": "SYN-CU-C",
         "effective_from": str(ROLL_DATE), "effective_to": str(END),
         "available_at": "2019-03-25T18:00:00+08:00", **SOURCE}]
    config = {
        "dataset": "SYNTHETIC market fixture v1", "synthetic": True,
        "decision_market": "SYN-CN", "max_age_minutes": 15, "min_train": 6,
        "instruments": INSTRUMENTS,
        "tasks": [
            {"name": "M1-semiconductor-theme", "kind": "equity_theme",
             "members": list(FOREIGN), "domestic": "SYN-CN-SEMI"},
            {"name": "M2-copper-spread", "kind": "futures_spread",
             "series": "SYN-CU", "domestic": "SYN-CN-COPPER"}]}
    return {"calendar": calendar, "observations": build_observations(calendar),
            "rolls": rolls, "decisions": decisions}, config


def write(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    tables, config = build()
    for name, rows in tables.items():
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, COLUMNS[name], lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    (folder / "config.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="output directory for synthetic data")
    write(parser.parse_args().folder)


if __name__ == "__main__":
    main()
