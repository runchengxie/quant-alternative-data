"""What Korean earnings results survive an annual-label requirement? Offline, two readers."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path

from ..paths import KOREA_ANNUAL, KOREA_CASH
from ..storage import outside
from . import kr_cash as cash
from . import kr_dart as dart
from .audit_values import signature, verify

LABELS = ("english", "korean", "literal", "blank", "other")
GROUPS = ("explicit", "mixed", "implicit")
SUPPORT = (*GROUPS, "unsupported")
RULES = ("archive", "strict", "uniform")
COUNTS = ("year", "broad", "eligible", "outcomes", "strictEligible", "strictOutcomes",
          "early", "uniformEligible", "uniformOutcomes", *GROUPS)
MEASURES = ("base", "direct", "extra", "late_base", "late_direct", "late_extra")
SAMPLE = ("year", "formed", "scored", "train", "late_train")


def line(*fields):
    parts = [str(v) if v is not None else "" for v in fields]
    if any("|" in s or "\n" in s or "\r" in s for s in parts):
        raise ValueError("Invalid value in comparison")
    return "|".join(parts)


def evidence(row):
    return line(row.code, row.end, row.name, row.market, row.sector, row.month,
                row.field, row.value, row.prior, int(row.implicit))


def panel_signature(accounts):
    return signature(line(code, a.name, a.sector, *(getattr(a, k) for k in cash.AMOUNTS))
                     for code, a in accounts.items() if cash.usable(a))


def per_year(year, rows, labels):
    original = [r for r in rows if year >= 2023 or not r.implicit]
    source = dart.by_code(original)
    # Drop rows BEFORE combining conflicting amounts. This also applies to next year's outcomes.
    archive = {code: dart.combine(items) for code, items in source.items()}
    strict = {code: dart.combine(items) for code, items in
              dart.by_code(r for r in rows if not r.implicit).items()}
    uniform = {code: dart.combine(items) for code, items in dart.by_code(rows).items()}
    counts = Counter()
    fields = {key: Counter() for key in dart.KIND}
    patterns = [0]*8
    for code, a in archive.items():
        if a.status == "ok":
            items = source[code]
            counts[group(items)] += 1
            mask = 0
            for bit, field in enumerate(dart.KIND):
                part = [r for r in items if r.field == field]
                fields[field][group(part)] += 1
                if any(r.implicit for r in part):
                    mask |= 1 << bit
                if not any(not r.implicit and r.value == getattr(a, field) for r in part):
                    fields[field]["unsupported"] += 1
            patterns[mask] += 1
    broad = dart.broad(original)
    result = dict(year=year, broad=len(broad), eligible=counts.total(),
                  outcomes=sum(map(cash.usable, archive.values())),
                  strictEligible=sum(a.status == "ok" for a in strict.values()),
                  strictOutcomes=sum(map(cash.usable, strict.values())),
                  early=len(rows)-len(original),
                  uniformEligible=sum(a.status == "ok" for a in uniform.values()),
                  uniformOutcomes=sum(map(cash.usable, uniform.values())),
                  uniformHash=panel_signature(uniform),
                  labels={k: labels.get(k, 0) for k in LABELS},
                  patterns=patterns, fields={key:{k:v[k] for k in SUPPORT} for key,v in fields.items()},
                  rawHash=signature(map(evidence, rows)),
                  broadHash=signature(line(*key, *v) for key, v in broad.items()),
                  archiveHash=panel_signature(archive), strictHash=panel_signature(strict))
    result.update({k: counts[k] for k in GROUPS})
    return result, archive, strict, uniform


def group(items):
    if not items:
        raise ValueError("Missing field for eligible account")
    if all(r.implicit for r in items):
        return "implicit"
    return "mixed" if any(r.implicit for r in items) else "explicit"


def study(root, manifest, pins, stop):
    proof = {"years": []}
    panels = {rule: {} for rule in RULES}
    for year, rows, labels in dart.annual_rows(root, manifest, pins["inputs"], stop=stop, include_early=True):
        item, panels["archive"][year], panels["strict"][year], panels["uniform"][year] = per_year(year, rows, labels)
        proof["years"].append(item)
    baseline = io.StringIO()
    cash.write_panel(panels["archive"], baseline)
    if sha256(baseline.getvalue().encode("ascii")).hexdigest() != pins["panel"]:
        raise ValueError("Earlier Korea panel changed")
    for rule, panel in panels.items():
        proof[rule] = [{k:v for k,v in row.items() if v is not None} for row in cash.annual_scores(panel, "name")]
    return proof


def count(value):
    if type(value) is not int or not 0 <= value <= 10_000_000:
        raise ValueError("Invalid count")
    return value


def render(proof):
    """Restrict the chart to annual totals and whole-cohort errors."""
    result = {name: [] for name in ("years", *RULES)}
    for year, item in zip(dart.YEARS, proof["years"], strict=True):
        if item["year"] != year:
            raise ValueError("Invalid receipt year")
        record = {k: count(item[k]) for k in COUNTS}
        record["labels"] = {k: count(item["labels"][k]) for k in LABELS}
        record["fields"] = {field:{k:count(item["fields"][field][k]) for k in SUPPORT}
                            for field in dart.KIND}
        record["patterns"] = [count(v) for v in item["patterns"]]
        if len(record["patterns"]) != 8 or sum(record["patterns"]) != record["eligible"]:
            raise ValueError("Incorrect coverage by item")
        result["years"].append(record)
    for rule in RULES:
        for year, item in zip(dart.YEARS[:-1], proof[rule], strict=True):
            if item["year"] != year:
                raise ValueError("Invalid forecast year")
            record = {k: count(item[k]) for k in SAMPLE if k in item}
            for key in MEASURES:
                if key in item:
                    v = item[key]
                    if type(v) not in (float, int) or not 0 <= v <= 200 or not item["scored"]:
                        raise ValueError("Invalid forecast error")
                    record[key] = round(v, 10)
            result[rule].append(record)
    return "export const annual = " + json.dumps(result, sort_keys=True, allow_nan=False, indent=2) + ";\n"


def replay(archive, manifest, audit, pins):
    root, source, audit = map(outside, (archive, manifest, audit))
    if not audit.is_file() or not 0 < audit.stat().st_size <= 2*1024**2:
        raise ValueError("Expected a separate Java archive audit")
    proof = study(root, source, pins, audit.parent / "STOP")
    verify(proof, json.loads(audit.read_bytes()), tolerance=1e-9)
    chart = render(proof)
    if sha256(chart.encode()).hexdigest() != pins["chart"]:
        raise ValueError("Annual summary changed")
    return chart


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "manifest", "audit"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    pins = json.loads(KOREA_ANNUAL.read_bytes())
    pins["inputs"] = json.loads(KOREA_CASH.read_bytes())["inputs"]
    print(replay(args.archive, args.manifest, args.audit, pins), end="")


if __name__ == "__main__":
    main()
