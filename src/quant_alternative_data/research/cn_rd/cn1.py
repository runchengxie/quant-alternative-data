"""Replay the CN1 development comparison from the manual review in docs/pilot.md."""
import argparse
import csv
from dataclasses import asdict, dataclass
from datetime import date
import json

from ...paths import DEVELOPMENT_INDEX as INDEX
from .milestones import visible_versions


@dataclass(frozen=True)
class Project:
    name: str
    goal_key: str | None
    rd_stage: str
    page: int | None = None
    item: int | None = None

    @property
    def reference(self):
        return self.page, self.item, self.name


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


SUFFIX_REASON = ("FY2024 appends the generic suffix 项目 and FY2025 omits it; "
                 "the purpose and target columns match in both reports")

# Keyed by both file hashes, so a corrected report needs a new review.
REVIEWED_ALIASES = {
    ("271b6fa60c77754161e3087d043b117cf301303fa2e745e96c9c88bf569d6ef5",
     "622e4c655a31d41eca5e18fde18be214aeddef7d8a29a51d429efa1f322f8f01"): {
        ((34, 64, "直线执行器项目"), (35, 57, "直线执行器")): SUFFIX_REASON,
        ((34, 65, "高功率密度无框电机项目"), (35, 58, "高功率密度无框电机")): SUFFIX_REASON,
        ((34, 66, "微型行星减速器项目"), (36, 59, "微型行星减速器")): SUFFIX_REASON,
    },
}


def inovance_reports():
    # Local keys encode manual purpose-and-target matches, not the disclosed text.
    with INDEX.open(encoding="utf-8", newline="") as stream:
        filings = {row["year"]: row for row in csv.DictReader(stream)
                   if row["code"] == "300124"}
    return (
        Report("300124", 2024, filings["2024"]["url"], filings["2024"]["sha256"],
               "34", "64-66", date(2025, 4, 29), None, (
                   Project("直线执行器项目", "G1", "development", page=34, item=64),
                   Project("高功率密度无框电机项目", "G2", "planning", page=34, item=65),
                   Project("微型行星减速器项目", "G3", "development", page=34, item=66),
               )),
        Report("300124", 2025, filings["2025"]["url"], filings["2025"]["sha256"],
               "35-36", "57-59", date(2026, 4, 28), None, (
                   Project("直线执行器", "G1", "validation", page=35, item=57),
                   Project("高功率密度无框电机", "G2", "validation", page=35, item=58),
                   Project("微型行星减速器", "G3", "development", page=36, item=59),
               )),
    )


def same_goal(left, right):
    return bool(left.goal_key and left.goal_key.strip() and left.goal_key == right.goal_key)


def same_name(left, right, aliases):
    return bool(left.name.strip() and left.name == right.name
                or (left.reference, right.reference) in aliases)


def pair_projects(before, after, aliases=None):
    """Keep candidate indices for review, accepting only reciprocal, unique matches."""
    aliases = aliases or {}
    forward = [[j for j, right in enumerate(after)
                if same_name(left, right, aliases) or same_goal(left, right)]
               for left in before]
    backward = [[i for i, choices in enumerate(forward) if j in choices]
                for j in range(len(after))]
    for i, choices in enumerate(forward):
        flags = []
        reason = None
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
            elif not same_name(before[i], later, aliases):
                flags.append("possible_rename")
            else:
                reason = aliases.get((before[i].reference, later.reference))
        yield {"before": i, "after_candidates": choices, "before_name": before[i].name,
               "after_names": [after[j].name for j in choices],
               "normalization_reason": reason, "matched": not flags, "flags": flags}
    for j, choices in enumerate(backward):
        if not choices:
            yield {"before": None, "after_candidates": [j], "before_name": None,
                   "after_names": [after[j].name], "normalization_reason": None,
                   "matched": False, "flags": ["missing_before"]}


def visible_reports(reports, cutoff=None):
    """Return the reports visible at the cutoff, ordered by fiscal year."""
    reports = list(reports)
    for report in reports:
        if report.revision < 1:
            raise ValueError(f"Invalid revision {report.revision} for {report.issuer} {report.year}")
    if cutoff is not None:
        reports = [current for _, _, current in visible_versions(
            reports, cutoff, lambda report: (report.issuer, report.year)
        )]
    if len({r.issuer for r in reports}) > 1 or len({r.year for r in reports}) < len(reports):
        raise ValueError("Expected one issuer and distinct fiscal years")
    return sorted(reports, key=lambda report: report.year)


def pair_reports(before, after):
    return list(pair_projects(before.projects, after.projects,
                              REVIEWED_ALIASES.get((before.sha256, after.sha256))))


def compare(reports, cutoff=None):
    """Compare two reports retrospectively or replay complete report revisions."""
    reports = visible_reports(reports, cutoff)
    if cutoff is not None and len(reports) < 2:
        return None
    before, after = reports
    return {
        "as_of": cutoff,
        "before": asdict(before),
        "after": asdict(after),
        "pairs": pair_reports(before, after),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat)
    result = compare(inovance_reports(), parser.parse_args().as_of)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
