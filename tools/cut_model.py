#!/usr/bin/env python3
"""Learned scorer for 'is this valley a letter boundary?'.

Features describe each candidate valley of the main pen path (all lengths in x-heights).
Training labels come from the hand-labelled gold boundaries (candidate nearest to each gold cut = 1).
The trained logistic model is stored as plain JSON so runtime needs only numpy.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np

FEATURES = ["rel_y", "prom", "speed", "rise_after", "rise_before", "gap_prev", "gap_next",
            "prom_rank", "is_join", "turn_angle", "dx_through", "pos_in_word", "below_base"]


def _idx_at(arc, c, dist, direction):
    target = arc[c] + direction * dist
    return int(np.clip(np.searchsorted(arc, target), 0, len(arc) - 1))


def candidate_features(x, y, speed_ratio, cands, prom, join_idx, base, xh):
    """Return an (n_cands, len(FEATURES)) matrix. x, y are the smoothed main-path arrays (mm)."""
    arc = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    proms = np.array([prom.get(c, 0.0) / xh for c in cands])
    order = proms.argsort().argsort() / max(len(cands) - 1, 1)
    rows = []
    for k, c in enumerate(cands):
        w = 1.5 * xh
        a = _idx_at(arc, c, w, +1); b = _idx_at(arc, c, w, -1)
        m = 0.4 * xh
        ia = _idx_at(arc, c, m, +1); ib = _idx_at(arc, c, m, -1)
        v1 = np.array([x[c] - x[ib], y[c] - y[ib]]); v2 = np.array([x[ia] - x[c], y[ia] - y[c]])
        n1, n2 = np.linalg.norm(v1), np.linalg.norm(v2)
        ang = float(np.arccos(np.clip(np.dot(v1, v2) / (n1 * n2), -1, 1))) / np.pi if n1 > 1e-6 and n2 > 1e-6 else 0.0
        prev_gap = (arc[c] - arc[cands[k - 1]]) / xh if k > 0 else arc[c] / xh
        next_gap = (arc[cands[k + 1]] - arc[c]) / xh if k + 1 < len(cands) else (arc[-1] - arc[c]) / xh
        rel_y = (y[c] - base) / xh
        rows.append([
            rel_y, min(proms[k], 2.0), min(float(speed_ratio[c]), 3.0),
            (y[c] - y[c:a + 1].min()) / xh, (y[c] - y[b:c + 1].min()) / xh,
            min(prev_gap, 4.0), min(next_gap, 4.0), order[k], 1.0 if c in join_idx else 0.0,
            ang, (x[ia] - x[ib]) / xh, arc[c] / max(arc[-1], 1e-6), max(0.0, rel_y - 0.35),
        ])
    return np.array(rows, dtype=float)


class CutModel:
    def __init__(self, mean, std, coef, bias):
        self.mean = np.array(mean); self.std = np.array(std); self.coef = np.array(coef); self.bias = float(bias)

    def log_odds(self, feats):
        return ((feats - self.mean) / self.std) @ self.coef + self.bias

    def to_json(self):
        return {"features": FEATURES, "mean": self.mean.tolist(), "std": self.std.tolist(),
                "coef": self.coef.tolist(), "bias": self.bias}

    @classmethod
    def from_json(cls, d):
        if d["features"] != FEATURES:
            raise ValueError("cut model feature list does not match code")
        return cls(d["mean"], d["std"], d["coef"], d["bias"])

    def save(self, path):
        Path(path).write_text(json.dumps(self.to_json(), indent=1))

    @classmethod
    def load(cls, path):
        return cls.from_json(json.loads(Path(path).read_text()))


def fit(X, y, C=1.0):
    from sklearn.linear_model import LogisticRegression  # dev-time dependency only
    X = np.asarray(X); y = np.asarray(y)
    mean = X.mean(axis=0); std = X.std(axis=0); std[std < 1e-9] = 1.0
    clf = LogisticRegression(C=C, max_iter=2000, class_weight="balanced").fit((X - mean) / std, y)
    return CutModel(mean, std, clf.coef_[0], clf.intercept_[0])
