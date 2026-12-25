"""Every text used here is SYNTHETIC."""
import json
import unittest

from src.quant_alternative_data.processing.annual_change import compare
from src.quant_alternative_data.processing.cn_text import features

RESULTS = ("change_per_10000", "similarity", "shared_shingles", "added_shingles",
           "removed_shingles")


def unique(start, size=10_000):
    """Return `size` distinct Chinese characters, so every shingle is distinct."""
    return "".join(map(chr, range(0x20000 + start, 0x20000 + start + size)))


BASE = unique(0)


def overlap(result):
    return tuple(result[key] for key in RESULTS[2:])


class ChangeTests(unittest.TestCase):
    def test_output_contract(self):
        previous, current = "存货" + "文" * 9_998, "研发" * 2 + "前五名供应商" + "文" * 19_990
        result = compare(previous, current)
        self.assertEqual(result, dict(
            status="ok",
            previous=dict(status="ok", flags=[], chinese_chars=10_000,
                          counts=dict(rd=0, inventory=1, supplier_concentration=0),
                          per_10000=dict(rd=0.0, inventory=1.0, supplier_concentration=0.0)),
            current=dict(status="ok", flags=[], chinese_chars=20_000,
                         counts=dict(rd=2, inventory=0, supplier_concentration=1),
                         per_10000=dict(rd=1.0, inventory=0.0, supplier_concentration=0.5)),
            change_per_10000=dict(rd=1.0, inventory=-1.0, supplier_concentration=0.5),
            similarity=1 / 13, shared_shingles=1, added_shingles=10, removed_shingles=2))
        self.assertEqual(json.loads(json.dumps(result)), result)

    def test_identical_and_disjoint_texts(self):
        same = compare(BASE, BASE)
        self.assertEqual((same["similarity"], overlap(same)), (1.0, (9_996, 0, 0)))
        self.assertEqual(set(same["change_per_10000"].values()), {0.0})
        other = compare(BASE, unique(20_000))
        self.assertEqual((other["similarity"], overlap(other)), (0.0, (0, 9_996, 9_996)))

    def test_one_changed_character_changes_five_shingles(self):
        result = compare(BASE, BASE[:5_000] + "文" + BASE[5_001:])
        self.assertEqual(overlap(result), (9_991, 5, 5))
        self.assertEqual(result["similarity"], 9_991 / 10_001)

    def test_added_text_and_swapped_order(self):
        longer = BASE + unique(10_000, 100)
        forward, back = compare(BASE, longer), compare(longer, BASE)
        self.assertEqual((overlap(forward), overlap(back)), ((9_996, 100, 0), (9_996, 0, 100)))
        self.assertEqual(forward["similarity"], back["similarity"])

    def test_changes_reverse_sign_with_order(self):
        texts = "研发存货" + BASE, "研发研发采购集中" + BASE
        forward, back = compare(*texts), compare(*texts[::-1])
        self.assertEqual(forward["change_per_10000"],
                         {name: -n for name, n in back["change_per_10000"].items()})
        self.assertGreater(forward["change_per_10000"]["rd"], 0)

    def test_layout_figures_and_compatibility_characters_are_ignored(self):
        text = "用" + BASE
        changed = "\n".join(text[i:i + 40] + " 2024，1,234.5%\f" for i in range(0, len(text), 40))
        self.assertEqual(compare(text, changed.replace("用", "⽤"))["similarity"], 1.0)

    def test_repeats_and_moved_passages_are_mostly_invisible(self):
        self.assertEqual(compare(BASE, BASE + BASE)["added_shingles"], 4)
        self.assertEqual(overlap(compare(BASE, BASE[5_000:] + BASE[:5_000])), (9_992, 4, 4))

    def test_poor_quality_on_either_side_is_blocked(self):
        for poor, status in ((BASE[:-1], "sparse"), (BASE + "1" * 50_000, "sparse"),
                             ("", "invalid"), (None, "invalid"), (b"text", "invalid"),
                             (BASE + "\ufffd" * 200, "invalid"), (BASE + "發", "invalid")):
            for pair, side in (((poor, BASE), "previous"), ((BASE, poor), "current")):
                with self.subTest(poor=repr(poor)[-12:], side=side):
                    result = compare(*pair)
                    self.assertEqual((result["status"], result[side]["status"]),
                                     ("blocked", status))
                    self.assertEqual(result[side]["flags"], features(poor)["flags"])
                    self.assertEqual([result[key] for key in RESULTS], [None] * 5)
                    self.assertEqual(result.keys(), compare(BASE, BASE).keys())

    def test_no_text_is_returned(self):
        output = json.dumps(compare("研发" + BASE, "存货" + BASE), ensure_ascii=False)
        self.assertTrue(output.isascii())


if __name__ == "__main__":
    unittest.main()
