"""Resolve repository inputs independently of module depth or working directory."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts"
INVENTORY = ARTIFACTS / "studies" / "inventory.csv"
INVENTORY_RESULTS = ARTIFACTS / "studies" / "inventory-results.csv"
INVENTORY_NOTES = ARTIFACTS / "studies" / "inventory-notes.csv"
ADVANTEST_ORDERS = ARTIFACTS / "studies" / "advantest-orders.csv"
INVENTORY_CHANGES = ARTIFACTS / "studies" / "inventory-changes.csv"
CASH_FINGERPRINTS = ARTIFACTS / "studies" / "cash-fingerprints.json"
ANNUAL_BACKFILL = ARTIFACTS / "studies" / "annual-backfill.json"
RD_COVERAGE = ARTIFACTS / "studies" / "rd-coverage.json"
RD_PAGES = ARTIFACTS / "studies" / "rd-pages.json"
REVENUE_PAIRS = ARTIFACTS / "studies" / "revenue-pairs.json"
REVENUE_CONTINUATIONS = ARTIFACTS / "studies" / "revenue-continuations.json"
REVENUE_PERIODS = ARTIFACTS / "studies" / "revenue-periods.json"
GROSS_PROFIT = ARTIFACTS / "studies" / "gross-profit.json"
SEC_CASH_FINGERPRINTS = ARTIFACTS / "studies" / "sec-cash-fingerprints.json"
SEC_JOINT = ARTIFACTS / "studies" / "sec-joint.json"
KOREA_CASH = ARTIFACTS / "studies" / "korea-cash.json"
KOREA_ANNUAL = ARTIFACTS / "studies" / "korea-annual.json"
PROFIT_RANKS = ARTIFACTS / "studies" / "profit-ranks.json"
PROFIT_PAIRS = ARTIFACTS / "studies" / "profit-pairs.json"
PROFIT_SPREADS = ARTIFACTS / "studies" / "profit-spreads.json"
US_PAIR_GAPS = ARTIFACTS / "studies" / "us-pair-gaps.json"
JAPAN_LEDGER = ARTIFACTS / "studies" / "japan-ledger.json"
JAPAN_REVIEWS = ARTIFACTS / "studies" / "japan-reviews.json"
CASH_ACCOUNTS = ARTIFACTS / "studies" / "cash-accounts.csv"
RD_ANNUAL = ARTIFACTS / "studies" / "rd-annual.csv"
RD_DISCLOSURES = ARTIFACTS / "studies" / "rd-disclosures.csv"
RD_SELECTION = ARTIFACTS / "studies" / "rd-selection.json"
DELISTING_TERMS = ARTIFACTS / "studies" / "delisting-terms.csv"
LISTING_SUSPENSIONS = ARTIFACTS / "studies" / "listing-suspensions.csv"
LATE_INDEX = ARTIFACTS / "studies" / "cn-late-index.csv"
DEVELOPMENT_INDEX = ARTIFACTS / "studies/filings.csv"

_LEGACY_EXAMPLES = {
    Path("examples/disclosures.csv"),
    Path("x1/public.json"),
    Path("x1/synthetic.json"),
    Path("x1/hynix-unreviewed.json"),
}


def example_path(path):
    """Accept old sample arguments at the checkout root without shadowing user files."""
    if path in _LEGACY_EXAMPLES and Path.cwd() == ROOT and not path.exists():
        return ARTIFACTS / path
    return path
