"""Replay the CN1 development comparison from the manual review in docs/pilot.md."""
import argparse
import csv
from dataclasses import asdict, dataclass
from datetime import date
import json

from audit_filings import INDEX
from milestones import visible_versions


@dataclass(frozen=True)
class Project:
    name: str
    goal_key: str | None
    rd_stage: str
    order: str = "unknown"
    shipment: str = "unknown"
    customer_acceptance: str = "unknown"
    recognized_revenue: str = "unknown"


@dataclass(frozen=True)
class Report:
    issuer: str
    year: int
    url: str
    sha256: str
    pages: str
    rows: str
    public_date: date | None
    first_seen: date | None
    projects: tuple[Project, ...]
    revision: int = 1
    reviewer: str | None = None
    counterevidence: str | None = None


def inovance_reports():
    # Local keys encode the pilot's manual objective matches, not objective text.
    with INDEX.open(encoding="utf-8", newline="") as stream:
        filings = {row["year"]: row for row in csv.DictReader(stream)
                   if row["code"] == "300124"}
    return (
        Report("300124", 2024, filings["2024"]["url"], filings["2024"]["sha256"],
               "34", "64-66", date(2025, 4, 29), None, (
                   Project("直线执行器", "G1", "development"),
                   Project("高功率密度无框电机", "G2", "planning"),
                   Project("微型行星减速器", "G3", "development"),
               )),
        Report("300124", 2025, filings["2025"]["url"], filings["2025"]["sha256"],
               "35-36", "57-59", date(2026, 4, 28), None, (
                   Project("直线执行器", "G1", "validation"),
                   Project("高功率密度无框电机", "G2", "validation"),
                   Project("微型行星减速器", "G3", "development"),
               )),
    )


def same_goal(left, right):
    return bool(left.goal_key and left.goal_key.strip() and left.goal_key == right.goal_key)


def candidates(project, rows):
    return [i for i, row in enumerate(rows)
            if (project.name.strip() and project.name == row.name) or same_goal(project, row)]


def pair_projects(before, after):
    """Keep candidate indices for review, accepting only reciprocal, unique matches."""
    forward = [candidates(row, after) for row in before]
    backward = [candidates(row, before) for row in after]
    for i, choices in enumerate(forward):
        flags = []
        if not choices:
            flags.append("missing_after")
        elif len(choices) > 1 or len(backward[choices[0]]) > 1:
            flags.append("ambiguous")
            if len({(after[j].name, after[j].goal_key) for j in choices}) > 1:
                flags.append("possible_split")
        else:
            later = after[choices[0]]
            names_known = before[i].name.strip() and later.name.strip()
            if not names_known or not same_goal(before[i], later):
                flags.append("ambiguous")
            elif before[i].name != later.name:
                flags.append("possible_rename")
        yield {"before": i, "after_candidates": choices, "matched": not flags, "flags": flags}
    for j, choices in enumerate(backward):
        if not choices:
            yield {"before": None, "after_candidates": [j], "matched": False,
                   "flags": ["missing_before"]}


def compare(reports, cutoff=None):
    """Compare two reports retrospectively or replay complete report revisions."""
    if cutoff is not None:
        reports = [current for _, _, current in visible_versions(
            reports, cutoff, lambda report: (report.issuer, report.year)
        )]
        if len(reports) < 2:
            return None
    before, after = sorted(reports, key=lambda report: report.year)
    if before.issuer != after.issuer or before.year == after.year:
        raise ValueError("Expected one issuer and two distinct fiscal years")
    return {
        "as_of": cutoff,
        "before": asdict(before),
        "after": asdict(after),
        "pairs": list(pair_projects(before.projects, after.projects)),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat)
    result = compare(inovance_reports(), parser.parse_args().as_of)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
