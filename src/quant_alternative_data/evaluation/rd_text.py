"""Cross-check archived R&D text against Java and the frozen development reader."""

import re
from hashlib import sha256

from ..research.cn_rd.audit_filings import flags
from ..research.cn_rd.review_headers import candidate_page
from . import revenue_rows
from .revenue_pairs import read_page_data

HEADER = "主要研发项目名称项目目的项目进展"
OUTLOOK = re.compile(r"项目名称(?=([\s\S]{0,120}))")
FIELDS = ("characters", "investment", "expense", "progress", "heading_page", "nearby_page", "outlook_page")


def outlook(block):
    for match in OUTLOOK.finditer(block):
        words = match[1]
        if "技术水平" in words and "具体应用前景" in words and ("阶段性成果" in words or "进展" in words):
            return True
    return False


def locate(pages):
    text = "\f".join(pages)
    blocks = ["".join(page.split()) for page in pages]
    compact = "".join(blocks)
    original = flags(text)
    heading = 0
    if original["heading"]:
        # The literal rule can join adjacent pages. Record the page of its first character.
        start = compact.index(HEADER)
        for heading, block in enumerate(blocks, 1):
            start -= len(block)
            if start < 0:
                break
    return {
        "characters": len(compact),
        "investment": int(original["investment"]),
        "expense": int("研发费用" in compact),
        "progress": int(original["progress"]),
        "heading_page": heading,
        "nearby_page": candidate_page(text) or 0,
        "outlook_page": next((i for i, s in enumerate(blocks, 1) if outlook(s)), 0),
    }


def registration(pages, code, valid):
    details = revenue_rows.profile(pages, code, valid)
    evidence = details["evidence"]
    if (
        not details["code_seen"]
        or "unverified_registration" in evidence
        or any(ticker != code for ticker in evidence.get("ticker", {}))
    ):
        return None
    number = revenue_rows.unique(details, "registration")
    # The private panel needs an equality check, not the actual registration number.
    return sha256(number.encode("ascii")).hexdigest() if number else None


def compare(doc, pages, alternate, valid):
    result = locate(pages)
    expected = {"sha256": doc["sha256"], "layout_sha256": doc["layout_sha256"]} | {
        k: str(result[k]) for k in FIELDS
    }
    if alternate != expected:
        raise ValueError("The two R&D readers disagree")
    if result["characters"] == 0:
        return dict(doc, status="blank")
    return dict(doc, **result, registration=registration(pages, doc["code"], valid))


def scan(docs, source, folder, readings, valid, stop):
    if folder.resolve(strict=True) != folder:
        raise ValueError("Use a canonical layout directory")
    for key, doc in docs.items():
        if doc.get("source") != source:
            continue
        if stop.exists():
            raise InterruptedError("R&D archive check stopped")
        if doc["status"] != "ok":
            if (folder / (key + ".txt")).exists():
                raise ValueError("Unexpected layout for failed receipt")
            yield doc
        else:
            pages = read_page_data(folder, doc)
            yield compare(doc, pages, readings.pop(key, None), valid)
    if readings:
        raise ValueError("Unmatched Java readings")
