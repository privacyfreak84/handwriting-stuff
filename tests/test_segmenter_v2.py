import json, unittest
from pathlib import Path
from tools.segmenter_v2 import segment_sample, classify_strokes
from tools.glyph_annotations import parse_stroke_points
import numpy as np

CAPTURE = Path(__file__).resolve().parents[1] / "data/raw/handwriting-capture-2026-12-04-13-35.json"


class SegmenterV2Invariants(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.samples = json.loads(CAPTURE.read_text())["samples"]
        cls.words = [s for s in cls.samples if s["prompt"].isalpha()]

    def test_all_single_words_align(self):
        for s in self.words:
            res = segment_sample(s)
            self.assertTrue(res["ok"], f"{s['prompt']}: {res.get('reason')}")
            self.assertEqual("".join(L["text"] for L in res["letters"]), s["prompt"])

    def test_every_point_assigned_exactly_once(self):
        for s in self.words:
            res = segment_sample(s)
            strokes = [parse_stroke_points(t) for t in s["strokes"]]
            seen = {}
            for L in res["letters"]:
                for c in L["components"]:
                    self.assertLessEqual(c["start_point"], c["end_point"], s["prompt"])
                    for p in range(c["start_point"], c["end_point"] + 1):
                        key = (c["stroke_index"], p)
                        self.assertNotIn(key, seen, f"{s['prompt']} point {key} assigned twice")
                        seen[key] = L["index"]
            total = sum(len(st) for st in strokes)
            self.assertEqual(len(seen), total, f"{s['prompt']}: unassigned points")

    def test_letters_progress_left_to_right_in_time(self):
        for s in self.words:
            res = segment_sample(s)
            starts = []
            for L in res["letters"]:
                main = [c for c in L["components"] if c["stroke_index"] in res["main_strokes"]]
                self.assertTrue(main, f"{s['prompt']} letter {L['text']} has no main-path points")
                starts.append(min((c["stroke_index"], c["start_point"]) for c in main))
            self.assertEqual(starts, sorted(starts), s["prompt"])

    def test_stroke_classification_splits_dots_from_body(self):
        s = next(x for x in self.samples if x["prompt"] == "interconnect")
        strokes = [np.array(parse_stroke_points(t)) for t in s["strokes"]]
        main, delayed = classify_strokes(strokes)
        self.assertEqual(main, [0])
        self.assertEqual(delayed, [1, 2, 3])


if __name__ == "__main__":
    unittest.main()
