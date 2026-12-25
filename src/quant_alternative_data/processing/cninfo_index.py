"""Normalize one saved CNINFO hisAnnouncement/query JSON page. Offline only.

`parse` returns one flat dict per announcement and security, sorted by time, ID and code. Any
malformed record rejects the whole page, so nothing is dropped silently. Every announcement ID
is kept: a revised filing never replaces the original.

* `announcement_time_ms` is the source's own value. It is not evidence of when a document became
  public or tradable.
* `revision_hint` lists wording found in the title. It is not a verified link to another filing.
* One page says nothing about whether the other pages were collected.
"""
import re

EM = re.compile(r"</?em(?:\s[^>]*)?>", re.IGNORECASE)
ID = re.compile(r"[1-9][0-9]{0,19}")
CODE = re.compile(r"[0-9A-Z]{5,6}")
# No absolute URLs, hidden or parent segments, escapes, queries or backslashes.
PDF = re.compile(r"(?:[a-z0-9_-][a-z0-9._-]*/)*[a-z0-9_-][a-z0-9._-]*\.pdf",
                 re.ASCII | re.IGNORECASE)
# "补充流动资金" is working-capital funding, not a supplement to a filing.
REVISION = re.compile(r"更正|修订|修正|更新|已取消|补充(?!流动资金)")
# 1985 to 2128 in milliseconds: rejects values in seconds or microseconds.
TIME_RANGE = range(500_000_000_000, 5_000_000_000_000)


def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _record(raw):
    """Return (announcement fields, security codes) for one source record."""
    if not isinstance(raw, dict):
        raise ValueError("record is not an object")
    number, codes, title, time, path = (raw.get(key) for key in (
        "announcementId", "secCode", "announcementTitle", "announcementTime", "adjunctUrl"))
    if type(number) is int:
        number = str(number)
    if not _matches(ID, number):
        raise ValueError("invalid announcementId")
    codes = codes.split(",") if isinstance(codes, str) else []
    if not codes or not all(_matches(CODE, code) for code in codes):
        raise ValueError("invalid secCode")
    title = EM.sub("", title).strip() if isinstance(title, str) else ""
    if not title:
        raise ValueError("invalid announcementTitle")
    if type(time) is not int or time not in TIME_RANGE:
        raise ValueError("invalid announcementTime")
    if not _matches(PDF, path):
        raise ValueError("adjunctUrl is not a safe relative PDF path")
    hint = ",".join(dict.fromkeys(REVISION.findall(title)))
    return dict(announcement_id=number, title=title, announcement_time_ms=time,
                adjunct_path=path, revision_hint=hint), codes


def parse(payload):
    """Return sorted rows from a decoded page, or raise ValueError."""
    if not isinstance(payload, dict) or "announcements" not in payload:
        raise ValueError("Expected a JSON object with announcements")
    totals = [payload[key] for key in ("totalAnnouncement", "totalRecordNum")
              if payload.get(key) is not None]
    if any(type(total) is not int or total < 0 for total in totals):
        raise ValueError("Invalid total")
    records = payload["announcements"]
    if records is None or records == []:
        if not totals or any(totals) or payload.get("hasMore"):
            raise ValueError("Empty page without an explicit zero total")
        return []
    if not isinstance(records, list):
        raise ValueError("announcements must be a list")
    if 0 in totals:
        raise ValueError("Zero total contradicts the supplied announcements")

    known, rows = {}, {}
    for position, raw in enumerate(records):
        try:
            fields, codes = _record(raw)
        except ValueError as error:
            raise ValueError(f"Announcement {position}: {error}") from None
        number = fields["announcement_id"]
        if known.setdefault(number, fields) != fields:
            raise ValueError(f"Announcement {position}: conflicting content for ID {number}")
        for code in codes:
            rows[number, code] = dict(security_code=code, **fields)
    return sorted(rows.values(), key=lambda row: (
        row["announcement_time_ms"], int(row["announcement_id"]), row["security_code"]))
