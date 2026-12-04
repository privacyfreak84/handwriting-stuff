import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.phase1_audit import coverage_for_prompts, parse_capture

SOURCE = (
    Path(__file__).parents[1]
    / "data"
    / "raw"
    / "handwriting-capture-2026-12-04-13-35.json"
)


@unittest.skipUnless(SOURCE.exists(), "Original uploaded capture archive is not present in this checkout")
class FullExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.stats, cls.errors = parse_capture(SOURCE)

    def test_full_export_inventory(self):
        self.assertEqual(len(self.stats), 159)
        self.assertEqual(sum(len(s.strokes) for s in self.stats), 480)
        self.assertEqual(sum(s.point_count for s in self.stats), 107733)
        self.assertEqual(len({s.sample["prompt"] for s in self.stats}), 80)

    def test_export_is_structurally_valid(self):
        self.assertEqual(self.errors, [])
        self.assertTrue(all(s.sample["pointerType"] == "pen" for s in self.stats))
        self.assertTrue(all(s.sample["nStrokes"] == len(s.strokes) for s in self.stats))

    def test_digit_presence_reconciles_old_spec_gap(self):
        prompts = list(dict.fromkeys(s.sample["prompt"] for s in self.stats))
        _, _, coverage = coverage_for_prompts(prompts)
        self.assertEqual(set(coverage["digit_prompts"]), set("0123456789"))
        self.assertTrue(all(coverage["digit_prompts"][d] == 1 for d in "0123456789"))


class ParserTests(unittest.TestCase):
    def test_parse_rejects_bad_point_shape(self):
        bad = {
            "samples": [{
                "id": "bad",
                "prompt": "x",
                "units": "mm,mm,ms,pressure0-1,tiltX,tiltY",
                "nStrokes": 1,
                "strokes": ["1,2,3,4,5"],
            }]
        }
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text(json.dumps(bad), encoding="utf-8")
            _, stats, errors = parse_capture(path)
        self.assertEqual(len(stats), 0)
        self.assertTrue(any("expected 6 values" in e for e in errors))

    def test_coverage_tracks_case_digits_and_punctuation(self):
        _, _, coverage = coverage_for_prompts(["A1, alpha", "Beta-2"])
        self.assertEqual({k: v for k, v in coverage["digit_prompts"].items() if v}, {"1": 1, "2": 1})
        self.assertEqual(coverage["uppercase_occurrences"], {"A": 1, "B": 1})
        self.assertEqual(coverage["symbols"], {",": 1, "-": 1})


if __name__ == "__main__":
    unittest.main()
