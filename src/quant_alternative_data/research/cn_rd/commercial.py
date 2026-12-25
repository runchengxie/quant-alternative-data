"""Replay CN1 project-level commercial evidence separately from the reported R&D stage."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date
import json

from .cn1 import inovance_reports, pair_reports, visible_reports
from .milestones import visible_versions

CLAIMS = ("order", "shipment", "customer_acceptance", "recognized_revenue")
FINDINGS = {"supports", "refutes", "unclear"}
SCOPES = {"project", "product_line", "segment", "company"}


@dataclass(frozen=True)
class ProjectRow:
    """One project row in one exact version of a report."""
    report_sha256: str
    page: int | None
    item: int | None
    name: str


@dataclass(frozen=True)
class Evidence:
    issuer: str
    event: str
    revision: int
    claim: str
    finding: str
    scope: str
    subject: str
    project: ProjectRow | None
    source: str
    source_version: str
    location: str
    public_date: date | None
    first_seen: date | None
    reviewer: str | None = None
    counterevidence: str | None = None


def inovance_evidence():
    report = inovance_reports()[1]
    return (
        Evidence(
            "300124", "FY2025-p27-components", 1, "shipment", "unclear", "product_line",
            "无框力矩电机", None, report.url, report.sha256, "page 27",
            report.public_date, report.first_seen,
            counterevidence="The passage reports first-generation components as developed and "
                            "delivered (交付) but also says samples are being sent (送样). It "
                            "names no specific customer and does not use the project name in item 58.",
        ),
    )


def validate(evidence):
    seen = set()
    for item in evidence:
        key = (item.issuer, item.event, item.revision)
        required = (item.issuer, item.event, item.subject, item.source,
                    item.source_version, item.location)
        if not all(value and value.strip() for value in required):
            raise ValueError(f"Missing identity or source for {key}")
        if item.claim not in CLAIMS or item.finding not in FINDINGS or item.scope not in SCOPES:
            raise ValueError(f"Invalid claim, finding or scope for {key}")
        if item.revision < 1 or key in seen:
            raise ValueError(f"Invalid or duplicate revision for {key}")
        seen.add(key)


def link_projects(reports):
    """Group rows across years only when their pairing was accepted."""
    rows = [[ProjectRow(r.sha256, p.page, p.item, p.name) for p in r.projects] for r in reports]
    if len(reports) < 2:
        return [([row], []) for report in rows for row in report]
    before, after = rows
    groups = []
    linked = set()
    after_flags = {}
    for pair in pair_reports(*reports):
        i, choices = pair["before"], pair["after_candidates"]
        if pair["matched"]:
            groups.append(([before[i], after[choices[0]]], []))
            linked.add(choices[0])
            continue
        if i is not None:
            groups.append(([before[i]], pair["flags"]))
        for j in choices:
            after_flags.setdefault(j, set()).update(pair["flags"])
    groups += [([row], sorted(after_flags.get(j, ())))
               for j, row in enumerate(after) if j not in linked]
    return groups


def hold_reason(item, issuer, row_counts):
    if item.scope != "project" or item.project is None:
        return "not_project_specific"
    count = row_counts[item.project] if item.issuer == issuer else 0
    if count != 1:
        return "ambiguous_project_row" if count else "no_visible_project_row"
    if not (item.reviewer and item.reviewer.strip()):
        return "unreviewed"
    return None


def status(items):
    findings = {item.finding for item in items}
    if "supports" in findings:
        contested = "refutes" in findings or any(
            item.finding == "supports" and item.counterevidence for item in items)
        return "disputed" if contested else "supported"
    return "refuted" if "refutes" in findings else "unknown"


def commercial_snapshot(reports, evidence, cutoff=None):
    """Assess each claim on its own from reviewed evidence tied to a project row."""
    evidence = list(evidence)
    validate(evidence)
    reports = visible_reports(reports, cutoff)
    if len(reports) > 2:
        raise ValueError("Expected at most two reports")
    groups = link_projects(reports)
    row_counts = Counter(row for rows, _ in groups for row in rows)
    issuer = reports[0].issuer if reports else None

    accepted, held = [], []
    for _, _, item in visible_versions(evidence, cutoff, lambda e: (e.issuer, e.event)):
        reason = hold_reason(item, issuer, row_counts)
        if reason:
            held.append({"reason": reason, "evidence": asdict(item)})
        else:
            accepted.append(item)

    projects = []
    for rows, flags in groups:
        claims = {}
        for claim in CLAIMS:
            items = [e for e in accepted if e.claim == claim and e.project in rows]
            claims[claim] = {"status": status(items), "evidence": [asdict(e) for e in items]}
        projects.append({"rows": [asdict(row) for row in rows], "pairing_flags": flags,
                         "claims": claims})
    return {"as_of": cutoff, "projects": projects, "held": held}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--as-of", type=date.fromisoformat)
    result = commercial_snapshot(inovance_reports(), inovance_evidence(),
                                 parser.parse_args().as_of)
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))


if __name__ == "__main__":
    main()
