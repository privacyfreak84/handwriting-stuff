#!/usr/bin/env python3
"""Convert hand-reviewed letter boundaries (gold / review-UI exports) into glyph annotations.

Input format ``handwriting-gold/1``: per word, ``cuts`` (len(letters)-1 main-path points where the next
letter starts) and ``delayed`` (stroke -> letter index, -1 = stray mark). Output follows the canonical
annotation schema (``review_status: reviewed``, ``source_method: human-reviewed``) and is validated.

  python tools/boundaries_to_annotations.py data/gold/gold-boundaries.json -o /tmp/out.json
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
try:
    from .glyph_annotations import (parse_stroke_points, new_annotation_document, validate_document, normalise_for_save, DEFAULT_CAPTURE)
    from .glyph_proposals import _position
    from .segmenter_v2 import estimate_lines, _smooth
except ImportError:
    from glyph_annotations import (parse_stroke_points, new_annotation_document, validate_document, normalise_for_save, DEFAULT_CAPTURE)
    from glyph_proposals import _position
    from segmenter_v2 import estimate_lines, _smooth

ROOT = Path(__file__).resolve().parents[1]


def word_annotations(sample: dict, entry: dict) -> list[dict]:
    prompt = sample["prompt"]; chars = list(prompt)
    letters = [i for i, c in enumerate(chars) if not c.isspace()]
    strokes = [parse_stroke_points(t) for t in sample["strokes"]]
    main = entry["main_strokes"]
    owner = [(si, pi) for si in main for pi in range(len(strokes[si]))]
    index = {o: g for g, o in enumerate(owner)}
    cuts = [index[(c["stroke_index"], c["point_index"])] for c in entry["cuts"]]
    if len(cuts) != len(letters) - 1 or cuts != sorted(cuts):
        raise ValueError(f"{sample['id']}: need {len(letters)-1} ordered cuts, got {cuts}")
    bounds = [0] + cuts + [len(owner)]
    y = _smooth(np.array([strokes[si][pi][1] for si, pi in owner]), 7)
    base, _, xh = estimate_lines(y)
    by_letter = {k: [] for k in range(len(letters))}
    for k in range(len(letters)):
        a, b = bounds[k], bounds[k + 1] - 1
        if b < a: raise ValueError(f"{sample['id']}: empty letter {k}")
        run = a
        for g in range(a + 1, b + 2):
            if g > b or owner[g][0] != owner[run][0]:
                by_letter[k].append({"stroke_index": owner[run][0], "start_point": owner[run][1], "end_point": owner[g - 1][1]})
                run = g
    out, strays = [], []
    for d in entry["delayed"]:
        comp = {"stroke_index": d["stroke_index"], "start_point": 0, "end_point": len(strokes[d["stroke_index"]]) - 1}
        if d["letter_index"] < 0: strays.append(comp)
        else: by_letter[d["letter_index"]].append(comp)
    for k, ci in enumerate(letters):
        ch = chars[ci]
        out.append({"id": f"glyph-{sample['id']}-{ci}", "sample_id": sample["id"], "text": ch,
                    "kind": "glyph", "case": "upper" if ch.isupper() else "lower" if ch.isalpha() else "none",
                    "word_position": _position(chars, ci), "variant": None, "tempo_tags": [], "confidence": 1.0,
                    "review_status": "reviewed", "source_method": "human-reviewed",
                    "components": by_letter[k],
                    "metrics": {"baseline_y_mm": round(float(base), 3), "x_height_mm": round(float(xh), 3)}, "notes": ""})
    for n, comp in enumerate(strays):
        out.append({"id": f"artifact-{sample['id']}-{n}", "sample_id": sample["id"], "text": "stray", "kind": "artifact",
                    "case": "none", "word_position": "unknown", "variant": None, "tempo_tags": [], "confidence": 1.0,
                    "review_status": "reviewed", "source_method": "human-reviewed", "components": [comp], "metrics": {}, "notes": "stray mark"})
    return out


def convert(paths: list[Path], capture: Path = ROOT / DEFAULT_CAPTURE) -> dict:
    doc = new_annotation_document(capture)
    data = json.loads(capture.read_text()); by_id = {s["id"]: s for s in data["samples"]}
    seen = {}
    for p in paths:
        for w in json.loads(p.read_text())["words"]:
            if w.get("skipped"): continue
            seen[w["sample_id"]] = w  # later files win
    doc["annotations"] = [a for sid, w in seen.items() for a in word_annotations(by_id[sid], w)]
    doc["sample_reviews"] = [
        {"sample_id": sid, "status": "reviewed", "notes": "letter boundaries human-reviewed"} if sid in seen
        else {"sample_id": sid, "status": "unreviewed", "notes": ""} for sid in by_id]
    doc = normalise_for_save(doc, 1)
    errors = validate_document(doc, capture)
    if errors: raise ValueError("annotation validation failed:\n" + "\n".join(errors[:10]))
    return doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("inputs", nargs="+", type=Path); ap.add_argument("-o", "--out", type=Path, required=True)
    a = ap.parse_args(); doc = convert(a.inputs)
    a.out.write_text(json.dumps(doc, indent=1)); print(f"wrote {a.out}: {len(doc['annotations'])} annotations from {sum(r['status']=='reviewed' for r in doc['sample_reviews'])} reviewed words, schema-valid")
