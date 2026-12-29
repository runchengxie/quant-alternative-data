import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from src.quant_alternative_data.evaluation import business_manifest as bm


class BusinessManifestTest(unittest.TestCase):
    def test_split_entire_report_pairs_before_reading_notes(self):
        def receipt(i):
            return dict(code=f"{i//2:06d}", year=str(2024+i%2), sha256=f"{i:064x}",
                        layout_sha256="f"*64, status="saved", pages="44")
        receipts = {receipt(i)["sha256"]: receipt(i) for i in range(30)}
        source = [{k: "annual" if k=="group" else r[k] for k in bm.MANIFEST} for r in receipts.values()]
        halves = bm.split(receipts, source, "saved")
        left, right = (set(r["code"] for r in halves[g]) for g in bm.pages.PARTS)
        self.assertTrue(left and right and left.isdisjoint(right))
        self.assertEqual(len(left) + len(right), 15)
        for part, values in halves.items():
            self.assertEqual(values, [r for r in source if bm.pages.phase(r["code"]) == part])
        for field, wrong in [("year","2023"), ("pages","100"), ("code","600000"), ("layout_sha256","f"*3)]:
            with self.assertRaises(ValueError):
                bm.split(receipts, [source[0] | {field: wrong}] + source[1:], "saved")
        for wrong in (source[::-1], source[1:], source + source[:1]):
            with self.assertRaises(ValueError):
                bm.split(receipts, wrong, "saved")

    def test_cli_verifies_the_complete_immutable_split(self):
        proof = bm.pages.hashes()
        self.assertEqual(set(proof["source"]), {"saved", "fresh"})
        self.assertEqual(set(proof["layouts"]), {"development-saved", "development-fresh", "evaluation-saved"})
        for value in [*proof["source"].values(), *proof["layouts"].values()]:
            self.assertRegex(value, "^[a-f0-9]{64}$")
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                bm.write(Path(tmp), Path(tmp), proof, set())
