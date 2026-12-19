#!/usr/bin/env python3
"""Build the glyph bank: every human-reviewed letter instance, normalised for re-assembly.

Each instance is stored in a frame that makes instances from different words comparable:
  * x is measured from the instance's first main-path point, in x-heights of its source word;
  * y is measured from the word's baseline (y grows downward), in the same x-height units.
Besides geometry an instance records its join points (start/end position and direction), its word
position, and the ids of the instances that came before/after it in the original word, so assembly can
prefer joins that really happened on paper.

  python tools/glyph_bank.py                       # write data/bank/glyph-bank.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

try:
    from .boundaries_to_annotations import convert
    from .glyph_annotations import parse_stroke_points
    from .segmenter_v2 import classify_strokes
except ImportError:
    from boundaries_to_annotations import convert
    from glyph_annotations import parse_stroke_points
    from segmenter_v2 import classify_strokes

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "data/raw/handwriting-capture-2026-12-04-13-35.json"
LABEL_FILES = [ROOT / "data/gold/gold-boundaries.json", ROOT / "data/gold/reviewed-boundaries.json"]
BANK_PATH = ROOT / "data/bank/glyph-bank.json"
MIN_POINTS = 6


def _direction(poly: np.ndarray, at_end: bool, arc_len: float = 0.35) -> list[float]:
    """Unit tangent over the last (or first) ``arc_len`` x-heights of a polyline; [1, 0] if degenerate."""
    pts = poly[::-1] if at_end else poly
    d = np.cumsum(np.r_[0.0, np.hypot(*np.diff(pts[:, :2], axis=0).T)])
    j = int(np.searchsorted(d, arc_len))
    j = min(max(j, 1), len(pts) - 1)
    v = pts[j, :2] - pts[0, :2]
    if at_end:
        v = -v  # polyline was reversed: flip back to travel direction
    n = float(np.hypot(*v))
    return [round(float(v[0] / n), 4), round(float(v[1] / n), 4)] if n > 1e-9 else [1.0, 0.0]


def build_bank(label_files: list[Path] = LABEL_FILES, capture: Path = CAPTURE) -> dict:
    doc = convert(label_files, capture)
    data = json.loads(capture.read_text())
    samples = {s["id"]: s for s in data["samples"]}
    instances: dict[str, dict] = {}
    by_sample: dict[str, dict[int, str]] = {}
    for a in doc["annotations"]:
        if a["kind"] != "glyph":
            continue
        s = samples[a["sample_id"]]
        strokes = [np.array(parse_stroke_points(t)) for t in s["strokes"]]
        main_idx, _ = classify_strokes(strokes)
        xh = a["metrics"]["x_height_mm"]
        base = a["metrics"]["baseline_y_mm"]
        main_polys, delayed_polys = [], []
        for c in a["components"]:
            seg = strokes[c["stroke_index"]][c["start_point"]: c["end_point"] + 1]
            (main_polys if c["stroke_index"] in main_idx else delayed_polys).append(seg)
        n_main = sum(len(p) for p in main_polys)
        if n_main < MIN_POINTS:
            continue
        x0 = float(main_polys[0][0][0])

        def norm(seg):
            return np.column_stack([(seg[:, 0] - x0) / xh, (seg[:, 1] - base) / xh, seg[:, 2] - seg[0, 2]])

        mains = [norm(p) for p in main_polys]
        delayed = [norm(p) for p in delayed_polys]
        allx = np.concatenate([m[:, 0] for m in mains])
        ally = np.concatenate([m[:, 1] for m in mains])
        ci = int(a["id"].rsplit("-", 1)[1])
        inst = {
            "id": a["id"], "char": a["text"], "case": a["case"], "word_position": a["word_position"],
            "sample_id": a["sample_id"], "word": s["prompt"], "index_in_word": ci, "xh_mm": xh,
            "main": [m[:, :2].round(3).tolist() for m in mains],
            "delayed": [d[:, :2].round(3).tolist() for d in delayed],
            "start": mains[0][0, :2].round(3).tolist(), "end": mains[-1][-1, :2].round(3).tolist(),
            "start_dir": _direction(mains[0], at_end=False), "end_dir": _direction(mains[-1], at_end=True),
            "width": round(float(allx.max() - allx.min()), 3),
            "top": round(float(ally.min()), 3), "bottom": round(float(ally.max()), 3),
            "prev_id": None, "next_id": None,
        }
        instances[a["id"]] = inst
        by_sample.setdefault(a["sample_id"], {})[ci] = a["id"]
    for seq in by_sample.values():
        for ci, iid in seq.items():
            if ci - 1 in seq: instances[iid]["prev_id"] = seq[ci - 1]
            if ci + 1 in seq: instances[iid]["next_id"] = seq[ci + 1]
    return {"format": "handwriting-glyph-bank/1", "capture_sha256": doc["dataset"]["sha256"],
            "unit": "x-heights of the source word (x right, y down from baseline)",
            "instances": list(instances.values())}


def save(bank: dict, path: Path = BANK_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(bank, separators=(",", ":")))


def load(path: Path = BANK_PATH) -> dict:
    return json.loads(path.read_text())


if __name__ == "__main__":
    bank = build_bank()
    save(bank)
    inst = bank["instances"]
    chars = sorted({i["char"] for i in inst})
    print(f"wrote {BANK_PATH} ({BANK_PATH.stat().st_size/1024:.0f} KB): {len(inst)} instances, {len(chars)} distinct characters")
    from collections import Counter
    cnt = Counter(i["char"] for i in inst)
    print("lower:", " ".join(f"{c}{cnt[c]}" for c in chars if c.islower()))
    print("upper:", " ".join(f"{c}{cnt[c]}" for c in chars if c.isupper()))
    missing = [c for c in "abcdefghijklmnopqrstuvwxyz" if c not in cnt]
    print("lowercase letters with NO instance:", "".join(missing) or "none")
