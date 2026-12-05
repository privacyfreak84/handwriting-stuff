#!/usr/bin/env python3
"""Render segmenter output as a PNG: each letter in its own colour, letter text labelled."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
try:
    from .glyph_annotations import parse_stroke_points
    from .segmenter_v2 import segment_sample
except ImportError:
    from glyph_annotations import parse_stroke_points
    from segmenter_v2 import segment_sample

def render(samples, out_path, title_suffix=""):
    cmap = plt.get_cmap("tab10")
    fig, axs = plt.subplots(len(samples), 1, figsize=(12, 2.5 * len(samples)), squeeze=False)
    for ax, s in zip(axs[:, 0], samples):
        res = segment_sample(s)
        strokes = [parse_stroke_points(t) for t in s["strokes"]]
        for st in strokes:
            ax.plot([p[0] for p in st], [-p[1] for p in st], color="#d0d0d0", lw=3.2, zorder=1)
        if res["ok"]:
            for L in res["letters"]:
                col = cmap(L["index"] % 10)
                first = None
                for c in L["components"]:
                    seg = strokes[c["stroke_index"]][c["start_point"]:c["end_point"] + 1]
                    ax.plot([p[0] for p in seg], [-p[1] for p in seg], color=col, lw=1.6, zorder=2)
                    first = first or seg[0]
                if first:
                    ax.text(first[0], -res["baseline"] + 0.6 * res["xh"] * 3.2 - 0.0, L["text"], color=col, fontsize=11, weight="bold", ha="center")
            ax.axhline(-res["baseline"], color="#999", lw=0.5, ls="--"); ax.axhline(-res["xline"], color="#999", lw=0.5, ls="--")
        ax.set_aspect("equal")
        ax.set_title(f"{s['prompt']!r}  cost/letter={res.get('word_cost', float('nan')):.2f} {title_suffix}", fontsize=9)
    plt.tight_layout(); plt.savefig(out_path, dpi=75); plt.close(fig)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--capture", default="data/raw/handwriting-capture-2026-12-04-13-35.json")
    ap.add_argument("--prompts", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pass-number", type=int, default=None)
    a = ap.parse_args()
    data = json.loads(Path(a.capture).read_text())
    chosen = []
    for p in a.prompts:
        c = [s for s in data["samples"] if s["prompt"] == p and (a.pass_number is None or s["pass"] == a.pass_number)]
        if c: chosen.append(c[0])
    render(chosen, a.out)
