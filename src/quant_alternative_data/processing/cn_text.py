"""Count R&D, inventory and supplier concentration wording in extracted annual report text.

`features(text)` takes simplified Chinese text and returns a JSON-friendly dict:

    status          "ok", "sparse" or "invalid"
    flags           why the status is not "ok", in fixed order:
                      invalid: not_text, no_chinese, garbled, traditional_chinese
                      sparse:  short_text, low_chinese_share
    chinese_chars   Chinese characters in the text, the denominator
    terms           raw count of each wording below, by group
    counts          sum of `terms` for each group
    per_10000       10000 * counts / chinese_chars, unrounded, or None when invalid

The groups are `rd`, `inventory` and `supplier_concentration`; PATTERNS defines every wording.
Whitespace is ignored, so a term broken across lines still counts. Each stretch of text counts
once: 研究开发支出 is one 研究开发, not also a 开发支出. `terms` and `counts` are None for
not_text.

These are word frequencies, not financial ratios. Headings, tables, negations such as
"不依赖单一供应商" and boilerplate all count, and a zero does not show that a company has no R&D,
inventory or concentration. The thresholds below are uncalibrated choices. The text's source,
completeness and publication time are not checked.
"""
import re
import unicodedata

# Each group name is the wording reported in `terms`.
PATTERNS = {
    # Not 调研发现, 钻研发展 or 科研发明.
    "rd": re.compile(r"(?P<研究开发>研究(?:与|和|及)?开发)|(?P<研发>(?<![调钻科教])研发)"
                     r"|(?P<开发支出>开发支出)"),
    # Not 保存货物 or 留存货币, nor treasury shares (库存股) or cash on hand (库存现金).
    "inventory": re.compile(r"(?P<库存>库存(?!股|现金))|(?P<存货>(?<!库)存货(?![物币]))"),
    "supplier_concentration": re.compile(
        r"(?P<前N名供应商>前(?:[三五十]|3|5|10)(?:名|大|家|位)?供应商)"
        r"|(?P<最大供应商>(?:第一大|最大|单一)(?:的)?供应商)"
        r"|(?P<供应商集中>供应商(?:的)?(?:相对|较为|过于|高度)?集中)"
        r"|(?P<采购集中>采购(?:的)?(?:相对|较为|过于|高度)?集中)"
        r"|(?P<依赖供应商>依赖(?:于)?(?:少数|个别|主要|特定)(?:几家)?供应商)"),
}
CHINESE = re.compile("[\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U0003ffff]")
# Undecodable characters: replacement, private use, controls and unmapped PDF glyphs.
BROKEN = re.compile("[\ufffd\ue000-\uf8ff\ud800-\udfff\x00-\x08\x0e-\x1b\x7f-\x9f]"
                    r"|\(cid:[0-9]+\)|锟斤拷")
TRADITIONAL, SIMPLIFIED = re.compile("[發貨應報產業]"), re.compile("[发货应报产业]")
MIN_CHINESE = 10_000
MIN_SHARE = 0.2
MAX_BROKEN = 0.01


def _count(pattern, text):
    found = dict.fromkeys(pattern.groupindex, 0)
    for match in pattern.finditer(text):
        found[match.lastgroup] += 1
    return found


def features(text):
    """Return the counts, rates and flags described above. Never raises on bad text."""
    if not isinstance(text, str):
        return dict(status="invalid", flags=["not_text"], chinese_chars=0, terms=None,
                    counts=None, per_10000=dict.fromkeys(PATTERNS))
    text = "".join(unicodedata.normalize("NFKC", text).split())
    size = len(CHINESE.findall(text))
    invalid = [name for name, failed in (
        ("no_chinese", size == 0),
        ("garbled", len(BROKEN.findall(text)) > MAX_BROKEN * len(text)),
        ("traditional_chinese",
         len(TRADITIONAL.findall(text)) > len(SIMPLIFIED.findall(text)))) if failed]
    sparse = [name for name, failed in (
        ("short_text", size < MIN_CHINESE),
        ("low_chinese_share", size < MIN_SHARE * len(text))) if failed]
    terms = {name: _count(pattern, text) for name, pattern in PATTERNS.items()}
    counts = {name: sum(found.values()) for name, found in terms.items()}
    return dict(status="invalid" if invalid else "sparse" if sparse else "ok",
                flags=invalid + sparse, chinese_chars=size, terms=terms, counts=counts,
                per_10000={name: None if invalid else 10_000 * count / size
                           for name, count in counts.items()})


if __name__ == "__main__":
    import argparse
    import hashlib
    import json
    from pathlib import Path
    import subprocess
    from ..collection.cn_pdf import verify

    cli = argparse.ArgumentParser(description="Verify a saved CNINFO PDF and count wording.")
    cli.add_argument("pdf", type=Path, nargs="+")
    args = cli.parse_args()
    for path in args.pdf:
        number = path.stem
        if not re.fullmatch("[1-9][0-9]{0,19}", number) or path.name != number + ".PDF":
            cli.error("Expected an archived announcement ID and .PDF extension")
        folder = path.resolve(strict=True).parent
        url = f"https://static.cninfo.com.cn/finalpage/{folder.parent.name}/{path.name}"
        receipt = verify(number, url, folder)
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != receipt["sha256"]:
            cli.error("Source changed after verification")
        body = subprocess.run(["pdftotext", "-enc", "UTF-8", "-", "-"], input=raw,
                              stdout=subprocess.PIPE, timeout=90, check=True).stdout
        print(json.dumps(dict(announcement_id=number, sha256=receipt["sha256"],
                              **features(body.decode("utf-8")))))
