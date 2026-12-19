#!/usr/bin/env python3
"""Assemble text from the glyph bank and report coverage.

For every word a dynamic programme picks one bank instance per character so that consecutive
instances join well. Two instances that were neighbours in a real captured word are a *natural
join* and cost nothing. Other pairs cost more the further their join points differ in height and
direction. Instances are placed so each one starts where the previous one ended; a short connector
bridges any gap. Dots and crossbars (delayed strokes) are drawn after the word, as on paper.

All geometry is in x-heights (x right, y down from the baseline).
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

try:
    from . import glyph_bank as GB
except ImportError:
    import glyph_bank as GB

SPACE = 1.5          # gap between words, measured from the previous word's right edge (x-heights)
LINE_HEIGHT = 3.6    # baseline to baseline
MAX_WIDTH = 42.0     # wrap width (x-heights)
W = {"dy": 3.0, "angle": 1.2, "pos": 0.8, "quality": 0.6, "unnatural": 0.35, "shape": 0.35}
RESAMPLE = 24


def _angle(u, v) -> float:
    c = max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1]))
    return math.acos(c) / math.pi


def _resample(inst, n: int = RESAMPLE) -> np.ndarray:
    pts = np.array([p for poly in inst["main"] for p in poly])
    d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    if d[-1] < 1e-9: return np.zeros(2 * n)
    t = np.linspace(0, d[-1], n)
    return np.column_stack([np.interp(t, d, pts[:, 0]), np.interp(t, d, pts[:, 1])]).ravel()


class Bank:
    def __init__(self, bank: dict):
        self.by_char: dict[str, list[dict]] = defaultdict(list)
        self.by_id = {i["id"]: i for i in bank["instances"]}
        for i in bank["instances"]:
            self.by_char[i["char"]].append(i)
        self.width_stats = {}
        self.shape_z: dict[str, float] = {}
        for ch, lst in self.by_char.items():
            w = np.array([i["width"] for i in lst])
            self.width_stats[ch] = (float(np.median(w)), float(w.std() + 0.15))
            self._score_shapes(lst)

    def _score_shapes(self, lst) -> None:
        """Typicality of each instance's shape among instances of the same character (robust z of mean distance)."""
        if len(lst) < 4:
            for i in lst: self.shape_z[i["id"]] = 0.0
            return
        shapes = np.array([_resample(i) for i in lst])
        d = np.sqrt(((shapes[:, None] - shapes[None, :]) ** 2).sum(-1)).mean(axis=1)
        med = np.median(d); mad = np.median(np.abs(d - med)) * 1.4826 + 1e-6
        for inst, v in zip(lst, (d - med) / mad):
            self.shape_z[inst["id"]] = float(v)

    def quality_penalty(self, inst) -> float:
        med, sd = self.width_stats[inst["char"]]
        shape = W["shape"] * min(max(0.0, self.shape_z.get(inst["id"], 0.0) - 1.0), 4.0) ** 2 / 0.6
        return ((inst["width"] - med) / sd) ** 2 * 0.15 + shape


def _pos_cost(inst, is_first, is_last) -> float:
    p = inst["word_position"]
    c = 0.0
    if is_first and p != "initial" and p != "isolated": c += 1.0
    if not is_first and p == "initial": c += 1.0
    if is_last and p not in ("final", "isolated"): c += 0.5
    if not is_last and p == "final": c += 1.0
    return c


def _join_cost(prev, cur) -> float:
    if prev["next_id"] == cur["id"]:
        return 0.0
    dy = cur["start"][1] - prev["end"][1]
    return (W["dy"] * dy * dy + W["angle"] * _angle(prev["end_dir"], cur["start_dir"]) + W["unnatural"])


def choose_variants(word: str, bank: Bank) -> list[dict | None]:
    """Viterbi over instances per character. Characters absent from the bank yield None and reset the chain."""
    n = len(word)
    cands = [bank.by_char.get(ch, []) for ch in word]
    best: list[list[tuple[float, int]]] = []
    for k in range(n):
        row = []
        if not cands[k]:
            best.append([(0.0, -1)]); continue
        for inst in cands[k]:
            unary = W["pos"] * _pos_cost(inst, k == 0, k == n - 1) + W["quality"] * bank.quality_penalty(inst)
            if k == 0 or not cands[k - 1]:
                row.append((unary, -1)); continue
            opts = [(best[k - 1][j][0] + _join_cost(p, inst), j) for j, p in enumerate(cands[k - 1])]
            c, j = min(opts)
            row.append((unary + c, j))
        best.append(row)
    out: list[dict | None] = [None] * n
    k = n - 1
    while k >= 0:
        if not cands[k]:
            k -= 1; continue
        # start of a chain segment: pick the cheapest end state
        j = min(range(len(best[k])), key=lambda t: best[k][t][0])
        while k >= 0 and cands[k]:
            out[k] = cands[k][j]
            prev_j = best[k][j][1]
            k -= 1
            if prev_j < 0: break
            j = prev_j
    return out


def _bezier(p0, d0, p1, d1, n=12):
    L = 0.45 * math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 1e-6
    c0 = (p0[0] + d0[0] * L, p0[1] + d0[1] * L); c1 = (p1[0] - d1[0] * L, p1[1] - d1[1] * L)
    t = np.linspace(0, 1, n)[:, None]
    P = ((1 - t) ** 3) * np.array(p0) + 3 * ((1 - t) ** 2) * t * np.array(c0) + 3 * (1 - t) * t ** 2 * np.array(c1) + t ** 3 * np.array(p1)
    return P.tolist()


def assemble(text: str, bank: Bank, max_width: float = MAX_WIDTH) -> dict:
    strokes: list[dict] = []
    missing = Counter(); used = []
    natural = total = 0
    x_cur, base = 0.0, 0.0
    for word in text.split():
        picks = choose_variants(word, bank)
        # estimate word width to wrap lines
        est = sum(p["width"] for p in picks if p)
        if x_cur > 0 and x_cur + est > max_width:
            x_cur = 0.0; base += LINE_HEIGHT
        prev = None; prev_end = None
        delayed_layer = []
        word_start = len(strokes)
        for ch, inst in zip(word, picks):
            if inst is None:
                missing[ch] += 1; prev = None; prev_end = None
                x_cur += 0.9  # leave a visible gap for the missing character
                continue
            used.append(inst["id"])
            if prev is not None:
                total += 1; natural += prev["next_id"] == inst["id"]
            sx, sy = inst["start"]
            ox = (prev_end[0] - sx) if prev_end is not None else (x_cur - sx)
            oy = base
            if prev_end is not None:
                start_abs = (sx + ox, sy + oy)
                gap = math.hypot(start_abs[0] - prev_end[0], start_abs[1] - prev_end[1])
                if gap > 0.03:
                    strokes.append({"kind": "connector", "points": _bezier(prev_end, prev["end_dir"], start_abs, inst["start_dir"])})
            for poly in inst["main"]:
                strokes.append({"kind": "main", "char": ch, "points": [[p[0] + ox, p[1] + oy] for p in poly]})
            for poly in inst["delayed"]:
                delayed_layer.append({"kind": "delayed", "char": ch, "points": [[p[0] + ox, p[1] + oy] for p in poly]})
            prev_end = (inst["end"][0] + ox, inst["end"][1] + oy); prev = inst
            x_cur = max(x_cur, prev_end[0])
        strokes.extend(delayed_layer)
        word_pts = [p[0] for st in strokes[word_start:] for p in st["points"]]
        if word_pts: x_cur = max(x_cur, max(word_pts))
        x_cur += SPACE
    xs = [p[0] for s in strokes for p in s["points"]] or [0.0]
    ys = [p[1] for s in strokes for p in s["points"]] or [0.0]
    return {"text": text, "strokes": strokes, "missing": dict(missing), "instances_used": used,
            "natural_joins": natural, "total_joins": total,
            "bbox": [min(xs), min(ys), max(xs), max(ys)]}


def to_svg(result: dict, px_per_xh: float = 14.0, pad: float = 2.0, stroke: float = 0.085) -> str:
    x0, y0, x1, y1 = result["bbox"]
    w = (x1 - x0 + 2 * pad) * px_per_xh; h = (y1 - y0 + 2 * pad) * px_per_xh
    paths = []
    for s in result["strokes"]:
        pts = s["points"]
        d = "M" + " L".join(f"{(p[0]-x0+pad)*px_per_xh:.1f},{(p[1]-y0+pad)*px_per_xh:.1f}" for p in pts)
        paths.append(f'<path d="{d}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}">'
            f'<rect width="100%" height="100%" fill="#fffef9"/>'
            f'<g fill="none" stroke="#1b2a4a" stroke-width="{stroke*px_per_xh:.2f}" stroke-linecap="round" stroke-linejoin="round">'
            + "".join(paths) + "</g></svg>")


def coverage(text: str, bank: Bank) -> dict:
    """What the text needs versus what the bank holds."""
    need = Counter(c for w in text.split() for c in w)
    have = {c: len(bank.by_char.get(c, [])) for c in need}
    natural_pairs = {(a["char"], bank.by_id[a["next_id"]]["char"]) for lst in bank.by_char.values() for a in lst if a["next_id"] in bank.by_id}
    pairs = Counter((a, b) for w in text.split() for a, b in zip(w, w[1:]))
    return {"chars_needed": dict(need), "instances_available": have,
            "missing_chars": sorted(c for c in need if have[c] == 0),
            "thin_chars": sorted(c for c in need if 0 < have[c] <= 3),
            "pairs_needed": sum(pairs.values()),
            "pairs_with_natural_join": sum(v for p, v in pairs.items() if p in natural_pairs),
            "pairs_missing_natural_join": sorted("".join(p) for p in pairs if p not in natural_pairs)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text"); ap.add_argument("--svg", type=Path)
    a = ap.parse_args()
    bank = Bank(GB.load())
    r = assemble(a.text, bank)
    print(json.dumps({k: r[k] for k in ("missing", "natural_joins", "total_joins")}))
    if a.svg: a.svg.write_text(to_svg(r)); print("wrote", a.svg)
