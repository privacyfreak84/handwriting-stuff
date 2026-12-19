#!/usr/bin/env python3
"""Train/evaluate the learned cut scorer against the gold boundaries.

  python tools/train_cut_model.py cv      # leave-one-word-out CV on the dev half (reports DP-level metrics)
  python tools/train_cut_model.py test    # fit on dev half, score once on the held-out test half
  python tools/train_cut_model.py final   # fit on all gold + reviewed words and write data/models/cut_model.json
  python tools/train_cut_model.py cv2     # grouped 5-fold CV on reviewed+dev pool (gold test prompts excluded)
  python tools/train_cut_model.py test2 MW WW  # fit on pool, score held-out gold test half
"""
from __future__ import annotations
import json, sys
from pathlib import Path
import numpy as np
try:
    from . import segmenter_v2 as S, cut_model as CM
    from .gold_eval import (CAPTURE, GOLD, split_words, main_path, gold_cuts_g, evaluate)
    from .glyph_annotations import parse_stroke_points
except ImportError:
    import segmenter_v2 as S, cut_model as CM
    from gold_eval import (CAPTURE, GOLD, split_words, main_path, gold_cuts_g, evaluate)
    from glyph_annotations import parse_stroke_points

MODEL_PATH = Path(__file__).resolve().parents[1] / "data/models/cut_model.json"
REVIEWED = Path(__file__).resolve().parents[1] / "data/gold/reviewed-boundaries.json"
cap = json.loads(CAPTURE.read_text()); gold = json.loads(GOLD.read_text())
BY_ID = {s["id"]: s for s in cap["samples"]}


def word_xy(sample):
    main, owner, arc = main_path(sample)
    strokes = [np.array(parse_stroke_points(t)) for t in sample["strokes"]]
    xy = np.array([(strokes[si][pi][0], strokes[si][pi][1]) for si, pi in owner])
    t = np.array([strokes[si][pi][2] for si, pi in owner])
    return owner, arc, xy, t


def word_training_rows(w):
    s = BY_ID[w["sample_id"]]
    owner, arc, xy, t = word_xy(s)
    x = S._smooth(xy[:, 0], 7); y = S._smooth(xy[:, 1], 7)
    base, xline, xh = S.estimate_lines(y)
    joins = {i for i in range(1, len(owner)) if owner[i][0] != owner[i - 1][0]}
    cands, prom, ratio = S.valley_candidates(x, y, t, joins, xh)
    if not cands: return np.zeros((0, len(CM.FEATURES))), np.zeros(0)
    X = CM.candidate_features(x, y, ratio, cands, prom, joins, base, xh)
    gc = gold_cuts_g(w, owner)
    labels = np.zeros(len(cands))
    for g in gc:
        labels[int(np.argmin([abs(arc[c] - arc[g]) for c in cands]))] = 1
    return X, labels


def fit_on(words, C=1.0):
    parts = [word_training_rows(w) for w in words]
    X = np.vstack([p[0] for p in parts]); y = np.concatenate([p[1] for p in parts])
    return CM.fit(X, y, C=C)


def report(tag, r):
    print(f"{tag}: letters correct @0.7xh = {r['letters_correct'][0.7]:.0%} | boundaries within 0.7xh = {r['boundary_within'][0.7]:.0%} | "
          f"median err {r['median_err_xh']:.2f} xh | delayed {r['delayed_accuracy']:.0%}")


def reviewed_words():
    """Non-skipped words from the review-UI export (labels started from v2 proposals, so they are anchored)."""
    if not REVIEWED.exists(): return []
    return [w for w in json.loads(REVIEWED.read_text())["words"] if not w["skipped"]]


def pool(exclude_prompts=()):
    """Training pool = gold dev half + all reviewed words, minus any sample of an excluded prompt."""
    merged = {w["sample_id"]: w for w in split_words(gold["words"], "dev")}
    for w in reviewed_words(): merged[w["sample_id"]] = w
    return [w for w in merged.values() if w["prompt"] not in exclude_prompts]


def grouped_folds(words, k=5):
    prompts = sorted({w["prompt"] for w in words})
    return [[w for w in words if prompts.index(w["prompt"]) % k == f] for f in range(k)]


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "cv"
    dev = split_words(gold["words"], "dev"); test = split_words(gold["words"], "test")
    if mode == "cv":
        cache = {}
        def prepare(w):
            rest = [d for d in dev if d["sample_id"] != w["sample_id"]]
            S.set_cut_model(fit_on(rest))
        for mw in (0.5, 1.0, 2.0):
            for ww in (0.3, 0.6, 1.0):
                S.PARAMS.update({"model_weight": mw, "width_weight": ww})
                r = evaluate("v2", verbose=False, words=dev, prepare=prepare)
                report(f"dev LOWO-CV model_weight={mw} width_weight={ww}", r)
        S.set_cut_model(None)
    elif mode == "test":
        mw = float(sys.argv[2]); ww = float(sys.argv[3])
        S.PARAMS.update({"model_weight": mw, "width_weight": ww})
        S.set_cut_model(fit_on(dev))
        report("TEST (fit on dev only)", evaluate("v2", verbose=False, words=test))
        S.set_cut_model(None)
        report("TEST heuristic baseline  ", evaluate("v2", verbose=False, words=test))
        report("TEST old x-width split   ", {**evaluate("old", verbose=False, words=test), "delayed_accuracy": 0})
    elif mode == "cv2":
        test_prompts = {w["prompt"] for w in test}
        P = pool(test_prompts); folds = grouped_folds(P)
        print(f"pool: {len(P)} words (excluding gold-test prompts), grouped 5-fold CV by prompt")
        for mw in (1.0, 2.0, 3.0):
            for ww in (0.5, 1.0, 1.5):
                S.PARAMS.update({"model_weight": mw, "width_weight": ww})
                ok = tot = 0; bw = bt = 0
                for f, held in enumerate(folds):
                    S.set_cut_model(fit_on([w for g, fw in enumerate(folds) if g != f for w in fw]))
                    r = evaluate("v2", verbose=False, words=held)
                    ok += r["letters_correct"][0.7] * r["letters_total"]; tot += r["letters_total"]
                    bw += r["boundary_within"][0.7] * r["boundaries"]; bt += r["boundaries"]
                print(f"model_weight={mw} width_weight={ww}: letters correct {ok/tot:.1%} | boundaries within 0.7xh {bw/bt:.1%}")
        S.set_cut_model(None)
    elif mode == "test2":
        mw = float(sys.argv[2]); ww = float(sys.argv[3])
        P = pool({w["prompt"] for w in test}); S.PARAMS.update({"model_weight": mw, "width_weight": ww})
        S.set_cut_model(fit_on(P))
        report(f"TEST gold half (fit on {len(P)} reviewed+dev words)", evaluate("v2", verbose=False, words=test))
    elif mode == "final":
        mw = float(sys.argv[2]); ww = float(sys.argv[3])
        everything = {w["sample_id"]: w for w in split_words(gold["words"], "all")}
        everything.update({w["sample_id"]: w for w in reviewed_words()})
        print(f"fitting final model on {len(everything)} labelled words")
        m = fit_on(list(everything.values())); MODEL_PATH.parent.mkdir(parents=True, exist_ok=True); m.save(MODEL_PATH)
        print("wrote", MODEL_PATH, "coef:", dict(zip(CM.FEATURES, np.round(m.coef, 2))))
