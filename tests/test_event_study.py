from unittest import TestCase

from src.quant_alternative_data.evaluation.event_study import audit, compare

FIRST = "2026-01-02T09:30:00+08:00"
LATER = "2026-01-05T09:30:00+08:00"
PANEL = dict(
    market="SSE",
    expected=["a", "b", "c", "d"],
    opens=[FIRST, LATER],
    calendar_start="2026-01-01T00:00:00Z",
)
SOURCE = dict(publication_precision="timestamp", published=FIRST, first_seen=FIRST)
ROW = dict(
    id="a",
    version=1,
    issuer="A",
    sha256="a" * 64,
    effective=FIRST,
    available=FIRST,
    disputed_fields=[],
    evidence=[SOURCE],
)
HISTORY = dict(
    schema="company-events.result.v1",
    as_of=None,
    results=[
        ROW,
        dict(
            ROW,
            version=2,
            sha256="b" * 64,
            effective="2026-01-02T02:00:00Z",
            available="2026-01-02T02:00:00Z",
        ),
        dict(ROW, id="b", effective=None, available=None),
        dict(
            ROW, id="c", evidence=[dict(SOURCE, publication_precision="date_end_proxy")]
        ),
    ],
)


class Study(TestCase):
    def test_coverage_and_holdout(self):
        report = audit(HISTORY, PANEL)
        self.assertEqual(report["coverage"], 0.25)
        self.assertEqual(report["revisions"], 1)
        self.assertEqual(report["missing"], ["d"])
        self.assertEqual(report["proxies"], [["c", 1]])
        self.assertEqual(report["missing_times"], [["b", 1]])
        (sample,) = report["samples"]
        self.assertEqual(
            (sample["version"], sample["session"]), (2, "2026-01-05T01:30:00+00:00")
        )
        row = dict(
            id="a",
            version=2,
            sha256="b" * 64,
            trained=FIRST,
            forecast="2026-01-04T01:00:00Z",
            outcome="2026-01-06T00:00:00Z",
            actual=2,
            baseline=0,
            augmented=1,
        )
        self.assertEqual(compare(report, [row])["mae_reduction"], 1)
        with self.assertRaises(ValueError):
            compare(report, [dict(row, forecast=LATER)])
        with self.assertRaises(ValueError):
            audit(dict(HISTORY, results=HISTORY["results"][1:]), PANEL)
