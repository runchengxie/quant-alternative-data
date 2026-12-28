from hashlib import sha256
import json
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
SOURCE = dict(publication_precision="timestamp", published=FIRST, first_seen=FIRST, source_sha256=None)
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

def export(rows):
    heads = {r["id"]: r["version"] for r in rows}
    data = json.dumps(rows, separators=(",", ":"), sort_keys=True).encode()
    return dict(
        schema="company-events.history.v1",
        scope="all_versions",
        as_of=None,
        manifest=dict(
            heads=[[k, v] for k, v in sorted(heads.items())],
            row_count=len(rows),
            sha256=sha256(data).hexdigest(),
        ),
        results=rows,
    )


HISTORY = export(
    [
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
        with self.assertRaisesRegex(ValueError, "lock"):
            compare(report, [row])
        report = audit(HISTORY, PANEL, lock=report["input_lock"])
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
        past = audit(HISTORY, PANEL, as_of="2026-01-05T09:30:01+08:00",
                     lock=upcoming["input_lock"])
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
                audit(export([bad]), PANEL)
        with self.assertRaises(ValueError):
            audit(export([ROW, dict(ROW, version=2)]), PANEL)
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
        history = export([ROW, corrected])
        report = audit(history, PANEL)
        self.assertEqual(report["samples"], [])
        self.assertEqual(report["proxies"], [["a", 2]])
        self.assertEqual(report["superseded"], [["a", 1]])
        prior = audit(history, PANEL, as_of="2026-01-02T03:00:00Z")
        self.assertEqual(prior["pending_open"], [["a", 1]])

    def test_queries_cannot_certify_a_missing_final_correction(self):
        partial = dict(schema="company-events.result.v1", as_of=None, results=[ROW])
        for query in (partial, dict(partial, results=HISTORY["results"])):
            with self.assertRaisesRegex(ValueError, "--export-history"):
                audit(query, PANEL)
        preview = audit(partial, PANEL, legacy_history=True)
        self.assertEqual(preview["schema"], "event-study.legacy.v1")
        self.assertIsNone(preview["history_sha256"])
        self.assertNotIn("samples", preview)
        self.assertEqual(preview["legacy_samples"][0]["version"], 1)
        with self.assertRaises(ValueError):
            compare(preview, [])
        for invalid in (dict(partial, as_of=LATER), HISTORY):
            with self.assertRaises(ValueError):
                audit(invalid, PANEL, legacy_history=True)

    def test_integrity_covers_the_entire_store_before_panel_selection(self):
        rows = HISTORY["results"]
        manifest = HISTORY["manifest"]
        report = audit(HISTORY, PANEL)
        self.assertEqual(report["history_sha256"], manifest["sha256"])
        truncated = export([ROW] + rows[2:])
        truncated["manifest"]["heads"] = manifest["heads"]
        for bad in (
            dict(HISTORY, as_of=FIRST), dict(HISTORY, scope="filtered"),
            dict(HISTORY, query="old"), dict(HISTORY, manifest=None),
            dict(HISTORY, manifest=dict(manifest, row_count=3)),
            dict(HISTORY, manifest=dict(manifest, heads=[["a", 2]])),
            dict(HISTORY, manifest=dict(manifest, sha256="a" * 64)),
            dict(HISTORY, results=[ROW] + rows[2:]),
            dict(HISTORY, results=[dict(ROW, disputed_fields=["kind"])] + rows[1:]),
            truncated, export([ROW, ROW]), export([rows[1]]), export([rows[2], ROW]),
            export([ROW, dict(ROW, id="outside", version=2)]),
            export([ROW, dict(ROW, id="outside", available=None)]),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                audit(bad, PANEL)
        # Extra valid claims are verified but stay outside every panel count.
        extra = export(rows + [dict(ROW, id="outside", effective=None, available=None)])
        enlarged = audit(extra, PANEL)
        self.assertNotEqual(enlarged.pop("input_lock"), report.pop("input_lock"))
        self.assertEqual(enlarged, dict(report, history_sha256=extra["manifest"]["sha256"]))

    def test_fixed_history_alone_does_not_fix_coverage_or_session(self):
        panel = dict(PANEL, history_sha256=HISTORY["manifest"]["sha256"])
        report = audit(HISTORY, panel)
        subset = dict(panel, expected=["a"])
        shifted = dict(panel, opens=[FIRST, "2026-01-06T09:30:00+08:00"])
        self.assertEqual((report["coverage"], audit(HISTORY, subset)["coverage"]), (0.25, 1))
        self.assertNotEqual(report["samples"], audit(HISTORY, shifted)["samples"])
        self.assertFalse(report["lock_verified"])
        lock = report["input_lock"]
        for change in (subset, shifted, dict(panel, market="other"),
                       dict(panel, expected=["a", "b", "c", "e"]),
                       dict(panel, calendar_start="2025-12-31T00:00:00Z"),
                       dict(panel, opens=[LATER])):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, "lock"):
                audit(HISTORY, change, lock=lock)
        with self.assertRaisesRegex(ValueError, "lock"):
            audit(export([ROW]), PANEL, lock=lock)
        for altered in ({}, dict(lock, expected_count=4.0), dict(lock, other=True)):
            with self.assertRaisesRegex(ValueError, "lock"):
                audit(HISTORY, PANEL, lock=altered)

    def test_lock_compares_instants_and_sets_but_does_not_freeze_the_query_time(self):
        lock = audit(HISTORY, PANEL)["input_lock"]
        equivalent = dict(PANEL, expected=["d", "c", "b", "a"],
                          calendar_start="2026-01-01T08:00:00+08:00",
                          opens=["2026-01-02T01:30:00Z", "2026-01-05T01:30:00Z"])
        early = audit(HISTORY, equivalent, as_of=LATER, lock=lock)
        self.assertTrue(early["lock_verified"])
        self.assertEqual(early["samples"], [])
        self.assertEqual(audit(HISTORY, PANEL, lock=lock)["coverage"], 0.25)
        self.assertNotIn('"a"', json.dumps(lock))
        for change in (
            dict(market=["SSE"]), dict(market=" "), dict(expected=["a "]),
            dict(opens={FIRST: 1}), dict(opens=[LATER, FIRST]),
            dict(opens=["2026-01-02T01:30:00.0000009Z", LATER]),
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit(HISTORY, dict(PANEL, **change))
        with self.assertRaises(ValueError):
            audit(dict(schema="company-events.result.v1", as_of=None, results=[ROW]),
                  PANEL, legacy_history=True, lock=lock)

    def test_frozen_panel_rejects_an_older_valid_store_and_unverified_history(self):
        panel = dict(PANEL, history_sha256=HISTORY["manifest"]["sha256"])
        self.assertEqual(audit(HISTORY, panel), audit(HISTORY, PANEL))
        with self.assertRaises(ValueError):
            audit(export([ROW]), panel)
        with self.assertRaises(ValueError):
            audit(dict(schema="company-events.result.v1", as_of=None, results=[ROW]),
                  panel, legacy_history=True)

    def test_projection_fields_are_checked_even_with_a_matching_digest(self):
        for change in (
            {"id": "with spaces"}, {"issuer": ""}, {"sha256": "not-a-hash"},
            {"disputed_fields": ["fiction"]}, {"disputed_fields": ["kind", "kind"]},
            {"note": "private"}, {"evidence": []}, {"evidence": [dict(SOURCE, quote="private")]},
            {"evidence": [dict(SOURCE, source_sha256="bad")]},
            {"evidence": [dict(SOURCE, published=None)], "available": None},
            {"evidence": [dict(SOURCE, first_seen="unknown", published=None,
                               publication_precision="unknown")],
             "available": None},
            {"effective": "2026-01-02T09:30:00.0009+08:00"},
            {"effective": "2026-01-02T09:30:00"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                audit(export([dict(ROW, **change)]), PANEL)

    def test_unknown_publication_and_missing_observation_remain_distinct_from_absence(self):
        unknown = dict(SOURCE, published=None, publication_precision="unknown")
        rows = [
            dict(ROW, available=None, evidence=[unknown]),
            dict(ROW, id="b", available=None, evidence=[dict(SOURCE, first_seen=None)]),
        ]
        report = audit(export(rows), PANEL)
        self.assertEqual(report["missing"], ["c", "d"])
        self.assertEqual(report["missing_times"], [["a", 1], ["b", 1]])
        self.assertEqual(report["samples"], [])
