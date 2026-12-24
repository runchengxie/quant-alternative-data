"""Load public leads for the three Inovance development projects. None belongs to the holdout."""
import csv
from datetime import date
from pathlib import Path

from ...commercial import Evidence

LEADS = Path(__file__).resolve().parents[4] / "cn1_holdout/development/inovance_leads.csv"


def inovance_leads(path=LEADS):
    with path.open(encoding="utf-8", newline="") as stream:
        return tuple(Evidence(**row | {
            "revision": int(row["revision"]),
            "project": None,
            "public_date": date.fromisoformat(row["public_date"]),
            "first_seen": date.fromisoformat(row["first_seen"]),
            "reviewer": row["reviewer"] or None,
            "counterevidence": row["counterevidence"] or None,
        }) for row in csv.DictReader(stream))
