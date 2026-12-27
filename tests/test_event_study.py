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

    def test_replay_separates_ready_from_elapsed_sessions(self):
        upcoming = audit(HISTORY, PANEL, as_of="2026-01-03T00:00:00Z")
        self.assertEqual(upcoming["coverage"], 0)
        self.assertEqual(upcoming["samples"], [])
        self.assertEqual(upcoming["pending_open"], [["a", 2]])
        self.assertEqual(audit(HISTORY, PANEL, as_of=FIRST)["pending_open"], [])
        self.assertEqual(audit(HISTORY, PANEL, as_of=LATER)["coverage"], 0)
        past = audit(HISTORY, PANEL, as_of="2026-01-05T09:30:01+08:00")
        self.assertEqual(past["coverage"], 0.25)
        self.assertEqual(past["pending_open"], [])
        with self.assertRaises(ValueError):
            compare(
                past,
                [
                    dict(
                        id="a",
                        version=2,
                        sha256="b" * 64,
                        trained=FIRST,
                        forecast="2026-01-04T01:00:00Z",
                        outcome="2026-02-01T00:00:00Z",
                        actual=5,
                        baseline=4,
                        augmented=6,
                    )
                ],
            )

    def test_reject_nonchronological_or_inconsistent_complete_history(self):
        for bad in (
            dict(ROW, evidence=[dict(SOURCE, first_seen="2026-01-01T00:00:00Z")]),
            dict(ROW, evidence=[dict(SOURCE, publication_precision="unknown")]),
            dict(ROW, available=None),
            dict(ROW, version=True),
        ):
            with self.assertRaises(ValueError):
                audit(dict(HISTORY, results=[bad]), PANEL)
        with self.assertRaises(ValueError):
            audit(dict(HISTORY, results=[ROW, dict(ROW, version=2)]), PANEL)
        with self.assertRaises(ValueError):
            audit(HISTORY, dict(PANEL, expected="abcd"))

    def test_proxy_revision_cannot_restore_old_terms_before_one_open(self):
        corrected = dict(
            ROW,
            version=2,
            sha256="b" * 64,
            evidence=[dict(SOURCE, publication_precision="date_end_proxy")],
            effective="2026-01-03T00:00:00Z",
            available="2026-01-03T00:00:00Z",
        )
        history = dict(HISTORY, results=[ROW, corrected])
        report = audit(history, PANEL)
        self.assertEqual(report["samples"], [])
        self.assertEqual(report["proxies"], [["a", 2]])
        self.assertEqual(report["superseded"], [["a", 1]])
        prior = audit(history, PANEL, as_of="2026-01-02T03:00:00Z")
        self.assertEqual(prior["pending_open"], [["a", 1]])
