"""Build point-in-time market signals and compare them with a domestic-only baseline."""
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
import json
from math import isfinite, sqrt
from pathlib import Path
from zoneinfo import ZoneInfo

CONTRACT_VERSION = "market-baselines/1"
MODES = ("pre_open", "intraday")
FIELDS = ("open", "last", "close")
COLUMNS = {
    "calendar": ("market", "timezone", "trading_date", "segment", "status", "open_at",
                 "close_at", "source", "source_version"),
    "observations": ("instrument", "contract", "trading_date", "segment", "field", "value",
                     "unit", "basis", "event_time", "published_at", "available_at",
                     "revision", "source", "source_version"),
    "rolls": ("series", "near", "far", "effective_from", "effective_to", "available_at",
              "source", "source_version"),
    "decisions": ("decision_id", "mode", "trading_date", "cutoff"),
}
END = datetime.max.replace(tzinfo=timezone.utc)


class Withheld(Exception):
    """A signal, feature or outcome that must not be computed; the message is the reason."""


@dataclass(frozen=True)
class Segment:
    market: str
    trading_date: date
    name: str
    open_at: datetime
    close_at: datetime


@dataclass(frozen=True)
class Observation:
    instrument: str
    contract: str
    segment: Segment
    field: str
    value: float | None
    unit: str
    basis: str
    event_time: datetime | None
    published_at: datetime | None
    available_at: datetime | None
    revision: int
    source: str
    source_version: str

    @property
    def dated(self):
        return None not in (self.event_time, self.published_at, self.available_at)


@dataclass(frozen=True)
class Roll:
    series: str
    near: str
    far: str
    effective_from: date
    effective_to: date
    available_at: datetime | None
    source: str
    source_version: str


@dataclass(frozen=True)
class Decision:
    decision_id: str
    mode: str
    trading_date: date
    cutoff: datetime


def timestamp(text, optional=False):
    if optional and not text:
        return None
    value = datetime.fromisoformat(text)
    if value.utcoffset() is None:
        raise ValueError(f"Timestamp needs a UTC offset: {text}")
    return value


def in_zone(value, zone):
    if value.utcoffset() != value.astimezone(zone).utcoffset():
        raise ValueError(f"Offset of {value.isoformat()} does not match {zone.key}")
    return value


def required(row, *names):
    for name in names:
        if not row[name].strip():
            raise ValueError(f"Missing {name} in {row}")


class Calendar:
    """Explicit sessions. Dates without a row are unknown, never assumed closed."""

    def __init__(self, rows):
        self.zones, self.dates = {}, defaultdict(set)
        self.segments = defaultdict(list)
        labels = defaultdict(set)
        for row in rows:
            required(row, "market", "timezone", "trading_date", "segment", "source",
                     "source_version")
            market, name = row["market"], row["segment"]
            day, zone = date.fromisoformat(row["trading_date"]), ZoneInfo(row["timezone"])
            if self.zones.setdefault(market, zone) != zone:
                raise ValueError(f"Conflicting timezones for {market}")
            if name in labels[market, day]:
                raise ValueError(f"Duplicate calendar row: {market} {day} {name}")
            labels[market, day].add(name)
            self.dates[market].add(day)
            if row["status"] == "closed":
                if row["open_at"] or row["close_at"] or name not in ("all", "night"):
                    raise ValueError(f"Invalid closed row: {market} {day} {name}")
                continue
            if row["status"] != "open" or name == "all":
                raise ValueError(f"Invalid calendar status: {market} {day} {name}")
            opened, closed = (in_zone(timestamp(row[k]), zone) for k in ("open_at", "close_at"))
            local = opened.date()
            if closed <= opened or (local >= day if name == "night" else local != day):
                raise ValueError(f"Invalid session hours: {market} {day} {name}")
            self.segments[market].append(Segment(market, day, name, opened, closed))
        for market, segments in self.segments.items():
            segments.sort(key=lambda s: s.open_at)
            for before, after in zip(segments, segments[1:]):
                if after.open_at < before.close_at or after.trading_date < before.trading_date:
                    raise ValueError(f"Overlapping or misordered sessions in {market}")
            for day in {s.trading_date for s in segments}:
                if "all" in labels[market, day]:
                    raise ValueError(f"Date is both open and closed: {market} {day}")
            if any("night" in labels[market, day] for day in self.dates[market]):
                for day in {s.trading_date for s in segments}:
                    if "night" not in labels[market, day]:
                        raise ValueError(f"State whether a night session ran: {market} {day}")
        self.index = {(s.market, s.trading_date, s.name): s
                      for segments in self.segments.values() for s in segments}
        self.finals = {market: list({s.trading_date: s for s in segments}.values())
                       for market, segments in self.segments.items()}

    def day(self, market, day):
        return [s for s in self.segments[market] if s.trading_date == day]

    def previous_finals(self, market, day, count):
        finals = self.finals.get(market, [])
        end = bisect_left(finals, day, key=lambda s: s.trading_date)
        if end < count:
            raise Withheld("calendar_gap")
        found = finals[end - count:end]
        self.check_cover(market, found[0].trading_date, day)
        return found

    def check_cover(self, market, start, end):
        days = (end - start).days
        if any(start + timedelta(n) not in self.dates[market] for n in range(days + 1)):
            raise Withheld("calendar_gap")

    def endpoints(self, market, window_start, cutoff):
        """Last segment opened by window_start and last one opened inside the window."""
        opened = [s for s in self.segments[market] if s.open_at < cutoff]
        base = [s for s in opened if s.open_at <= window_start]
        if not base:
            raise Withheld("calendar_gap")
        self.check_cover(market, base[-1].trading_date,
                         cutoff.astimezone(self.zones[market]).date())
        if len(opened) == len(base):
            raise Withheld("no_new_session")
        return base[-1], opened[-1]


class Dataset:
    def __init__(self, tables, config):
        for name, columns in COLUMNS.items():
            for row in tables[name]:
                if set(row) != set(columns) or None in row.values():
                    raise ValueError(f"Columns of {name} must be {', '.join(columns)}")
        self.config = config
        if type(config["synthetic"]) is not bool or not config["dataset"].strip():
            raise ValueError("State the dataset name and whether it is synthetic")
        self.max_age = timedelta(minutes=config["max_age_minutes"])
        if self.max_age <= timedelta(0) or config["min_train"] < 4:
            raise ValueError("max_age_minutes must be positive and min_train at least 4")
        self.calendar = Calendar(tables["calendar"])
        self.markets = config["instruments"]
        self.home = config["decision_market"]
        for market in {self.home, *self.markets.values()}:
            if market not in self.calendar.zones:
                raise ValueError(f"No calendar for {market}")
        self.check_tasks()
        self.observations = defaultdict(list)
        self.load_observations(tables["observations"])
        self.rolls = self.load_rolls(tables["rolls"])
        self.decisions = self.load_decisions(tables["decisions"])

    def check_tasks(self):
        names = set()
        for task in self.config["tasks"]:
            members = {"equity_theme": task.get("members"),
                       "futures_spread": [task.get("series")]}.get(task["kind"])
            if not members or len(set(members)) != len(members) or task["name"] in names:
                raise ValueError(f"Invalid task: {task}")
            names.add(task["name"])
            if any(m not in self.markets for m in [*members, task["domestic"]]):
                raise ValueError(f"Unknown instrument in task {task['name']}")
            if self.markets[task["domestic"]] != self.home:
                raise ValueError("The domestic instrument must trade in the decision market")

    def load_observations(self, rows):
        seen = set()
        for row in rows:
            required(row, "instrument", "segment", "unit", "basis", "source", "source_version")
            if row["instrument"] not in self.markets or row["field"] not in FIELDS:
                raise ValueError(f"Unknown instrument or field: {row}")
            key = (self.markets[row["instrument"]], date.fromisoformat(row["trading_date"]),
                   row["segment"])
            segment = self.calendar.index.get(key)
            if segment is None:
                raise ValueError(f"Observation outside the calendar: {key}")
            value = float(row["value"]) if row["value"] else None
            if value is not None and not (isfinite(value) and value > 0):
                raise ValueError(f"Price must be positive and finite: {row}")
            event, published, available = (
                timestamp(row[k], optional=True)
                for k in ("event_time", "published_at", "available_at"))
            times = [t for t in (event, published, available) if t]
            if times != sorted(times):
                raise ValueError(f"Expected event <= publication <= availability: {row}")
            if event and event > segment.close_at:
                raise ValueError(f"Event is after its session; check the trading date: {row}")
            item = Observation(row["instrument"], row["contract"], segment, row["field"],
                               value, row["unit"], row["basis"], event, published, available,
                               int(row["revision"]), row["source"], row["source_version"])
            identity = (item.instrument, item.contract, segment, item.field,
                        event if item.field == "last" else None, item.revision)
            if item.revision < 1 or identity in seen:
                raise ValueError(f"Invalid or duplicate revision: {row}")
            seen.add(identity)
            self.observations[item.instrument, item.contract, segment].append(item)

    def load_rolls(self, rows):
        rolls = defaultdict(list)
        for row in rows:
            required(row, "series", "near", "far", "source", "source_version")
            roll = Roll(row["series"], row["near"], row["far"],
                        date.fromisoformat(row["effective_from"]),
                        date.fromisoformat(row["effective_to"]),
                        timestamp(row["available_at"], optional=True),
                        row["source"], row["source_version"])
            if roll.near == roll.far or roll.effective_to < roll.effective_from:
                raise ValueError(f"Invalid roll: {row}")
            rolls[roll.series].append(roll)
        for items in rolls.values():
            items.sort(key=lambda r: r.effective_from)
            if any(b.effective_from <= a.effective_to for a, b in zip(items, items[1:])):
                raise ValueError("Roll periods overlap")
        return rolls

    def load_decisions(self, rows):
        decisions = []
        for row in rows:
            required(row, "decision_id")
            item = Decision(row["decision_id"], row["mode"],
                            date.fromisoformat(row["trading_date"]),
                            in_zone(timestamp(row["cutoff"]), self.calendar.zones[self.home]))
            session = self.calendar.day(self.home, item.trading_date)
            if not session or item.mode not in MODES:
                raise ValueError(f"Invalid mode or closed decision date: {row}")
            if item.mode == "pre_open":
                valid = item.cutoff < session[0].open_at
            else:
                valid = session[0].open_at <= item.cutoff < session[-1].close_at
            earlier = [s for s in self.calendar.finals[self.home]
                       if s.trading_date < item.trading_date]
            if not valid or (earlier and item.cutoff < earlier[-1].close_at):
                raise ValueError(f"Cutoff does not fit {item.mode}: {row}")
            decisions.append(item)
        if len({d.decision_id for d in decisions}) != len(decisions):
            raise ValueError("Duplicate decision_id")
        return sorted(decisions, key=lambda d: d.cutoff)

    def visible(self, instrument, contract, segment, as_of):
        """Latest revision of each dated observation received strictly before as_of."""
        latest = {}
        for item in self.observations.get((instrument, contract, segment), ()):
            if item.dated and item.available_at < as_of:
                key = item.field, item.event_time if item.field == "last" else None
                if key not in latest or item.revision > latest[key].revision:
                    latest[key] = item
        return list(latest.values())

    def quote(self, instrument, contract, segment, as_of):
        """Final price of a finished segment, or a fresh print from one still trading."""
        finished = segment.close_at <= as_of
        fields = ("close",) if finished else ("open", "last")
        items = [i for i in self.visible(instrument, contract, segment, as_of)
                 if i.field in fields]
        if not items:
            rows = self.observations.get((instrument, contract, segment), ())
            undated = any(i.field in fields and not i.dated for i in rows)
            raise Withheld("undated" if undated else "missing")
        item = max(items, key=lambda i: i.event_time)
        if item.value is None:
            raise Withheld("missing")
        reference = segment.close_at if finished else as_of
        if item.event_time < segment.open_at or reference - item.event_time > self.max_age:
            raise Withheld("stale")
        return item

    def window_start(self, decision):
        return self.calendar.previous_finals(self.home, decision.trading_date, 1)[0].close_at

    def equity_component(self, instrument, decision):
        market = self.markets[instrument]
        row = {"instrument": instrument, "market": market,
               "timezone": self.calendar.zones[market].key}
        try:
            base, latest = self.calendar.endpoints(
                market, self.window_start(decision), decision.cutoff)
            start = self.quote(instrument, "", base, decision.cutoff)
            end = self.quote(instrument, "", latest, decision.cutoff)
            return row | {"status": "ok", "value": simple_return(start, end),
                          "base": evidence(start), "latest": evidence(end)}
        except Withheld as reason:
            return row | {"status": str(reason), "value": None}

    def theme(self, task, decision):
        parts = [self.equity_component(m, decision) for m in task["members"]]
        bad = sorted({p["status"] for p in parts} - {"ok", "no_new_session"})
        values = [p["value"] for p in parts if p["status"] == "ok"]
        status = "+".join(bad) if bad else "ok" if values else "no_new_session"
        return {"status": status, "unit": "return",
                "value": sum(values) / len(values) if status == "ok" else None,
                "members_used": len(values), "components": parts}

    def roll_on(self, series, day):
        return next((r for r in self.rolls.get(series, ())
                     if r.effective_from <= day <= r.effective_to), None)

    def spread(self, task, decision):
        series = task["series"]
        market = self.markets[series]
        result = {"unit": "change_over_base_near_price", "value": None, "series": series,
                  "market": market, "timezone": self.calendar.zones[market].key}
        try:
            base, latest = self.calendar.endpoints(
                market, self.window_start(decision), decision.cutoff)
            roll = self.roll_on(series, latest.trading_date)
            if roll is None:
                raise Withheld("roll_unmapped")
            if roll.available_at is None or roll.available_at >= decision.cutoff:
                raise Withheld("roll_not_available")
            before = self.roll_on(series, base.trading_date)
            rolled = before is None or (before.near, before.far) != (roll.near, roll.far)
            result |= {"near": roll.near, "far": roll.far, "rolled": rolled,
                       "roll_available_at": roll.available_at,
                       "roll_source": roll.source, "roll_source_version": roll.source_version}
            legs = roll.near, roll.far
            end = [self.quote(series, c, latest, decision.cutoff) for c in legs]
            try:
                start = [self.quote(series, c, base, decision.cutoff) for c in legs]
            except Withheld as reason:
                raise Withheld(f"roll_base_{reason}" if rolled else str(reason)) from None
            if len({(i.unit, i.basis) for i in start + end}) != 1:
                raise Withheld("incomparable")
            levels = [pair[0].value - pair[1].value for pair in (start, end)]
            change = levels[1] - levels[0]
            return result | {
                "status": "ok", "value": change / start[0].value, "price_unit": end[0].unit,
                "spread_base": levels[0], "spread_latest": levels[1], "spread_change": change,
                "components": [{"contract": c, "base": evidence(a), "latest": evidence(b)}
                               for c, a, b in zip(legs, start, end)]}
        except Withheld as reason:
            return result | {"status": str(reason)}

    def signal(self, task, decision):
        build = self.theme if task["kind"] == "equity_theme" else self.spread
        return {"task": task["name"], "decision_id": decision.decision_id,
                "mode": decision.mode, "trading_date": decision.trading_date,
                "cutoff": decision.cutoff,
                "tradable_from": self.tradable_from(decision)} | build(task, decision)

    def tradable_from(self, decision):
        for segment in self.calendar.day(self.home, decision.trading_date):
            if decision.cutoff < segment.close_at:
                return max(decision.cutoff, segment.open_at)

    def domestic_return(self, task, decision):
        """Last full domestic day before the open, or today's move so far when intraday."""
        market, cutoff = self.home, decision.cutoff
        if decision.mode == "pre_open":
            ends = self.calendar.previous_finals(market, decision.trading_date, 2)
        else:
            ends = self.calendar.endpoints(market, self.window_start(decision), cutoff)
        return simple_return(*(self.quote(task["domestic"], "", s, cutoff) for s in ends))

    def outcome(self, task, decision, as_of=END):
        """First price after the cutoff to the same day's close, as known at as_of."""
        session = self.calendar.day(self.home, decision.trading_date)
        if session[-1].close_at >= as_of:
            raise Withheld("missing")
        wanted = ("open",) if decision.mode == "pre_open" else ("open", "last")
        segments = session[:1] if decision.mode == "pre_open" else session
        entries = [i for s in segments for i in self.visible(task["domestic"], "", s, as_of)
                   if i.field in wanted and i.event_time > decision.cutoff
                   and i.event_time >= s.open_at]
        if not entries:
            raise Withheld("missing")
        entry = min(entries, key=lambda i: i.event_time)
        if entry.value is None:
            raise Withheld("missing")
        if entry.event_time - self.tradable_from(decision) > self.max_age:
            raise Withheld("stale")
        return simple_return(entry, self.quote(task["domestic"], "", session[-1], as_of))

    def compare(self, task, mode, signals):
        """Expanding-window forecasts from the domestic return, without and with the signal."""
        excluded, rows, scored = Counter(), [], []
        for decision in (d for d in self.decisions if d.mode == mode):
            signal = signals[task["name"], decision.decision_id]
            if signal["status"] != "ok":
                excluded[f"signal:{signal['status']}"] += 1
                continue
            try:
                domestic = self.domestic_return(task, decision)
            except Withheld as reason:
                excluded[f"baseline:{reason}"] += 1
                continue
            train = []
            for past, features in rows:
                try:
                    train.append((features, self.outcome(task, past, decision.cutoff)))
                except Withheld:
                    pass
            features = (domestic, signal["value"])
            rows.append((decision, features))
            try:
                actual = self.outcome(task, decision)
            except Withheld as reason:
                excluded[f"outcome:{reason}"] += 1
                continue
            if len(train) < self.config["min_train"]:
                excluded["warm_up"] += 1
                continue
            y = [t[1] for t in train]
            base = forecast([t[0][:1] for t in train], y, features[:1])
            augmented = forecast([t[0] for t in train], y, features)
            if base is None or augmented is None:
                excluded["singular_fit"] += 1
                continue
            scored.append({"decision_id": decision.decision_id, "train": len(train),
                           "actual": actual, "baseline": base, "augmented": augmented})
        return {"task": task["name"], "mode": mode, "scored": len(scored),
                "excluded": dict(sorted(excluded.items())),
                "baseline": metrics(scored, "baseline"),
                "augmented": metrics(scored, "augmented"), "forecasts": scored}

    def run(self):
        tasks = self.config["tasks"]
        signals = {(t["name"], d.decision_id): self.signal(t, d)
                   for t in tasks for d in self.decisions}
        return {"contract_version": CONTRACT_VERSION, "dataset": self.config["dataset"],
                "synthetic": self.config["synthetic"], "signals": list(signals.values()),
                "comparison": [self.compare(t, m, signals) for t in tasks for m in MODES]}


def simple_return(start, end):
    if (start.unit, start.basis) != (end.unit, end.basis):
        raise Withheld("incomparable")
    return end.value / start.value - 1


def evidence(item):
    return {"trading_date": item.segment.trading_date, "segment": item.segment.name,
            "field": item.field, "value": item.value, "unit": item.unit, "basis": item.basis,
            "event_time": item.event_time, "published_at": item.published_at,
            "available_at": item.available_at, "revision": item.revision,
            "source": item.source, "source_version": item.source_version}


def forecast(xs, ys, x):
    """Least squares with an intercept and one or two features; None if not identified."""
    n, mean_y = len(ys), sum(ys) / len(ys)
    scaled, new = [], []
    for column, value in zip(zip(*xs), x):
        mean = sum(column) / n
        spread = sqrt(sum((v - mean) ** 2 for v in column) / n)
        if spread < 1e-12:
            return None
        scaled.append([(v - mean) / spread for v in column])
        new.append((value - mean) / spread)
    cov = [sum(a * (b - mean_y) for a, b in zip(c, ys)) / n for c in scaled]
    if len(scaled) == 1:
        return mean_y + cov[0] * new[0]
    r = sum(a * b for a, b in zip(*scaled)) / n
    if 1 - r * r < 1e-9:
        return None
    return mean_y + ((cov[0] - r * cov[1]) * new[0] + (cov[1] - r * cov[0]) * new[1]) / (1 - r * r)


def metrics(rows, name):
    if not rows:
        return None
    errors = [r[name] - r["actual"] for r in rows]
    return {"mae": sum(map(abs, errors)) / len(rows),
            "rmse": sqrt(sum(e * e for e in errors) / len(rows)),
            "sign_hits": sum(r[name] * r["actual"] > 0 for r in rows)}


def read_tables(folder):
    folder, tables = Path(folder), {}
    for name, columns in COLUMNS.items():
        with (folder / f"{name}.csv").open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if tuple(reader.fieldnames or ()) != columns:
                raise ValueError(f"Columns of {name}.csv must be {', '.join(columns)}")
            tables[name] = list(reader)
    return tables, json.loads((folder / "config.json").read_text(encoding="utf-8"))
