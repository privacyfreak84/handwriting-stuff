#!/usr/bin/env python3
"""Compare segmenter output with the user's 'good' quick-review words (weak gold) and report stats."""
from __future__ import annotations
import json, statistics, sys
from pathlib import Path
try:
    from .glyph_annotations import parse_stroke_points
    from .segmenter_v2 import segment_sample
except ImportError:
    from glyph_annotations import parse_stroke_points
    from segmenter_v2 import segment_sample

def old_letter_x_starts(sample, anns):
    strokes = [parse_stroke_points(s) for s in sample["strokes"]]
    by = {}
    for a in anns:
        if a["sample_id"] != sample["id"] or a["kind"] != "glyph": continue
        k = int(a["id"].rsplit("-", 1)[1])
        xs = [strokes[c["stroke_index"]][i][0] for c in a["components"] for i in range(c["start_point"], c["end_point"] + 1)]
        if xs: by[k] = (min(xs), max(xs))
    return by

def main(capture="data/raw/handwriting-capture-2026-12-04-13-35.json", ann="data/annotations/glyph-annotations.json"):
    cap = json.loads(Path(capture).read_text()); doc = json.loads(Path(ann).read_text())
    good = {r["sample_id"] for r in doc["sample_reviews"] if r.get("quick_review") == "good"}
    diffs, per = [], []
    for s in cap["samples"]:
        if s["id"] not in good: continue
        prompt = s["prompt"]
        if any(c.isspace() for c in prompt): continue
        res = segment_sample(s)
        if not res["ok"]: print("FAIL", prompt, res.get("reason")); continue
        old = old_letter_x_starts(s, doc["annotations"])
        word = []
        for L in res["letters"]:
            k = prompt.index(L["text"], 0) if False else L["index"]
            if k in old and k > 0:
                d = abs(old[k][0] - L["x_range"][0]) / res["xh"]
                word.append(d); diffs.append(d)
        per.append((prompt, statistics.median(word) if word else float("nan"), res["word_cost"]))
    print(f"weak-gold words: {len(per)}  boundaries: {len(diffs)}")
    print(f"median |dx| = {statistics.median(diffs):.2f} xh;  within 0.5xh: {sum(d<=0.5 for d in diffs)/len(diffs):.0%};  within 1.0xh: {sum(d<=1.0 for d in diffs)/len(diffs):.0%}")
    for p in sorted(per, key=lambda r: -r[1])[:8]: print("  worst agreement:", p)
if __name__ == "__main__": main()
