"""Group parsed CNINFO rows into versions of one security's full annual report. Offline only.

`classify(rows)` takes `cninfo_index.parse` rows, from any number of pages, and returns a list of
JSON-friendly groups sorted by security code and fiscal year:

    security_code, fiscal_year    the year is read from the title only
    versions                      every kept announcement, ordered by time, then numeric ID
    original_candidate            an announcement ID, or None
    candidate_reason              "" with a candidate, otherwise why there is none

Each version has announcement_id, announcement_time_ms, title, adjunct_path and revision_hint as
supplied, plus `cancelled` (the title says 取消) and `kind`:

    clean      only an optional company name, the year and the report name
    marked     also says it is cancelled, revised, corrected, updated or supplemented
    unclear    any other wording around the name, or announced before the fiscal year ended

A candidate is the only clean version, strictly earlier than every marked one, in a group with
nothing unclear. The reasons are, in order of precedence, `unclear_title`, `no_clean_title`,
`several_clean_titles` and `not_first`.

* Summaries, English and H-share editions, notices and other titles are left out of the groups.
  `read_title(title)` returns None for exactly those, so a caller can list them.
* Identical repeats are merged. One announcement ID with different content, or a malformed row,
  raises ValueError, even when the title would be left out.
* A group does not say which version amends which, that every version was collected, or when a
  document became available or tradable. A candidate rests on titles and times, not on the PDF.
"""
from datetime import datetime, timedelta, timezone
import re
import unicodedata

from .cninfo_index import CODE, ID

CHINA = timezone(timedelta(hours=8))
FIELDS = {"security_code", "announcement_id", "title", "announcement_time_ms", "adjunct_path",
          "revision_hint"}
OTHER = re.compile(r"摘要|英文|english|H股|港股|关于|公告|说明|提示|意见|致歉", re.IGNORECASE)
MARK = r"(?:已?取消|(?:修订|修正|更正|更新|补充)(?:前|后|版|稿|本)?)"
DIGITS = str.maketrans("〇○零一二三四五六七八九", "000123456789")
TIDY = str.maketrans("[]【】〔〕", "()()()", "《》")
# The year may use Chinese numerals. 半年度报告 cannot match.
TITLE = re.compile(r"(.*?)(?<![0-9])([0-9〇○零一二三四五六七八九]{4})(?:年度?)?(?:年度报告|年报)"
                   rf"((?:全文|正文|{MARK})*(?:\(.*\))?(?:全文|正文|{MARK})*)")
COMPANY = re.compile(r"(?:[^():]+:|[^:]*(?:有限|股份|集团)公司:?)?")
MARKED = re.compile(rf"(?:全文|\(全文\)|{MARK}|\({MARK}\))*")


def read_title(title):
    """Return (fiscal year, kind) for a full annual report title, or None."""
    text = "".join(unicodedata.normalize("NFKC", title).translate(TIDY).split())
    found = TITLE.fullmatch(text)
    if found is None or OTHER.search(text):
        return None
    prefix, year, tail = found.groups()
    year = int(year.translate(DIGITS))
    if not 1990 <= year <= 2099:
        return None
    if not COMPANY.fullmatch(prefix) or re.search(MARK, prefix) or not MARKED.fullmatch(tail):
        return year, "unclear"
    return year, "clean" if tail in ("", "全文", "(全文)") else "marked"


def _check(row):
    if not isinstance(row, dict) or row.keys() != FIELDS:
        raise ValueError("Expected rows from cninfo_index.parse")
    if type(row["announcement_time_ms"]) is not int or not all(
            isinstance(row[key], str) for key in FIELDS - {"announcement_time_ms"}):
        raise ValueError("Row has a value of the wrong type")
    if not ID.fullmatch(row["announcement_id"]) or not CODE.fullmatch(row["security_code"]):
        raise ValueError("Row has an invalid announcement ID or security code")


def _candidate(versions):
    """Return (announcement ID or None, reason) for ordered versions."""
    clean = [v for v in versions if v["kind"] == "clean"]
    if any(v["kind"] == "unclear" for v in versions):
        return None, "unclear_title"
    if len(clean) != 1:
        return None, "several_clean_titles" if clean else "no_clean_title"
    if any(v["announcement_time_ms"] <= clean[0]["announcement_time_ms"]
           for v in versions if v is not clean[0]):
        return None, "not_first"
    return clean[0]["announcement_id"], ""


def classify(rows):
    """Return sorted groups as described above, or raise ValueError."""
    known, groups = {}, {}
    for row in rows:
        _check(row)
        fields = {key: value for key, value in row.items() if key != "security_code"}
        number, code = row["announcement_id"], row["security_code"]
        if known.setdefault(number, fields) != fields:
            raise ValueError(f"Conflicting content for announcement {number}")
        found = read_title(row["title"])
        if found is None:
            continue
        year, kind = found
        announced = datetime.fromtimestamp(row["announcement_time_ms"] / 1000, CHINA).year
        if announced <= year:
            kind = "unclear"
        elif kind == "clean" and row["revision_hint"]:
            kind = "marked"
        groups.setdefault((code, year), {})[number] = dict(
            fields, kind=kind, cancelled="取消" in row["title"])
    result = []
    for (code, year), members in sorted(groups.items()):
        versions = sorted(members.values(), key=lambda v: (
            v["announcement_time_ms"], int(v["announcement_id"])))
        chosen, reason = _candidate(versions)
        result.append(dict(security_code=code, fiscal_year=year, versions=versions,
                           original_candidate=chosen, candidate_reason=reason))
    return result
