#!/usr/bin/env python3
"""Segmenter v2: align a known prompt to a recorded cursive word.

Method (all geometry is in mm, y grows downward on the tablet):
1. Split strokes into the main body (long, continuous writing) and delayed
   strokes (i-dots, t-crossbars, ...), which are assigned to letters afterwards.
2. Estimate baseline and x-height line from the main path's y extrema.
3. Generate candidate cut points (y extrema, x turning points, speed minima,
   pen-lift joins) and score each cut by how plausible a ligature point it is.
4. Dynamic programming picks the cut set that best fits the letter sequence
   using per-letter width priors and ascender/descender constraints.
5. Delayed strokes are matched to letters that can own them (i, j, t, f, ...)
   with an optimal assignment on horizontal distance.
"""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.signal import find_peaks

try:
    from .glyph_annotations import parse_stroke_points
    from . import cut_model as _cm
except ImportError:  # run as a script from tools/
    from glyph_annotations import parse_stroke_points
    import cut_model as _cm

CUT_MODEL = None  # optional learned scorer for candidate cuts (see cut_model.py)
DEFAULT_MODEL_PATH = Path(__file__).resolve().parents[1] / "data/models/cut_model.json"


def set_cut_model(model):
    global CUT_MODEL
    CUT_MODEL = model


def load_default_model():
    """Load the shipped cut model (fit on all gold + reviewed words) with the weights chosen by grouped CV."""
    if DEFAULT_MODEL_PATH.exists():
        set_cut_model(_cm.CutModel.load(DEFAULT_MODEL_PATH))
        PARAMS.update({"model_weight": 1.0, "width_weight": 1.0})

# Typical letter width in x-height-agnostic units; the per-word scale absorbs
# the writer's actual size. Values describe the x-extent of the letter body.
WIDTH_PRIOR = {
    "i": 0.55, "l": 0.65, "j": 0.75, "t": 0.85, "f": 0.95, "r": 0.9, "s": 0.9,
    "a": 1.1, "c": 1.0, "e": 1.0, "o": 1.1, "u": 1.15, "v": 1.1, "x": 1.1,
    "z": 1.0, "n": 1.3, "h": 1.3, "k": 1.25, "b": 1.15, "d": 1.2, "g": 1.15,
    "p": 1.2, "q": 1.15, "y": 1.2, "m": 1.9, "w": 1.7,
}
ASCENDERS = set("bdfhklt")
DESCENDERS = set("gjpqyz")
# letters that own one or more delayed strokes (dots, crossbars)
DELAYED_CAPACITY = {"i": 1, "j": 1, "t": 1, "f": 1, "x": 1, "T": 1, "E": 3, "F": 2,
                    "H": 1, "A": 1, "I": 2, "B": 1, "P": 1, "K": 1, "X": 1, "Y": 1, "Z": 1,
                    "4": 1, "5": 1, "7": 1}


def letter_prior(ch: str) -> float:
    if ch.lower() in WIDTH_PRIOR:
        base = WIDTH_PRIOR[ch.lower()]
        return base * (1.25 if ch.isupper() else 1.0)
    if ch.isdigit():
        return 1.0
    return 0.45


def is_ascender(ch: str) -> bool:
    return ch.isupper() or ch.isdigit() or ch in ASCENDERS


def is_descender(ch: str) -> bool:
    return ch in DESCENDERS


def _smooth(a: np.ndarray, window: int) -> np.ndarray:
    if window <= 1 or len(a) < window:
        return a.copy()
    pad = window // 2
    padded = np.pad(a, (pad, pad), mode="edge")
    kernel = np.ones(window) / window
    return np.convolve(padded, kernel, mode="valid")[: len(a)]


def classify_strokes(strokes: list[np.ndarray]) -> tuple[list[int], list[int]]:
    """Return (main_indices, delayed_indices)."""
    main, delayed = [], []
    for i, s in enumerate(strokes):
        w = float(s[:, 0].max() - s[:, 0].min())
        if i == 0 or len(s) >= 150 or w >= 8.0:
            main.append(i)
        else:
            delayed.append(i)
    return main, delayed


def estimate_lines(y: np.ndarray) -> tuple[float, float, float]:
    """Baseline, x-height line and x-height (mm) from y extrema of the main path."""
    span = float(y.max() - y.min())
    prom = max(0.12 * span, 0.25)
    bottoms, _ = find_peaks(y, prominence=prom)
    tops, _ = find_peaks(-y, prominence=prom)
    if len(bottoms) >= 2 and len(tops) >= 2:
        base = float(np.median(y[bottoms]))
        xline = float(np.median(y[tops]))
        xh = base - xline
    else:
        xh = 0.0
        base = float(np.percentile(y, 75))
    if xh < 0.5:  # degenerate: fall back to a fraction of the bounding box
        xh = max(0.45 * span, 0.8)
        base = float(np.percentile(y, 75))
    return base, base - xh, xh


PARAMS = {
    "valley_prom": 0.15,  # min valley prominence, in x-heights
    "cut_y_center": 0.0,  # preferred cut height relative to baseline, in x-heights (negative = above)
    "cut_y_weight": 0.5,
    "cut_below_weight": 0.0,  # extra penalty for valleys below the baseline (descender bottoms)
    "cut_below_start": 0.35,
    "cut_prom_bonus": 2.0,
    "cut_speed_weight": 0,
    "join_bonus": 2.0,
    "width_weight": 0.5,
    "vert_weight": 1.5,
    "model_weight": 1.0,   # weight on the learned cut log-odds when a cut model is set
}


def valley_candidates(x, y, t, join_idx, xh):
    """Valleys of y plus pen-lift joins. Returns (sorted indices, prominence dict, speed/median-speed array)."""
    n = len(x)
    pk, props = find_peaks(y, prominence=max(PARAMS["valley_prom"] * xh, 0.1))
    prom = {int(i): float(pr) for i, pr in zip(pk, props["prominences"])}
    cands = {int(i) for i in pk} | {int(i) for i in join_idx}
    dt = np.maximum(np.diff(t, prepend=t[0]), 1.0)
    speed_s = _smooth(np.hypot(np.gradient(x), np.gradient(y)) / dt, 5)
    ratio = speed_s / (float(np.median(speed_s)) + 1e-6)
    return sorted(c for c in cands if 3 <= c <= n - 4), prom, ratio


def candidate_cuts(x, y, t, join_idx, xh, base, xline):
    """Candidate cuts are valleys of y (bottoms of the writing, y grows downward) plus pen-lift joins.

    Hand-labelled boundaries sit at these valleys (92% within 0.7 x-height; ~1.9 valleys per needed cut),
    so the DP's job is to choose which valleys, not to invent cut positions. With a learned cut model set,
    a candidate's cost is its negative log-odds of being a boundary; otherwise a hand-set heuristic is used.
    """
    P = PARAMS
    ordered, prom, ratio = valley_candidates(x, y, t, join_idx, xh)
    cost = {}
    if CUT_MODEL is not None and ordered:
        feats = _cm.candidate_features(x, y, ratio, ordered, prom, set(join_idx), base, xh)
        for c, v in zip(ordered, CUT_MODEL.log_odds(feats)):
            cost[c] = -P["model_weight"] * float(v)
        return ordered, cost
    for c in ordered:
        rel_y = (y[c] - base) / xh - P["cut_y_center"]
        # valleys well below the baseline are descender-loop bottoms inside g/j/p/q/y/z, not letter joins
        c_cost = (P["cut_y_weight"] * rel_y ** 2 + P["cut_below_weight"] * max(0.0, rel_y - P["cut_below_start"]) ** 2
                  - P["cut_prom_bonus"] * min(prom.get(c, 0.0) / xh, 1.0)
                  + P["cut_speed_weight"] * min(ratio[c], 3.0))
        if c in join_idx:
            c_cost -= P["join_bonus"]
        cost[c] = c_cost
    return ordered, cost


def align(letters, x, y, cands, cand_cost, base, xline, xh):
    """DP: choose len(letters)-1 cuts among candidates. Returns cut indices and costs."""
    n = len(x)
    pts = [0] + list(cands) + [n - 1]
    m = len(pts)
    k_letters = len(letters)
    if k_letters == 1:
        return [], 0.0, [0.0]
    total_w = float(x.max() - x.min())
    priors = [letter_prior(c) for c in letters]
    scale = total_w / max(sum(priors), 1e-6)

    # per-gap extents between consecutive candidate points, then cumulative combine
    seg_min_x = np.full((m, m), np.inf); seg_max_x = np.full((m, m), -np.inf)
    seg_min_y = np.full((m, m), np.inf); seg_max_y = np.full((m, m), -np.inf)
    for i in range(m - 1):
        lo_x = hi_x = x[pts[i]]
        lo_y = hi_y = y[pts[i]]
        for j in range(i + 1, m):
            a, b = pts[j - 1], pts[j]
            lo_x = min(lo_x, float(x[a:b + 1].min())); hi_x = max(hi_x, float(x[a:b + 1].max()))
            lo_y = min(lo_y, float(y[a:b + 1].min())); hi_y = max(hi_y, float(y[a:b + 1].max()))
            seg_min_x[i, j] = lo_x; seg_max_x[i, j] = hi_x
            seg_min_y[i, j] = lo_y; seg_max_y[i, j] = hi_y

    def letter_cost(ch, i, j):
        if pts[j] - pts[i] < 6:
            return 50.0
        w = seg_max_x[i, j] - seg_min_x[i, j]
        exp = scale * letter_prior(ch)
        c = PARAMS["width_weight"] * ((w - exp) / (0.45 * exp + 0.2 * scale)) ** 2
        up = (base - seg_min_y[i, j]) / xh
        dn = (seg_max_y[i, j] - base) / xh
        if is_ascender(ch):
            c += PARAMS["vert_weight"] * max(0.0, 1.35 - up) ** 2
        else:
            c += PARAMS["vert_weight"] * max(0.0, up - 1.45) ** 2
        if is_descender(ch):
            c += PARAMS["vert_weight"] * max(0.0, 0.35 - dn) ** 2
        elif ch != "f":
            c += PARAMS["vert_weight"] * max(0.0, dn - 0.55) ** 2
        return c

    INF = 1e18
    dp = np.full((k_letters + 1, m), INF)
    back = np.zeros((k_letters + 1, m), dtype=int)
    dp[0, 0] = 0.0
    for k in range(1, k_letters + 1):
        ch = letters[k - 1]
        for j in range(1, m):
            if k == k_letters and j != m - 1:
                continue
            best = INF; arg = 0
            cut_pen = 0.0 if j == m - 1 else cand_cost.get(pts[j], 0.0)
            for i in range(0, j):
                if dp[k - 1, i] >= INF:
                    continue
                v = dp[k - 1, i] + letter_cost(ch, i, j) + cut_pen
                if v < best:
                    best, arg = v, i
            dp[k, j] = best; back[k, j] = arg
    total = float(dp[k_letters, m - 1])
    if total >= INF:
        return None, total, []
    idx = [m - 1]
    j = m - 1
    for k in range(k_letters, 0, -1):
        j = back[k, j]; idx.append(j)
    idx = idx[::-1]  # indices into pts, length k_letters+1
    letter_costs = [letter_cost(letters[k], idx[k], idx[k + 1]) for k in range(k_letters)]
    cuts = [pts[i] for i in idx[1:-1]]
    return cuts, total, letter_costs


def assign_delayed(letters, letter_ranges, x, delayed, scale, xline, xh):
    """Match delayed strokes to letters that can own them. Returns list of letter index per stroke."""
    if not delayed:
        return []
    centers = [float(np.mean(x[a:b + 1])) for a, b in letter_ranges]
    slots = []
    for li, ch in enumerate(letters):
        for _ in range(DELAYED_CAPACITY.get(ch, 0)):
            slots.append(li)
    out = [-1] * len(delayed)

    def pair_cost(d, li):
        s = delayed[d]
        sx = float(np.mean(s[:, 0])); sy = float(np.mean(s[:, 1]))
        sw = float(s[:, 0].max() - s[:, 0].min())
        c = abs(sx - centers[li]) / max(scale, 1e-6)
        above = sy < xline - 0.25 * xh
        if letters[li] in "ij":
            c += 0.0 if above else 1.0
            c += 0.6 if sw > 1.0 * scale else 0.0
        elif above:
            c += 0.8
        return c

    if slots:
        cost = np.array([[pair_cost(d, li) for li in slots] for d in range(len(delayed))])
        rows, cols = linear_sum_assignment(cost)
        for r, c in zip(rows, cols):
            out[r] = slots[c]
    capable = [li for li, ch in enumerate(letters) if DELAYED_CAPACITY.get(ch, 0) > 0]
    for d in range(len(delayed)):
        if out[d] == -1:
            pool = capable or list(range(len(letters)))
            out[d] = min(pool, key=lambda li: pair_cost(d, li))
    return out


def segment_sample(sample: dict[str, Any]) -> dict[str, Any]:
    """Segment one captured sample. Returns letters with components and diagnostics."""
    prompt = str(sample.get("prompt", ""))
    letters = [c for c in prompt if not c.isspace()]
    strokes = [np.array(parse_stroke_points(s)) for s in sample.get("strokes", [])]
    result = {"sample_id": sample.get("id"), "prompt": prompt, "ok": False, "letters": []}
    if not letters or not strokes:
        result["reason"] = "empty"
        return result
    main_idx, delayed_idx = classify_strokes(strokes)
    # concatenated main path with back-mapping
    xs, ys, ts, owner, join_idx = [], [], [], [], []
    for si in main_idx:
        if xs:
            join_idx.append(len(xs))
        for pi, p in enumerate(strokes[si]):
            xs.append(p[0]); ys.append(p[1]); ts.append(p[2]); owner.append((si, pi))
    x = _smooth(np.array(xs), 7); y = _smooth(np.array(ys), 7); t = np.array(ts)
    base, xline, xh = estimate_lines(y)
    cands, cost = candidate_cuts(x, y, t, set(join_idx), xh, base, xline)
    cuts, total, letter_costs = align(letters, x, y, cands, cost, base, xline, xh)
    if cuts is None:
        result["reason"] = "no_alignment"
        return result
    bounds = [0] + cuts + [len(x)]
    ranges = [(bounds[k], bounds[k + 1] - 1) for k in range(len(letters))]
    total_w = float(x.max() - x.min())
    scale = total_w / max(sum(letter_prior(c) for c in letters), 1e-6)
    delayed = [strokes[i] for i in delayed_idx]
    d_owner = assign_delayed(letters, ranges, x, delayed, scale, xline, xh)
    out_letters = []
    for k, (ch, (a, b)) in enumerate(zip(letters, ranges)):
        comps = []
        run_start = a
        for i in range(a + 1, b + 2):
            if i > b or owner[i][0] != owner[run_start][0]:
                comps.append({"stroke_index": owner[run_start][0], "start_point": owner[run_start][1],
                              "end_point": owner[i - 1][1]})
                run_start = i
        for d, li in zip(delayed_idx, d_owner):
            if li == k:
                comps.append({"stroke_index": d, "start_point": 0, "end_point": len(strokes[d]) - 1})
        out_letters.append({"index": k, "text": ch, "components": comps,
                            "cost": float(letter_costs[k]), "x_range": [float(x[a]), float(x[b])]})
    word_cost = total / len(letters)
    result.update({"ok": True, "letters": out_letters, "baseline": base, "xline": xline, "xh": xh,
                   "cuts": [int(c) for c in cuts], "word_cost": float(word_cost),
                   "n_candidates": len(cands), "candidate_costs": {int(c): float(v) for c, v in cost.items()},
                   "main_strokes": main_idx, "delayed_strokes": delayed_idx,
                   "main_path_owner": owner})
    return result


load_default_model()
