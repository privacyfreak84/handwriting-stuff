#!/usr/bin/env python3
"""Score segmenters against the hand-labelled gold boundaries.

Boundary error is the arc-length distance (mm) along the main pen path between a predicted
cut and the gold cut, also reported in x-heights. A letter counts as correct when both of
its boundaries are within the tolerance. Delayed strokes are scored on exact letter match.
"""
from __future__ import annotations
import argparse, json, statistics
from pathlib import Path
import numpy as np
try:
    from .glyph_annotations import parse_stroke_points
    from .segmenter_v2 import segment_sample, classify_strokes
    from .glyph_proposals import propose_sample_annotations
except ImportError:
    from glyph_annotations import parse_stroke_points
    from segmenter_v2 import segment_sample, classify_strokes
    from glyph_proposals import propose_sample_annotations

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "data/raw/handwriting-capture-2026-12-04-13-35.json"
GOLD = ROOT / "data/gold/gold-boundaries.json"


def main_path(sample):
    strokes = [np.array(parse_stroke_points(s)) for s in sample["strokes"]]
    main, _ = classify_strokes(strokes)
    owner, xy = [], []
    for si in main:
        for pi, p in enumerate(strokes[si]):
            owner.append((si, pi)); xy.append((p[0], p[1]))
    xy = np.array(xy)
    arc = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))])
    return main, owner, arc


def gold_cuts_g(word, owner):
    index = {o: g for g, o in enumerate(owner)}
    return [index[(c["stroke_index"], c["point_index"])] for c in word["cuts"]]


def old_cuts_g(sample, owner, n_letters):
    """Boundaries implied by the x-width proposals: first main-path point of each letter k>=1."""
    anns, _ = propose_sample_annotations(sample)
    index = {o: g for g, o in enumerate(owner)}
    starts = {}
    for a in anns:
        k = int(a["id"].rsplit("-", 1)[1])
        gs = [index[(c["stroke_index"], p)] for c in a["components"] for p in range(c["start_point"], c["end_point"] + 1) if (c["stroke_index"], p) in index]
        if gs: starts[k] = min(gs)
    return [starts.get(k) for k in range(1, n_letters)]


def split_words(words, which):
    """Deterministic dev/test halves by sorted prompt: dev = even positions, test = odd."""
    ordered = sorted((w for w in words if not w["skipped"]), key=lambda w: w["prompt"])
    if which == "dev": return ordered[0::2]
    if which == "test": return ordered[1::2]
    return ordered


def evaluate(segmenter="v2", gold_path=GOLD, tol_xh=(0.35, 0.7), verbose=True, which="all", words=None, prepare=None):
    cap = json.loads(CAPTURE.read_text()); gold = json.loads(Path(gold_path).read_text())
    by_id = {s["id"]: s for s in cap["samples"]}
    rows, errs_xh, errs_mm = [], [], []
    letters_ok = {t: 0 for t in tol_xh}; letters_total = 0
    d_ok = d_total = 0
    for w in (words if words is not None else split_words(gold["words"], which)):
        if prepare: prepare(w)
        s = by_id[w["sample_id"]]
        main, owner, arc = main_path(s)
        g_cuts = gold_cuts_g(w, owner)
        res = segment_sample(s)
        if segmenter == "v2":
            p_cuts = res["cuts"]; p_del = {ds: None for ds in res["delayed_strokes"]}
            for L in res["letters"]:
                for c in L["components"]:
                    if c["stroke_index"] in res["delayed_strokes"]: p_del[c["stroke_index"]] = L["index"]
        else:
            p_cuts = old_cuts_g(s, owner, len(w["prompt"])); p_del = {}
        xh = res["xh"]
        word_errs = []
        for gc, pc in zip(g_cuts, p_cuts):
            if pc is None: word_errs.append(float("inf")); continue
            word_errs.append(abs(arc[gc] - arc[pc]))
        e_xh = [e / xh for e in word_errs]
        errs_mm += [e for e in word_errs if np.isfinite(e)]; errs_xh += e_xh
        # letter correctness
        K = len(w["prompt"])
        full_g = [None] + list(zip(g_cuts, p_cuts))
        for k in range(K):
            left = 0.0 if k == 0 else e_xh[k - 1]
            right = 0.0 if k == K - 1 else e_xh[k]
            letters_total += 1
            for t in tol_xh:
                if left <= t and right <= t: letters_ok[t] += 1
        # delayed
        if segmenter == "v2":
            for d in w["delayed"]:
                d_total += 1
                if p_del.get(d["stroke_index"]) == d["letter_index"]: d_ok += 1
        rows.append((w["prompt"], float(np.median(e_xh)) if e_xh else 0.0, float(max(e_xh)) if e_xh else 0.0,
                     sum(e <= tol_xh[0] for e in e_xh), len(e_xh)))
    finite = [e for e in errs_xh if np.isfinite(e)]
    out = {"segmenter": segmenter, "words": len(rows), "boundaries": len(errs_xh),
           "median_err_xh": statistics.median(finite), "median_err_mm": statistics.median(errs_mm),
           "boundary_within": {t: sum(e <= t for e in errs_xh) / len(errs_xh) for t in tol_xh},
           "letters_correct": {t: letters_ok[t] / letters_total for t in tol_xh},
           "delayed_accuracy": (d_ok / d_total) if d_total else None, "delayed_total": d_total, "letters_total": letters_total, "rows": rows}
    if verbose:
        print(f"[{segmenter}/{which}] words={out['words']} boundaries={out['boundaries']} median err = {out['median_err_xh']:.2f} xh ({out['median_err_mm']:.2f} mm)")
        for t in tol_xh:
            print(f"   tol {t} xh: boundaries within {out['boundary_within'][t]:.0%} | letters correct {out['letters_correct'][t]:.0%}")
        if out["delayed_accuracy"] is not None:
            print(f"   delayed strokes correct: {d_ok}/{d_total} = {out['delayed_accuracy']:.0%}")
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--worst", type=int, default=0); ap.add_argument("--which", default="all"); a = ap.parse_args()
    v2 = evaluate("v2", which=a.which); old = evaluate("old", which=a.which)
    if a.worst:
        print("\nworst words (v2): prompt, median err xh, max err xh, boundaries within 0.35xh")
        for r in sorted(v2["rows"], key=lambda r: -r[1])[:a.worst]: print("  ", r[0], f"{r[1]:.2f} {r[2]:.2f} {r[3]}/{r[4]}")
