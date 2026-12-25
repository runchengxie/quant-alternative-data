from datetime import date, datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from src.quant_alternative_data.research.cn_rd.cn1 import inovance_reports
from src.quant_alternative_data.research.cn_rd.evidence import inovance_leads
from src.quant_alternative_data.research.cn_rd.holdout import (
    FROZEN_PATHS, MANIFEST_FIELDS, PROTOCOL, REVIEW_FIELDS, blank_form, development_filings, digest, draw,
    form_errors, frozen_sample, load_protocol, manifest_errors, read_csv, review_differences, review_status,
    review_targets, write_csv)
from src.quant_alternative_data.research.cn_rd.commercial import CLAIMS, commercial_snapshot


class FrozenProtocolTests(unittest.TestCase):
    def test_protocol_hash_survives_windows_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "protocol.json"
            path.write_bytes(b"a\nb\n")
            expected = digest(path)
            path.write_bytes(b"a\r\nb\r\n")
            self.assertEqual(digest(path), expected)
            path.write_bytes(b"a\r\nc\r\n")
            self.assertNotEqual(digest(path), expected)

    def test_draw_is_reproducible_and_disjoint(self):
        protocol = load_protocol()
        sample = frozen_sample(protocol)
        self.assertEqual(sample, ["000777", "001696", "300772", "002686", "300509",
                                  "300669", "000903", "300193", "301273", "001225"])
        development = {row["code"] for row in development_filings()}
        self.assertEqual(len(development), 20)
        self.assertFalse(set(sample) & (development | set(protocol["exposed_issuers"])))

    def test_draw_ignores_input_order_and_exclusions(self):
        protocol = load_protocol() | {"issuer_count": 2}
        universe = [{"code": code, "name": "", "industry_code": industry} for code, industry in [
            ("300124", "34"), ("688160", "34"), ("600001", "34"), ("000001", "66"),
            ("300901", "34"), ("300902", "34")]]
        self.assertEqual(set(draw(protocol, universe)), {"300901", "300902"})
        self.assertEqual(draw(protocol, universe), draw(protocol, universe[::-1]))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            draw(protocol, universe + universe[-1:])
        with self.assertRaisesRegex(ValueError, "Too few"):
            draw(protocol, universe[:-1])

    def test_altered_protocol_is_rejected(self):
        protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        for change, message in [
            ({"development_issuers": protocol["development_issuers"][1:]}, "20 development"),
            ({"development_issuers": protocol["development_issuers"][1:] + ["999999"]},
             "20 development"),
            ({"fiscal_years": [2022, 2024, 2025]}, "consecutive"),
            ({"frozen_files": {"audit_filings.py": "0" * 64}}, "Changed"),
        ]:
            with self.subTest(change=change), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "protocol.json"
                path.write_text(json.dumps(protocol | change), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    load_protocol(path)

    def test_frozen_inputs_cannot_be_changed_or_omitted(self):
        with tempfile.TemporaryDirectory() as folder:
            changed = Path(folder) / "modified"
            changed.write_text("modified", encoding="utf-8")
            for name in FROZEN_PATHS.copy():
                with self.subTest(name=name), patch.dict(FROZEN_PATHS, {name: changed}):
                    with self.assertRaisesRegex(ValueError, "Changed"):
                        load_protocol()
            data = json.loads(PROTOCOL.read_text(encoding="utf-8"))
            del data["frozen_files"]["review_headers.py"]
            changed.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Changed"):
                load_protocol(changed)

    def test_published_template_has_no_rows(self):
        self.assertEqual(read_csv(PROTOCOL.with_name("manifest_template.csv"), MANIFEST_FIELDS), [])


class SyntheticCase(unittest.TestCase):
    """Issuers, filings, hashes, times, reviewers and labels below are fictional."""

    now = datetime(2030, 1, 1, tzinfo=timezone.utc)

    def setUp(self):
        self.protocol = load_protocol()
        self.sample = ["SYN001", "SYN002"]
        self.rows = []
        for i, code in enumerate(self.sample):
            for year in self.protocol["fiscal_years"]:
                number = len(self.rows) + 1
                day = f"{year + 1}-04-0{i + 1}"
                self.rows.append(dict(zip(MANIFEST_FIELDS, [
                    code, str(year), "present", "1",
                    f"https://static.cninfo.com.cn/finalpage/{day}/{number}.PDF",
                    f"{number:064x}", day, "2029-01-01T09:00:00+08:00", "",
                    "synthetic fixture", "synthetic-protocol"])))

    def errors(self, rows=None):
        return manifest_errors(self.rows if rows is None else rows, self.protocol,
                               self.sample, "synthetic-protocol", self.now)


class SyntheticManifestTests(SyntheticCase):
    def missing(self, **changes):
        return self.rows[0] | {"status": "missing", "revision": "", "url": "", "sha256": "",
                               "public_date": "", "missing_reason": "not_found"} | changes

    def test_complete_and_missing_reports(self):
        self.assertEqual(self.errors(), [])
        self.rows[0] = self.missing()
        self.assertEqual(self.errors(), [])
        self.assertEqual(len(review_targets(self.rows, self.protocol)), 5)

    def test_invalid_rows(self):
        filing = development_filings()[0]
        for changes, message in [
            ({"code": "300124"}, "development or exposed"),
            ({"code": "688160"}, "development or exposed"),
            ({"code": "SYN999"}, "not in the frozen draw"),
            ({"year": "2021"}, "outside the frozen"),
            ({"status": ""}, "present or missing"),
            ({"revision": "0"}, "positive integer"),
            ({"revision": "2"}, "from 1 without gaps"),
            ({"sha256": "ABC"}, "64 lowercase"),
            ({"sha256": filing["sha256"]}, "sha256 belongs to a development"),
            ({"url": filing["url"]}, "url belongs to a development"),
            ({"url": "https://example.com/1.PDF"}, "CNINFO"),
            ({"public_date": "2024-04-02"}, "differs from the date"),
            ({"public_date": "2024-02-30"}, "YYYY-MM-DD"),
            ({"public_date": "2023-04-01"}, "precedes the end"),
            ({"observed_at": ""}, "with a zone"),
            ({"observed_at": "2029-01-01T09:00:00"}, "with a zone"),
            ({"observed_at": "2031-01-01T09:00:00+08:00"}, "future"),
            ({"observed_at": "2024-03-31T15:59:59+00:00"}, "precedes public_date"),
            ({"provenance": ""}, "provenance"),
            ({"provenance": " "}, "whitespace"),
            ({"protocol_sha256": "other"}, "protocol_sha256"),
            ({"missing_reason": "unknown"}, "present report"),
        ]:
            with self.subTest(changes=changes):
                rows = [self.rows[0] | changes] + self.rows[1:]
                self.assertIn(message, "\n".join(self.errors(rows)))
        for changes in ({"missing_reason": ""}, {"missing_reason": "other"},
                        {"url": self.rows[0]["url"]}):
            with self.subTest(changes=changes):
                self.assertTrue(self.errors([self.missing(**changes)] + self.rows[1:]))

    def test_publication_day_uses_china_time(self):
        self.rows[0]["observed_at"] = "2024-03-31T16:00:00+00:00"
        self.assertEqual(self.errors(), [])

    def test_absent_slots_and_duplicates(self):
        self.assertIn("SYN001 2023: no row", "\n".join(self.errors(self.rows[1:])))
        self.assertEqual(len(self.errors([])), 6)
        text = "\n".join(self.errors(self.rows + self.rows[:1]))
        for message in ("duplicate url", "duplicate sha256", "gaps or duplicates"):
            self.assertIn(message, text)
        self.assertIn("more than one row",
                      "\n".join(self.errors(self.rows + [self.missing()])))

    def test_corrections_keep_the_original_for_review(self):
        def correction(day):
            return self.rows[0] | {
                "revision": "2", "sha256": "f" * 64, "public_date": day,
                "url": f"https://static.cninfo.com.cn/finalpage/{day}/99.PDF"}
        rows = self.rows + [correction("2024-06-01")]
        self.assertEqual(self.errors(rows), [])
        self.assertEqual(review_targets(rows, self.protocol),
                         review_targets(self.rows, self.protocol))
        self.assertIn("earlier public_date",
                      "\n".join(self.errors(self.rows + [correction("2024-03-01")])))


class SyntheticReviewTests(SyntheticCase):
    def setUp(self):
        super().setUp()
        self.targets = review_targets(self.rows, self.protocol)

    def completed(self, slot, reviewer):
        return [row | {"reviewer": reviewer, "reviewed_at": "2029-02-01T09:00:00+08:00",
                       "table_found": "yes", "project_name": "Synthetic project",
                       "item": "1", "page": "2", "stage": "validation",
                       "delivery_evidence": "no", "continuity": "unknown",
                       "note": "No comparison in this fixture"}
                for row in blank_form(self.targets, slot)]

    def test_blank_forms_are_blinded_and_pending(self):
        forms = [blank_form(self.targets, slot) for slot in "AB"]
        self.assertNotEqual(*[[row["sample_id"] for row in form] for form in forms])
        for form in forms:
            for row in form:
                self.assertEqual(list(row), REVIEW_FIELDS)
                self.assertEqual({key for key, value in row.items() if value},
                                 {"sample_id", "sha256"})
        result = review_status(*forms, self.targets, self.now)
        self.assertEqual((result["state"], result["pending_rows"], result["errors"]),
                         ("pending_review", 12, []))
        self.assertEqual(review_status([], [], {}, self.now)["state"], "pending_review")

    def test_forms_survive_a_round_trip_and_are_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "form.csv"
            form = blank_form(self.targets, "A")
            write_csv(path, REVIEW_FIELDS, form)
            self.assertEqual(read_csv(path, REVIEW_FIELDS), form)
            with self.assertRaises(FileExistsError):
                write_csv(path, REVIEW_FIELDS, form)
            extra = Path(folder) / "extra.csv"
            write_csv(extra, REVIEW_FIELDS + ["future_return"], [])
            with self.assertRaisesRegex(ValueError, "expected columns"):
                read_csv(extra, REVIEW_FIELDS)

    def test_completion_does_not_claim_independence(self):
        first, second = self.completed("A", "Reviewer X"), self.completed("B", "Reviewer Y")
        result = review_status(first, second, self.targets, self.now)
        self.assertEqual((result["state"], result["independence"], result["errors"]),
                         ("complete_not_adjudicated", "not_verified", []))
        same = review_status(first, self.completed("B", "reviewer x "), self.targets, self.now)
        self.assertEqual(same["state"], "invalid")

    def test_comparison_requires_two_completed_distinct_forms(self):
        a = self.completed("A", "A")
        for b in (blank_form(self.targets, "B"), self.completed("B", "a")):
            self.assertIsNone(review_differences(a, b, self.targets, self.now)["comparison"])

    def test_comparison_by_project_not_order(self):
        a, b = [self.completed(slot, slot) for slot in "AB"]
        b.reverse()
        result = review_differences(a, b, self.targets, self.now)
        self.assertEqual(result["state"], "complete_not_adjudicated")
        self.assertEqual(result["comparison"], {"matched_projects": 6, "both_report_no_table": 0, "queue": []})
        b[0].update(stage="award", delivery_evidence="yes", delivery_page="3")
        b[1].update(project_name="Renamed")
        report = review_differences(a, b, self.targets, self.now)["comparison"]
        self.assertEqual(report["matched_projects"], 5)
        queue = report["queue"]
        self.assertEqual(len(queue), 3)
        labels, = [q for q in queue if q["reason"] == "labels"]
        self.assertEqual(labels["row_b"], 2)
        self.assertEqual(labels["fields"], ["stage", "delivery_evidence", "delivery_page"])
        self.assertCountEqual([q["row_b"] for q in queue if q["reason"] == "unmatched_project"],
                              [None, 3])
        self.assertNotIn("Renamed", json.dumps(report))

    def test_no_table_is_not_a_project_match(self):
        a, b = [self.completed(slot, slot) for slot in "AB"]
        for row in a + b:
            row.update(table_found="no", project_name="", item="", page="", stage="",
                       delivery_evidence="", continuity="", note="No table")
        result = review_differences(a, b, self.targets, self.now)["comparison"]
        self.assertEqual(result, {"matched_projects": 0, "both_report_no_table": 6, "queue": []})
        b[0]["note"] = "Unclear layout"
        queue = review_differences(a, b, self.targets, self.now)["comparison"]["queue"]
        self.assertEqual(queue, [{"sample_id": b[0]["sample_id"], "reason": "absence_notes"}])

    def test_table_uncertainty_precedes_row_matching(self):
        a, b = [self.completed(slot, slot) for slot in "AB"]
        missing = dict(table_found="unknown", project_name="", item="", page="", stage="",
                       delivery_evidence="", continuity="", note="Unreadable")
        a[0].update(missing)
        result = review_differences(a, b, self.targets, self.now)["comparison"]
        self.assertEqual(result["queue"], [{"sample_id": a[0]["sample_id"], "reason": "table_found"}])
        next(row for row in b if row["sample_id"] == a[0]["sample_id"]).update(missing)
        result = review_differences(a, b, self.targets, self.now)["comparison"]
        self.assertEqual(result["queue"][0]["reason"], "table_unknown")

    def test_duplicate_with_padding_and_conflicting_stage(self):
        form = self.completed("A", "X")
        duplicate = form[0] | {"project_name": " Synthetic project　", "stage": "award"}
        self.assertIn("duplicate project", str(form_errors(form + [duplicate], self.targets, self.now)))

    def test_prior_project_requires_an_earlier_report(self):
        form = self.completed("A", "X")
        row = min(form, key=lambda r: self.targets[r["sample_id"]]["year"])
        row["continuity"] = "same"
        self.assertIn("no previous project", str(form_errors(form, self.targets, self.now)))

    def test_invalid_labels(self):
        form = self.completed("A", "Reviewer X")
        for changes, message in [
            ({"reviewer": ""}, "need a reviewer"),
            ({"reviewer": "Reviewer Z"}, "one reviewer"),
            ({"reviewed_at": "2028-01-01T09:00:00+08:00"}, "reviewed_at"),
            ({"reviewed_at": "2029-02-01"}, "reviewed_at"),
            ({"sha256": "0" * 64}, "do not match"),
            ({"stage": "sold"}, "invalid stage"),
            ({"page": ""}, "page must"),
            ({"stage": "unknown", "note": ""}, "explain unknown"),
            ({"item": "-1"}, "item must"),
            ({"delivery_evidence": "yes"}, "needs a page"),
            ({"delivery_page": "3"}, "needs delivery evidence"),
            ({"table_found": "no"}, "located table"),
        ]:
            with self.subTest(changes=changes):
                rows = [form[0] | changes] + form[1:]
                self.assertIn(message, "\n".join(form_errors(rows, self.targets, self.now)))
        self.assertIn("absent", "\n".join(form_errors(form[1:], self.targets, self.now)))
        self.assertIn("duplicate project",
                      "\n".join(form_errors(form + form[:1], self.targets, self.now)))
        second_project = form[0] | {"project_name": "Synthetic project II", "item": "2"}
        self.assertEqual(form_errors(form + [second_project], self.targets, self.now), [])


class DevelopmentEvidenceTests(unittest.TestCase):
    def test_public_leads_leave_all_project_claims_unknown(self):
        leads = inovance_leads()
        self.assertEqual({lead.issuer for lead in leads}, {"300124"})
        self.assertTrue(all(lead.reviewer is None and lead.counterevidence for lead in leads))
        result = commercial_snapshot(inovance_reports(), leads)
        self.assertEqual({item["reason"] for item in result["held"]}, {"not_project_specific"})
        self.assertEqual(len(result["held"]), len(leads))
        for project in result["projects"]:
            self.assertEqual([project["claims"][claim]["status"] for claim in CLAIMS],
                             ["unknown"] * 4)

    def test_leads_are_not_backdated(self):
        leads = inovance_leads()
        for cutoff, count in ((date(2026, 12, 24), 0), (date(2026, 12, 25), len(leads))):
            result = commercial_snapshot(inovance_reports(), leads, cutoff)
            self.assertEqual((result["projects"], len(result["held"])), ([], count))


if __name__ == "__main__":
    unittest.main()
