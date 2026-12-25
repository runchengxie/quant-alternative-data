import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from src.quant_alternative_data.research.cn_rd.milestones import load, snapshot

SAMPLE = Path(__file__).resolve().parents[1] / "artifacts/examples" / "disclosures.csv"


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.data = list(load(SAMPLE))

    def stages(self, day):
        rows = snapshot(reversed(self.data), date(2024, 7, day))
        return {r["project"]: r["stage"] for r in rows}

    def test_no_lookahead(self):
        self.assertEqual(self.stages(1)["Ceramics"], "customer_validation")
        self.assertNotIn("Drive", self.stages(1))
        self.assertEqual(self.stages(2)["Ceramics"], "cancelled")

    def test_delayed_ingestion(self):
        self.assertEqual(self.stages(8)["Sensor"], "customer_validation")
        self.assertEqual(self.stages(9)["Sensor"], "batch_delivery")

    def test_correction_is_not_retroactive(self):
        self.assertEqual(self.stages(20)["Sensor"], "batch_delivery")
        self.assertEqual(self.stages(21)["Sensor"], "pilot")

    def test_old_revision_does_not_reorder(self):
        self.data.append(replace(self.data[0], revision=2, public_date=date(2024, 7, 22)))
        self.assertEqual(self.stages(23)["Sensor"], "pilot")

    def test_award_and_silence(self):
        self.assertEqual(self.stages(15)["Drive"], "award")
        self.assertEqual(self.stages(16)["Drive"], "batch_delivery")
        self.assertEqual(self.stages(21)["Optics"], "prototype")

    def test_no_original(self):
        del self.data[2]
        with self.assertRaisesRegex(ValueError, "original"):
            self.stages(21)

    def test_ties_need_review(self):
        self.data.append(replace(self.data[0], event="extra"))
        with self.assertRaisesRegex(ValueError, "same-day"):
            self.stages(21)

    def test_invalid_inputs(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.csv"
            text = SAMPLE.read_text()
            for bad in [text + text.splitlines()[1], text.replace("pilot", "rumor"),
                        text.replace("issuer,", ""), text.replace("E1,", ",")]:
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    list(load(path))


if __name__ == "__main__":
    unittest.main()
