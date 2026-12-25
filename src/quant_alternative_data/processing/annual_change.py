"""Compare the wording of two consecutive full Chinese annual reports, offline.

`compare(previous, current)` takes the extracted text of each report, earlier year first, and
returns a JSON-friendly dict:

    status                "ok", or "blocked" unless `cn_text.features` rates both texts "ok"
    previous, current     that function's result for each text, without `terms`
    change_per_10000      current minus previous frequency for each wording group, unrounded
    similarity            shared / (shared + added + removed), from 0 to 1
    shared_shingles       distinct shingles found in both texts
    added_shingles        distinct shingles found only in `current`
    removed_shingles      distinct shingles found only in `previous`

The last five are None when blocked. `previous` and `current` then show the reason, and may still
hold frequencies of a sparse text. No text from either report is returned.

A shingle is SHINGLE consecutive Chinese characters. Spacing, punctuation, Latin letters and
digits are removed first, so layout and changed figures do not count, and a shingle can span
sentences or table cells. Repeats and moved passages are mostly invisible: only distinct shingles
are compared. Time and memory grow linearly with text length.

These describe wording, not business or financial change, and say nothing about tradability.
Whether the texts are the same company's full reports for consecutive years is not checked. Two
copies of one report give similarity 1.
"""
import unicodedata

from .cn_text import CHINESE, features

SHINGLE = 5


def _shingles(text):
    text = "".join(CHINESE.findall(unicodedata.normalize("NFKC", text)))
    return {text[i:i + SHINGLE] for i in range(len(text) - SHINGLE + 1)}


def compare(previous, current):
    """Return the comparison described above. Poor or non-text input gives "blocked"."""
    before, after = features(previous), features(current)
    ok = before["status"] == after["status"] == "ok"
    result = dict(
        status="ok" if ok else "blocked",
        previous={key: value for key, value in before.items() if key != "terms"},
        current={key: value for key, value in after.items() if key != "terms"},
        change_per_10000=None, similarity=None, shared_shingles=None, added_shingles=None,
        removed_shingles=None)
    if ok:
        old, new = _shingles(previous), _shingles(current)
        shared = len(old & new)
        result.update(
            change_per_10000={name: rate - before["per_10000"][name]
                              for name, rate in after["per_10000"].items()},
            similarity=shared / (len(old) + len(new) - shared), shared_shingles=shared,
            added_shingles=len(new) - shared, removed_shingles=len(old) - shared)
    return result
