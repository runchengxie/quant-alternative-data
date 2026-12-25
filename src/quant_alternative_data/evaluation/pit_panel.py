"""Select each security's annual report factor as it was known at one cutoff.

`snapshot(rows, cutoff, factor)` returns {security: factor_probe.Signal}, sorted by security.
Each row is a dict with exactly these keys:

    security         security ID text, as used in the universe
    fiscal_year      int, not after the year of publication
    announcement_id  source ID text of the original or revised filing
    published_at     aware datetime of publication
    received_at      aware datetime when this copy was received
    values           dict of rd, inventory and supplier_concentration: finite numbers, or None
                     if unknown. `cn_text.features(...)["per_10000"]` has this shape.

* A row is visible only if both times are strictly before the aware cutoff. Later rows never
  affect the selection, so an original stays in use until its revision is visible.
* The latest visible fiscal year wins, then its latest publication. A late revision of an older
  year does not displace a newer year.
* If the winning time has several rows, they must be copies of one announcement with equal
  values; the earliest receipt counts. Anything else raises ValueError, even if the requested
  factor agrees, because the order of the filings is unknown.
* If the winning row's factor is None, the security is left out. Nothing is filled with zero or
  taken from an earlier filing. Securities with no visible row are also left out, and
  `factor_probe.probe` rejects a panel that does not cover its whole universe.
* `known_at` is the later of publication and receipt. The age of a signal is not limited.

Every row is validated, visible or not, and a malformed one raises ValueError. The timestamps
are taken as supplied: a source that gives only a date must not be passed off as midnight.
"""
from .factor_probe import Signal, _finite
from ..universe.selection import _aware, _text

FACTORS = frozenset(("rd", "inventory", "supplier_concentration"))
FIELDS = frozenset(("security", "fiscal_year", "announcement_id", "published_at", "received_at",
                    "values"))


def _check(row):
    if not isinstance(row, dict) or row.keys() != FIELDS:
        raise ValueError(f"expected exactly these keys: {', '.join(sorted(FIELDS))}")
    if not _text(row["security"]) or not _text(row["announcement_id"]):
        raise ValueError("security and announcement_id must be non-empty text")
    if not _aware(row["published_at"]) or not _aware(row["received_at"]):
        raise ValueError("published_at and received_at must be timezone-aware")
    year = row["fiscal_year"]
    if type(year) is not int or not 1 <= year <= row["published_at"].year:
        raise ValueError("fiscal_year must be an int not after the year of publication")
    values = row["values"]
    if not isinstance(values, dict) or values.keys() != FACTORS:
        raise ValueError(f"values must have exactly these keys: {', '.join(sorted(FACTORS))}")
    if not all(value is None or _finite(value) for value in values.values()):
        raise ValueError("values must be finite numbers or None")


def snapshot(rows, cutoff, factor):
    """Return {security: Signal} for one factor, using only rows visible at the cutoff."""
    if not _aware(cutoff):
        raise ValueError("cutoff must be a timezone-aware datetime")
    if factor not in FACTORS:
        raise ValueError(f"factor must be one of: {', '.join(sorted(FACTORS))}")
    latest, published = {}, {}
    for number, row in enumerate(rows):
        try:
            _check(row)
        except ValueError as error:
            raise ValueError(f"row {number}: {error}") from None
        if max(row["published_at"], row["received_at"]) >= cutoff:
            continue
        name, moment = row["announcement_id"], row["published_at"]
        if published.setdefault(name, moment) != moment:
            raise ValueError(f"row {number}: announcement {name} has two publication times")
        order = row["fiscal_year"], moment
        best = latest.get(row["security"])
        if best is None or order > best[0]:
            latest[row["security"]] = order, [row]
        elif order == best[0]:
            best[1].append(row)

    signals = {}
    for security, (_, tied) in sorted(latest.items()):
        row = min(tied, key=lambda item: item["received_at"])
        if any((other["announcement_id"], other["values"])
               != (row["announcement_id"], row["values"]) for other in tied):
            raise ValueError(f"{security}: ambiguous rows for fiscal year {row['fiscal_year']} "
                             f"published at {row['published_at'].isoformat()}")
        if row["values"][factor] is not None:
            signals[security] = Signal(row["values"][factor],
                                       max(row["published_at"], row["received_at"]))
    return signals


def processed_snapshot(rows, cutoff, factor):
    """Replay completed features. Require a timezone-aware processed_at for every copy.

    Completion cannot precede receipt. Once validated it gives the later bound, so the
    existing publication and tie rules apply without changing the input records.
    """
    def completed():
        for number, row in enumerate(rows):
            if not isinstance(row, dict) or not _aware(row.get("processed_at")):
                raise ValueError(f"row {number}: processed_at must be timezone-aware")
            if not _aware(row.get("received_at")) or row["processed_at"] < row["received_at"]:
                raise ValueError(f"row {number}: processed_at requires an earlier or equal receipt")
            copy = row.copy()
            copy["received_at"] = copy.pop("processed_at")
            yield copy

    return snapshot(completed(), cutoff, factor)
