import json, unittest
from pathlib import Path
from tools.boundaries_to_annotations import convert
from tools.glyph_annotations import parse_stroke_points

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "data/gold/gold-boundaries.json"
CAPTURE = ROOT / "data/raw/handwriting-capture-2026-12-04-13-35.json"


class ConvertGold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = convert([GOLD])
        cls.samples = {s["id"]: s for s in json.loads(CAPTURE.read_text())["samples"]}

    def test_schema_valid_and_letters_match_prompts(self):
        by_sample = {}
        for a in self.doc["annotations"]:
            if a["kind"] == "glyph": by_sample.setdefault(a["sample_id"], []).append(a["text"])
        for sid, letters in by_sample.items():
            self.assertEqual("".join(letters), self.samples[sid]["prompt"].replace(" ", ""))

    def test_every_point_of_a_reviewed_word_is_assigned_once(self):
        seen = {}
        for a in self.doc["annotations"]:
            for c in a["components"]:
                for p in range(c["start_point"], c["end_point"] + 1):
                    key = (a["sample_id"], c["stroke_index"], p)
                    self.assertNotIn(key, seen)
                    seen[key] = a["id"]
        reviewed = {r["sample_id"] for r in self.doc["sample_reviews"] if r["status"] == "reviewed"}
        for sid in reviewed:
            total = sum(len(parse_stroke_points(t)) for t in self.samples[sid]["strokes"])
            self.assertEqual(sum(1 for k in seen if k[0] == sid), total, sid)

    def test_skipped_words_get_no_annotations(self):
        gold = json.loads(GOLD.read_text())
        skipped = {w["sample_id"] for w in gold["words"] if w["skipped"]}
        self.assertTrue(skipped)
        self.assertFalse({a["sample_id"] for a in self.doc["annotations"]} & skipped)


if __name__ == "__main__":
    unittest.main()
