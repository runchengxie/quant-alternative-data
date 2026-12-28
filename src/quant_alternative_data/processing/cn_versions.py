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

from .cninfo_index import CODE, ID, parse

CHINA = timezone(timedelta(hours=8))
FIELDS = {"security_code", "announcement_id", "title", "announcement_time_ms", "adjunct_path",
          "revision_hint"}
OTHER = re.compile(r"摘要|英文|english|H股|港股(?!份有限公司)|关于|公告|说明|提示|意见|致歉", re.IGNORECASE)
MARK = r"(?:已?取消|(?:修订|修正|更正|更新|补充)(?:前|后|版|稿|本)?)"
DIGITS = str.maketrans("〇○零一二三四五六七八九", "000123456789")
TIDY = str.maketrans("[]【】〔〕", "()()()", "《》")
# The year may use Chinese numerals. 半年度报告 cannot match.
TITLE = re.compile(r"(.*?)(?<![0-9])([0-9〇○零一二三四五六七八九]{4})(?:年度?)?(?:年度报告|年报)"
                   rf"((?:全文|正文|{MARK})*(?:\(.*\))?(?:全文|正文|{MARK})*)")
COMPANY = re.compile(r"(?:[^():]+:|[^:]*(?:有限|股份|集团)公司:?)?")
MARKED = re.compile(rf"(?:全文|\(全文\)|{MARK}|\({MARK}\))*")


def _normalize(title):
    return "".join(unicodedata.normalize("NFKC", title).translate(TIDY).split())


def read_title(title):
    """Return (fiscal year, kind) for a full annual report title, or None."""
    text = _normalize(title)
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
    return _classify(rows, {})


def _page_rows(pages):
    rows, metadata = [], {}
    for page in pages:
        rows.extend(parse(page))
        for item in page["announcements"] or []:
            number = str(item["announcementId"])
            name, org = item.get("secName"), item.get("orgId")
            # A single short name cannot identify members of a multi-security record.
            if "," in item["secCode"] or not isinstance(name, str):
                name = None
            if not isinstance(org, str) or not org.strip():
                org = None
            for code in item["secCode"].split(","):
                key = code, number
                previous = metadata.setdefault(key, (name, org))
                metadata[key] = (name if name == previous[0] else None,
                                 org if org == previous[1] else None)
    return rows, metadata


def title_hint(title, short_name=None):
    """Find a possible filing year for review only. Never grant a clean title here."""
    s = "".join(unicodedata.normalize("NFKC", title).split())
    if isinstance(short_name, str):
        name = "".join(unicodedata.normalize("NFKC", short_name).split())
        # A verified issuer prefix such as 空港股份 contains the string 港股.
        # An actual market label after the prefix still excludes the document.
        if len(name) > 3 and name.endswith("港股份"):
            s = s.removeprefix(name)
    report = re.search(r"年度报告|年报", s)
    if "半年" in s or not report:
        return None, "other"
    # An update date after the title does not move the report to another fiscal year.
    prefix = s[:report.start()].translate(DIGITS)
    years = re.findall(r"(?<![0-9])20[0-9]{2}(?![0-9])", prefix)
    if not years and re.search(r"[0-9]{5,}年?$", prefix):
        return None, "other"
    year = int(years[-1]) if years else None
    if "摘要" in s:
        return year, "summary" if year else "other"
    if OTHER.search(s):
        return None, "other"
    return year, "year" if year else "undated"


def _page_title(title, code, name):
    result = _strict_page_title(title, code, name)
    if result is not None:
        return result
    # Filenames with a time or edition suffix can conceal a competing full report.
    # Retain the row for comparison. A loose match can only block a selection.
    year, role = title_hint(title, name)
    return (year, "unclear") if role == "year" else None


def _strict_page_title(title, code, name):
    """Accept only literal source prefixes and a narrow filename-style report suffix."""
    found = read_title(title)
    text = _normalize(title)
    name = _normalize(name) if name else ""
    if found and found[1] == "clean" and ":" in text:
        prefix = text.split(":", 1)[0]
        if prefix != name and not prefix.endswith(("有限公司", "股份公司", "集团公司")):
            return found[0], "unclear"
    if len(name) < 2 or OTHER.search(text) or re.search(MARK, name):
        return found
    for prefix in (code + "_" + name + "_", code + "_", name + "_", name + "-", name):
        if text.startswith(prefix):
            tail = text[len(prefix):]
            tail = re.sub(r"^([0-9]{4}年)_年度报告", r"\1年度报告", tail)
            if re.match(r"^[0-9]{4}(?:年年度报告|年度报告|年年报|年报)", tail):
                return read_title(tail) or found
    return found


def classify_pages(pages):
    """Classify saved pages with same-record security names. Preserve all source titles."""
    return _classify(*_page_rows(pages))


def review_codes(pages, code, org_id, year):
    """Compare a single query to its full reports for one year. Never reassign IDs."""
    rows, metadata = _page_rows(pages)
    groups = [g for g in _classify(rows, metadata) if g["fiscal_year"] == year]
    codes = [g["security_code"] for g in groups]
    if not codes:
        return "no_match", codes
    if not org_id or any(metadata[g["security_code"], v["announcement_id"]][1] != org_id
                         for g in groups for v in g["versions"]):
        return "check_org", codes
    if len(codes) > 1:
        return "multiple_codes", codes
    return ("exact" if codes == [code] else "other_code"), codes


def _classify(rows, metadata):
    known, groups = {}, {}
    for row in rows:
        _check(row)
        fields = {key: value for key, value in row.items() if key != "security_code"}
        number, code = row["announcement_id"], row["security_code"]
        if known.setdefault(number, fields) != fields:
            raise ValueError(f"Conflicting content for announcement {number}")
        if metadata:
            found = _page_title(row["title"], code, metadata[code, number][0])
        else:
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
