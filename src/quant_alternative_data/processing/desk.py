"""Validate the offline Research Desk projection before selecting a panel."""

from hashlib import sha256
import json
import re


KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}")
SHA = re.compile(r"[0-9a-f]{64}")
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
                   r"(?::[0-9]{2}(?:\.[0-9]{1,3})?)?(?:Z|[+-][0-9]{2}:[0-5][0-9])")
FIELDS = {"issuer", "product", "unit", "kind", "assertion", "event"}
ROW = {"id", "version", "issuer", "sha256", "effective", "available",
       "disputed_fields", "evidence"}
SOURCE = {"first_seen", "publication_precision", "published", "source_sha256"}


def read_json(path):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate JSON key")
        return obj

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _projection(row, legacy):
    if not isinstance(row, dict) or not ROW.issubset(row) or (not legacy and row.keys() != ROW):
        raise ValueError("invalid claim fields")
    if not (_matches(KEY, row["id"]) and _matches(KEY, row["issuer"])
            and _matches(SHA, row["sha256"]) and type(row["version"]) is int):
        raise ValueError("invalid claim identity")
    fields = row["disputed_fields"]
    if (not isinstance(fields, list)
            or not all(isinstance(k, str) and k in FIELDS for k in fields)
            or fields != sorted(set(fields))):
        raise ValueError("invalid disputed fields")
    sources = row["evidence"]
    if not isinstance(sources, list) or not 1 <= len(sources) <= 128:
        raise ValueError("invalid evidence count")
    dates = [row["effective"], row["available"]]
    for item in sources:
        if not isinstance(item, dict) or (not legacy and item.keys() != SOURCE):
            raise ValueError("invalid evidence fields")
        if item.get("source_sha256") is not None and not _matches(SHA, item["source_sha256"]):
            raise ValueError("invalid source digest")
        if not {"published", "first_seen", "publication_precision"} <= item.keys():
            raise ValueError("missing evidence times")
        precision = item["publication_precision"]
        if precision not in ("timestamp", "sec_acceptance", "date_end_proxy", "unknown") or (
            (item["published"] is None) != (precision == "unknown")
        ):
            raise ValueError("invalid publication precision")
        dates.extend([item["published"], item["first_seen"]])
    if any(d is not None and not _matches(STAMP, d) for d in dates):
        raise ValueError("expected offset timestamps with at most millisecond precision")


def verify_history(history, legacy=False):
    """Return last versions and the verified projection digest, or None for legacy."""
    if not isinstance(history, dict) or history.get("as_of", "") is not None:
        raise ValueError("use --export-history without a cutoff")
    if legacy:
        if history.get("schema") != "company-events.result.v1":
            raise ValueError("legacy inspection requires a v1 query result")
    elif (history.keys() != {"schema", "scope", "as_of", "manifest", "results"}
          or history["schema"] != "company-events.history.v1"
          or history["scope"] != "all_versions"):
        raise ValueError("use --export-history, not a query result")
    rows = history.get("results")
    if not isinstance(rows, list):
        raise ValueError("expected a list of claim versions")
    versions = {}
    previous = ""
    for row in rows:
        _projection(row, legacy)
        key = row["id"]
        if key < previous or row["version"] != versions.get(key, 0) + 1:
            raise ValueError("unordered, incomplete or duplicate history")
        versions[key] = row["version"]
        previous = key
    if legacy:
        return versions, None

    # The projection only permits ASCII strings, integers, arrays, objects
    # and null. Sorting object keys makes whitespace and key order irrelevant.
    payload = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = sha256(payload).hexdigest()
    manifest = history["manifest"]
    expected = dict(row_count=len(rows), heads=[[k, v] for k, v in versions.items()], sha256=digest)
    # JSON distinguishes true and 1, and integer counts from floats.
    if json.dumps(manifest, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError("history manifest mismatch")
    return versions, digest
