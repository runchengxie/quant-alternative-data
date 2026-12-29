"""Rebuild the frozen A-share R&D text cohort without opening quarantined PDFs."""

import csv
import re
from collections import Counter
from pathlib import Path

from ..research.cn_rd import holdout
from ..storage import git_marker
from .archive_growth import digest, registry
from .filing_counts import join_audit
from .revenue_pairs import pinned, unique

GROUPS = ("saved", "linked", "missing")
JAVA = ("code", "year", "group", "sha256", "layout_sha256", "pages")
ERRORS = ("timeout", "reader_error", "oversize")


def fresh(folder):
    if folder.resolve() != folder or any(git_marker(parent) for parent in (folder, *folder.parents)):
        raise ValueError("Use an absolute private path outside Git")
    folder.mkdir(mode=0o700)


def exchange(code):
    if re.fullmatch("(?:60|68)[0-9]{4}", code):
        return "SH"
    if re.fullmatch("(?:00|30)[0-9]{4}", code):
        return "SZ"
    raise ValueError("Out of scope code")


def eligible(docs, excluded, pilot):
    if any(r["code"] in excluded for r in docs):
        raise ValueError("Reserved issuer in archive")
    development = unique(pilot, "sha256")
    codes = {r["code"] for r in pilot}
    pairs = Counter((r["code"], r["year"]) for r in docs)
    result = {}
    for r in docs:
        code, year, key = r["code"], r["year"], r["sha256"]
        if not 2015 <= int(year) <= 2025 or key in result:
            raise ValueError("Invalid report identity")
        group = "expansion"
        if pairs[code, year] > 1:
            group = "versions"
        elif key in development:
            prior = development.pop(key)
            if any(r[k] != prior[k] for k in ("code", "year", "url")):
                raise ValueError("Changed pilot identity")
            group = "pilot"
        elif code in codes:
            group = "other_pilot_year"
        result[key] = dict(r, id=Path(r["url"]).stem, group=group, exchange=exchange(code))
    if development:
        raise ValueError("The pilot must be fully represented")
    return result


def attach(docs, receipts, source):
    """Only match exact report hashes. Do not substitute another edition or layout."""
    ok = "fresh" if source == "linked" else "ok"
    for key, row in unique(receipts, "sha256").items():
        doc = docs.get(key)
        if source != "missing" and (not doc or doc["group"] == "versions" or row["status"] != ok):
            continue
        if (
            not doc
            or doc["group"] == "versions"
            or "source" in doc
            or any(doc[k] != row[k] for k in ("code", "year", "id"))
        ):
            raise ValueError("Layout assignment collision or identity mismatch")
        status = row["status"]
        if status == ok:
            if not re.fullmatch("[0-9a-f]{64}", row["layout_sha256"]) or not re.fullmatch(
                "[1-9][0-9]{0,4}", row["pages"]
            ):
                raise ValueError("Invalid successful layout")
            status = "ok"
        elif status not in ERRORS or row["pages"] != "0" or row["layout_sha256"]:
            raise ValueError("Invalid failed reader receipt")
        doc.update(source=source, status=status, layout_sha256=row["layout_sha256"], pages=row["pages"])


def frame(archive, base, saved, linked, proof, missing=None):
    for path in (archive, base, saved, linked, missing):
        if path is not None and (not path.is_dir() or path.resolve(strict=True) != path):
            raise ValueError("Use canonical archive directories")
    protocol = holdout.load_protocol()
    if holdout.digest(holdout.PROTOCOL) != proof["protocol"]:
        raise ValueError("Changed reservation protocol")
    excluded = set(holdout.frozen_sample(protocol))
    if len(excluded) != 10:
        raise ValueError("Inconsistent reservation count")
    pilot = pinned(holdout.DEVELOPMENT_INDEX, proof["development"])
    raw = pinned(base / "registry.csv", proof["registry"])
    checks = pinned(base / "audit.csv", proof["audit"])
    rows = list(registry(archive, raw, ()))
    matched = join_audit(rows, checks)
    if (
        len(rows) != 12642
        or any(r["status"] != "ok" for r in matched)
        or sum(r["size"] for r in matched) != 58675035198
    ):
        raise ValueError("Incomplete PDF verification")
    # registry() validates the joined paths as one batch. Keep the original batch
    # assignment from the sealed inventory when emitting the private review frame.
    docs = eligible(raw, excluded, pilot)
    attach(docs, pinned(saved / "layouts.csv", proof["saved"]), "saved")
    attach(docs, pinned(linked / "receipts.csv", proof["linked"]), "linked")
    pending = {key for key, d in docs.items() if d["group"] != "versions" and "source" not in d}
    if len(pending) != 1186:
        raise ValueError("Changed recovery subset")
    if missing is not None:
        attach(docs, pinned(missing / "layouts.csv", proof["missing"]), "missing")
        if any("source" not in docs[key] for key in pending):
            raise ValueError("Missing recovery receipts")
    return docs, raw, checks, pending


def subset(output, raw, checks, pending, proof):
    fresh(output)
    for name, records, key in (("intake", raw, "sha256"), ("check", checks, "expected_sha256")):
        path = output / (name + ".csv")
        with path.open("x", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, list(records[0]))
            writer.writeheader()
            writer.writerows(r for r in records if r[key] in pending)
        if digest(path) != proof[name]:
            raise ValueError("Changed recovery inputs")


def manifest(docs, source, file):
    with file.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, JAVA)
        writer.writeheader()
        for doc in docs.values():
            if doc.get("source") == source and doc["status"] == "ok":
                writer.writerow({k: "rd" if k == "group" else doc[k] for k in JAVA})
