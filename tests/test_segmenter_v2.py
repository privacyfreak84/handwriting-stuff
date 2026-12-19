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


class CutModelAndGoldGate(unittest.TestCase):
    def test_shipped_model_round_trips_and_matches_feature_list(self):
        from tools import cut_model as cm
        path = Path(__file__).resolve().parents[1] / "data/models/cut_model.json"
        m = cm.CutModel.load(path)
        self.assertEqual(len(m.coef), len(cm.FEATURES))
        again = cm.CutModel.from_json(m.to_json())
        self.assertEqual(m.bias, again.bias)

    def test_heldout_gold_gate(self):
        """Fit on reviewed+dev words (gold-test prompts excluded); the gold test half must beat the old split clearly."""
        try:
            import sklearn  # noqa: F401
        except ImportError:
            self.skipTest("scikit-learn not installed")
        from tools import segmenter_v2 as S
        from tools import train_cut_model as T
        from tools.gold_eval import evaluate, split_words
        test = split_words(T.gold["words"], "test")
        train = T.pool({w["prompt"] for w in test})
        saved = (S.CUT_MODEL, dict(S.PARAMS))
        try:
            S.set_cut_model(T.fit_on(train)); S.PARAMS.update({"model_weight": 1.0, "width_weight": 1.0})
            v2 = evaluate("v2", verbose=False, words=test); old = evaluate("old", verbose=False, words=test)
        finally:
            S.set_cut_model(saved[0]); S.PARAMS.update(saved[1])
        self.assertGreaterEqual(v2["letters_correct"][0.7], 0.55)
        self.assertGreater(v2["letters_correct"][0.7], old["letters_correct"][0.7] + 0.12)
        self.assertGreaterEqual(v2["delayed_accuracy"], 0.75)


if __name__ == "__main__":
    unittest.main()
