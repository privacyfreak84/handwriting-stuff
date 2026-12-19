#!/usr/bin/env python3
"""Build tools/review_ui.html: review/correct letter boundaries starting from segmenter v2 proposals.

Every alphabetic-prompt sample is embedded with its pen geometry, the model's candidate valleys (with
probabilities), v2's proposed cuts/dot assignments, and any existing gold labels (pre-filled as reviewed).
The page needs no server: it autosaves to the browser and exports ``handwriting-gold/1`` JSON that
``boundaries_to_annotations.py`` and ``train_cut_model.py`` consume.
"""
from __future__ import annotations
import json, math
from pathlib import Path
import numpy as np
try:
    from . import segmenter_v2 as S
    from .glyph_annotations import parse_stroke_points, sha256_file
    from .gold_eval import CAPTURE, GOLD
except ImportError:
    import segmenter_v2 as S
    from glyph_annotations import parse_stroke_points, sha256_file
    from gold_eval import CAPTURE, GOLD

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tools/review_ui.html"
TEMPLATE_PATH = ROOT / "tools/review_ui.template.html"


def sigmoid(v): return 1.0 / (1.0 + math.exp(-v))


def word_payload(sample, gold_entry):
    res = S.segment_sample(sample)
    if not res["ok"]: return None
    owner = res["main_path_owner"]
    mw = S.PARAMS["model_weight"] if S.CUT_MODEL is not None else 1.0
    prob = {g: sigmoid(-c / mw) for g, c in res["candidate_costs"].items()}
    strokes = [np.array(parse_stroke_points(t)) for t in sample["strokes"]]
    delayed = {}
    for L in res["letters"]:
        for c in L["components"]:
            if c["stroke_index"] in res["delayed_strokes"]: delayed[c["stroke_index"]] = L["index"]
    cuts = res["cuts"]
    mprob = [round(prob.get(g, 0.5), 3) for g in cuts]
    payload = {
        "id": sample["id"], "prompt": sample["prompt"], "letters": list(sample["prompt"]),
        "main": res["main_strokes"], "delayed": res["delayed_strokes"],
        "strokes": [[round(float(v), 3) for p in st for v in (p[0], p[1])] for st in strokes],
        "cand": [[owner[g][0], owner[g][1], round(p, 3)] for g, p in sorted(prob.items())],
        "prop": {"cuts": [list(owner[g]) for g in cuts], "delayed": {str(k): v for k, v in delayed.items()}, "p": mprob},
        "unc": round(float(np.mean([1 - p for p in mprob])) if mprob else 0.0, 3),
        "gold": None,
    }
    if gold_entry is not None:
        if gold_entry["skipped"]: payload["gold"] = {"skipped": True}
        else:
            payload["gold"] = {"skipped": False, "cuts": [[c["stroke_index"], c["point_index"]] for c in gold_entry["cuts"]],
                               "delayed": {str(d["stroke_index"]): d["letter_index"] for d in gold_entry["delayed"]}}
    return payload


def build():
    cap = json.loads(CAPTURE.read_text()); gold = json.loads(GOLD.read_text())
    gold_by = {w["sample_id"]: w for w in gold["words"]}
    reviewed_path = ROOT / "data/gold/reviewed-boundaries.json"
    if reviewed_path.exists():  # earlier review-UI exports are pre-filled too (later file wins)
        gold_by.update({w["sample_id"]: w for w in json.loads(reviewed_path.read_text())["words"]})
    words = []
    for s in cap["samples"]:
        if not s["prompt"].isalpha(): continue
        p = word_payload(s, gold_by.get(s["id"]))
        if p: words.append(p)
    html = TEMPLATE_PATH.read_text(encoding="utf-8").replace("__DATA__", json.dumps({"words": words}, separators=(",", ":"))) \
                         .replace("__SHA__", sha256_file(CAPTURE))
    OUT.write_text(html, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size/1024:.0f} KB): {len(words)} words, {sum(1 for w in words if w['gold'])} pre-labelled from gold/reviewed labels")


if __name__ == "__main__":
    build()
