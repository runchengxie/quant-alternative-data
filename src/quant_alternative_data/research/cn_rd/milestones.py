"""Build a project-level evidence table before the open of a given date."""
import argparse
import csv
from dataclasses import asdict, dataclass, fields
from datetime import date
from pathlib import Path
import sys

from ...paths import example_path

STAGES = {"prototype", "customer_validation", "pilot", "award",
          "batch_delivery", "cancelled", "unknown"}


def available_date(public_date, first_seen):
    if public_date is None or first_seen is None:
        return None
    return max(public_date, first_seen)


@dataclass(frozen=True)
class Disclosure:
    issuer: str
    project: str
    event: str
    revision: int
    public_date: date
    first_seen: date
    stage: str
    source: str

    @property
    def available(self):
        return available_date(self.public_date, self.first_seen)


def load(path):
    expected = [f.name for f in fields(Disclosure)]
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != expected:
            raise ValueError(f"Expected columns {expected}")
        for row in reader:
            if None in row or not all(v and v.strip() == v for v in row.values()):
                raise ValueError(f"Malformed row {reader.line_num}")
            row["revision"] = int(row["revision"])
            for key in ("public_date", "first_seen"):
                row[key] = date.fromisoformat(row[key])
            item = Disclosure(**row)
            key = (item.issuer, item.project, item.event, item.revision)
            if item.stage not in STAGES or item.revision < 1 or key in seen:
                raise ValueError(f"Invalid stage, revision or duplicate at {reader.line_num}")
            seen.add(key)
            yield item


def visible_versions(records, cutoff, event_key):
    """Yield original and current versions for each visible event, or all if cutoff is None."""
    events = {}
    for item in records:
        available = available_date(item.public_date, item.first_seen)
        if cutoff is None or (available is not None and available < cutoff):
            key = event_key(item)
            versions = events.setdefault(key, {})
            if item.revision < 1 or item.revision in versions:
                raise ValueError(f"Invalid or duplicate revision for {key}")
            versions[item.revision] = item

    for key, versions in events.items():
        if 1 not in versions:
            raise ValueError(f"Missing visible original for {key}")
        yield key, versions[1], versions[max(versions)]


def snapshot(records, cutoff):
    """Choose the latest original event, then its latest visible revision."""
    projects = {}
    for key, original, current in visible_versions(
        records, cutoff, lambda item: (item.issuer, item.project, item.event)
    ):
        by_date = projects.setdefault(key[:2], {})
        if original.public_date in by_date:
            raise ValueError(f"Ambiguous same-day events for {key[:2]}")
        by_date[original.public_date] = current

    for project in sorted(projects):
        history = projects[project]
        event_date = max(history)
        yield {"as_of": cutoff, "event_date": event_date, **asdict(history[event_date])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--as-of", required=True, type=date.fromisoformat)
    args = parser.parse_args()
    rows = list(snapshot(load(example_path(args.csv)), args.as_of))
    columns = ["as_of", "event_date"] + [f.name for f in fields(Disclosure)]
    writer = csv.DictWriter(sys.stdout, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
