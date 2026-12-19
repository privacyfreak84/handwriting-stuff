import json, math, unittest, xml.etree.ElementTree as ET
from pathlib import Path
from tools import glyph_bank as GB
from tools import assemble_text as A
from tools.boundaries_to_annotations import convert
from tools.glyph_annotations import parse_stroke_points
from tools.segmenter_v2 import classify_strokes
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


class BankInvariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = GB.build_bank()
        cls.inst = {i["id"]: i for i in cls.bank["instances"]}

    def test_every_lowercase_letter_present_and_geometry_finite(self):
        chars = {i["char"] for i in self.inst.values()}
        self.assertTrue(set("abcdefghijklmnopqrstuvwxyz") <= chars)
        for i in self.inst.values():
            pts = [p for poly in i["main"] for p in poly]
            self.assertGreaterEqual(len(pts), GB.MIN_POINTS)
            self.assertTrue(all(math.isfinite(v) for p in pts for v in p))
            self.assertAlmostEqual(math.hypot(*i["start_dir"]), 1.0, places=2)

    def test_neighbour_links_are_symmetric_and_same_word(self):
        for i in self.inst.values():
            if i["next_id"]:
                n = self.inst[i["next_id"]]
                self.assertEqual(n["prev_id"], i["id"]); self.assertEqual(n["sample_id"], i["sample_id"])
                self.assertEqual(n["index_in_word"], i["index_in_word"] + 1)

    def test_main_point_counts_match_annotations(self):
        doc = convert(GB.LABEL_FILES)
        samples = {s["id"]: s for s in json.loads(GB.CAPTURE.read_text())["samples"]}
        for a in doc["annotations"]:
            if a["kind"] != "glyph" or a["id"] not in self.inst: continue
            strokes = [np.array(parse_stroke_points(t)) for t in samples[a["sample_id"]]["strokes"]]
            main, _ = classify_strokes(strokes)
            n = sum(c["end_point"] - c["start_point"] + 1 for c in a["components"] if c["stroke_index"] in main)
            self.assertEqual(n, sum(len(p) for p in self.inst[a["id"]]["main"]), a["id"])

    def test_shipped_bank_matches_a_fresh_build(self):
        shipped = GB.load()
        self.assertEqual(len(shipped["instances"]), len(self.bank["instances"]))
        self.assertEqual({i["id"] for i in shipped["instances"]}, set(self.inst))


class Assembly(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = A.Bank(GB.load())

    def test_deterministic(self):
        a = A.assemble("the current in a circuit", self.bank); b = A.assemble("the current in a circuit", self.bank)
        self.assertEqual(a["instances_used"], b["instances_used"])
        self.assertEqual(a["strokes"], b["strokes"])

    def test_missing_characters_reported_not_crashing(self):
        r = A.assemble("R = 10", self.bank)
        self.assertEqual(set(r["missing"]), {"R", "=", "1", "0"})

    def test_words_from_the_bank_reassemble_with_mostly_natural_joins(self):
        words = sorted({i["word"] for i in self.bank.by_id.values() if i["word"].islower() and len(i["word"]) >= 4})[:25]
        nat = tot = 0
        for w in words:
            r = A.assemble(w, self.bank); nat += r["natural_joins"]; tot += r["total_joins"]
        self.assertGreater(nat / tot, 0.8)

    def test_output_is_finite_wrapped_and_valid_svg(self):
        r = A.assemble("the capacitor stores charge between two plates " * 3, self.bank, max_width=20)
        self.assertTrue(all(math.isfinite(v) for s in r["strokes"] for p in s["points"] for v in p))
        self.assertGreater(r["bbox"][3] - r["bbox"][1], A.LINE_HEIGHT)
        ET.fromstring(A.to_svg(r))

    def test_coverage_counts(self):
        c = A.coverage("the Z 7", self.bank)
        self.assertIn("7", c["missing_chars"]); self.assertIn("Z", c["missing_chars"]); self.assertNotIn("t", c["missing_chars"])


if __name__ == "__main__":
    unittest.main()
