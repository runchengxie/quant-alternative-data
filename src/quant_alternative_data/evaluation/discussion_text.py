"""Offline reference calculation for the dated MD&A cross-check (no OCR or PDF parser)."""
from collections import namedtuple
from hashlib import sha256
from math import isclose
import re

from .layout_batch import MAX_BYTES
from .statement_recovery import layout_file

# Zero-based character offsets into the unmodified text, one-based physical pages.
Title = namedtuple("Title", "page start stop number unit name")
SECTIONS = {
    "管理层讨论与分析": ("discussion", {"公司治理", "公司治理、环境和社会"}),
    "经营情况讨论与分析": ("operations", {"重要事项"}),
}
HEADING = re.compile(r"第([345三四五])([章节])[、.．]?(管理层讨论与分析|经营情况讨论与分析|公司治理(?:、环境和社会)?|重要事项)")
SPACE = re.compile("[ \t\n\r\v\f\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+")
NUMBERS = re.compile("[0-9０-９]+")
# Unicode Script=Han (Unicode 15.0). Excludes ideographic punctuation and iteration marks of other scripts.
HAN = re.compile(
    "[\u2e80-\u2e99\u2e9b-\u2ef3\u2f00-\u2fd5\u3005\u3007\u3021-\u3029\u3038-\u303b"
    "\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufa6d\ufa70-\ufad9"
    "\U00016fe2\U00016fe3\U00016ff0\U00016ff1"
    "\U00020000-\U0002a6df\U0002a700-\U0002b739\U0002b740-\U0002b81d"
    "\U0002b820-\U0002cea1\U0002ceb0-\U0002ebe0\U0002f800-\U0002fa1d"
    "\U00030000-\U0003134a\U00031350-\U000323af]"
)


def titles(text):
    offset = 0
    for page, block in enumerate(text.split("\f"), 1):
        for raw in block.split("\n"):
            if "第" in raw and (heading := HEADING.fullmatch(SPACE.sub("", raw))):
                n, unit, name = heading.groups()
                yield Title(page, offset, offset+len(raw), int(n.translate(str.maketrans("三四五", "345"))),
                            unit, name)
            # One separator, whether a newline or the page break after the final line.
            offset += len(raw) + 1


def ends(start, other):
    return (other is not None and start.unit == other.unit and start.number+1 == other.number
            and other.name in SECTIONS[start.name][1])


def locate(text):
    sequence = list(titles(text))
    possible = []
    for index, start in enumerate(sequence):
        if start.name not in SECTIONS or start.number not in (3, 4):
            continue
        following = sequence[index+1:]
        stop = following[0] if following and ends(start, following[0]) else None
        if stop is None or stop.page != start.page:
            possible.append((start, stop))
    if len(possible) > 1:
        return {"status": "ambiguous"}, None
    if not possible or not possible[0][1]:
        return {"status": "boundary"}, None
    start, stop = possible[0]
    if stop.page-start.page < 2:
        return {"status": "boundary"}, None
    if sum(ends(start, h) for h in sequence if h.page >= stop.page) != 1:
        return {"status": "ambiguous"}, None
    body = SPACE.sub("", text[start.stop:stop.start])
    han = len(HAN.findall(body))
    status = "candidate"
    if not 2_000 <= len(body) <= 500_000:
        status = "length"
    elif han < 500 or "\ufffd" in body:
        status = "sparse"
    info = dict(status=status, kind=SECTIONS[start.name][0], start_page=start.page,
                end_heading_page=stop.page, characters=len(body), han=han)
    return info, body if status == "candidate" else None


def grams(body):
    return {body[i:i+3] for i in range(len(body)-2)}


def measure(a, b):
    shared = len(a.intersection(b))
    union = len(a.union(b))
    if not a or not b:
        raise ValueError("Empty section")
    return shared, union, (union-shared)/union


def parse(folder, row):
    path = layout_file(folder, row)
    if row["status"] != "ok":
        if (row["status"] not in ("timeout", "reader_error", "oversize") or row["pages"] != "0"
                or row["layout_sha256"] or path.exists() or path.is_symlink()):
            raise ValueError("Invalid failure receipt")
        return {"status": row["status"]}, None
    if path.resolve(strict=True) != path or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("Invalid layout file")
    raw = path.read_bytes()
    if (sha256(raw).hexdigest() != row["layout_sha256"] or not raw.endswith(b"\f")
            or raw.count(b"\f") != int(row["pages"])):
        raise ValueError("Changed layout")
    info, body = locate(raw.decode("utf8"))
    if body is None:
        return info, None
    raw_set = grams(body)
    info["trigrams"] = len(raw_set)
    return info, (raw_set, grams(NUMBERS.sub("#", body)))


def status(versions, current, earlier):
    """Only same-code, consecutive years with a single report on each side can pair."""
    code, year = current["code"], int(current["year"])
    if versions[code, year] > 1:
        return "multiple_current"
    if not earlier or earlier["code"] != code or int(earlier["year"]) != year-1:
        return "no_prior_year"
    if versions[code, year-1] > 1:
        return "multiple_prior"
    if current["status"] != "candidate":
        return "current_missing"
    if earlier["status"] != "candidate":
        return "prior_missing"
    if current["kind"] != earlier["kind"]:
        return "different_section"
    return "candidate"


def check(row, expected, fields, index):
    for key in fields:
        value = expected.get(key, "")
        if isinstance(value, float):
            matched = row[key] != "" and isclose(float(row[key]), value, abs_tol=1e-12, rel_tol=0)
        else:
            matched = row[key] == str(value)
        if not matched:
            raise ValueError(f"Disagreement at entry {index}, {key}")
