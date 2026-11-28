#!/usr/bin/env python3
"""G53-2 §2c: ground-truth D1 train/eval overlap computed from SHIPPED preds_real.json
(no live-candle drift). Two windows of the same asset overlap iff a suffix of the
train window equals a prefix of the eval window in RAW space; raw = std*ys + ym
per task. We detect overlap by testing affine consistency between all (shift)
alignments of the 48-point sequences: overlap of L points exists iff exists L>=1
and shift s.t. raw_train[-L:] ~= raw_eval[:L] (same underlying closes)."""
import json
import numpy as np
# --- portable repo root (see tools/portable_paths.py) ---
def _lqm_root():
    import os as _os
    _env = _os.environ.get("LQM_EVIDENCE_ROOT")
    if _env:
        return _os.path.abspath(_os.path.expanduser(_env))
    _cur = _os.path.dirname(_os.path.abspath(__file__))
    while True:
        if _os.path.exists(_os.path.join(_cur, "MANIFEST")) and _os.path.exists(
            _os.path.join(_cur, "Makefile")
        ):
            return _cur
        _parent = _os.path.dirname(_cur)
        if _parent == _cur:
            raise RuntimeError("LQM repo root not found (need MANIFEST + Makefile)")
        _cur = _parent


_LQM_ROOT = _lqm_root()
import os  # noqa: E402  (bootstrap guarantees os for joined paths below)
# --- end portable repo root ---


R = _LQM_ROOT
d = json.load(open(R + "/results/p1/preds_real.json"))

def raw_window(rec):
    sy = np.array(rec["sy"]); qy = np.array(rec["qy"])
    return np.concatenate([sy * rec["ys"] + rec["ym"], qy * rec["ys"] + rec["ym"]])

def overlap_len(raw_tr, raw_ev):
    """max L such that raw_tr[-L:] == raw_ev[:L] (within tol), else 0"""
    n = min(len(raw_tr), len(raw_ev))
    best = 0
    for L in range(1, n + 1):
        a = raw_tr[-L:]; b = raw_ev[:L]
        # affine: a = alpha*b + beta with tiny residuals
        A = np.stack([b, np.ones_like(b)], axis=1)
        coef, res, _, _ = np.linalg.lstsq(A, a, rcond=None)
        pred = A @ coef
        if np.max(np.abs(a - pred)) < 1e-6 * max(1.0, np.abs(a).max() + 1):
            best = L
    return best

tot_ev, tot_ov, max_frac = 0, 0, 0.0
per_seed = {}
for si in range(5):
    tr = [r for r in d["seeds"][f"seed{si}"]["train"] if r["domain"] == "D1"]
    ev = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == "D1"]
    by_asset = {}
    for r in tr:
        by_asset.setdefault(r["asset"], []).append(raw_window(r))
    n_ov = 0
    for r in ev:
        raw_ev = raw_window(r)
        for raw_tr in by_asset.get(r["asset"], []):
            L = overlap_len(raw_tr, raw_ev)
            if L > 0:
                n_ov += 1
                max_frac = max(max_frac, L / 48.0)
                break
    per_seed[si] = (len(ev), n_ov)
    tot_ev += len(ev); tot_ov += n_ov
    print(f"seed{si}: eval {len(ev)}, overlapping {n_ov} ({100*n_ov/len(ev):.1f}%)")
print(f"TOTAL shipped-data overlap: {tot_ov}/{tot_ev} = {100*tot_ov/tot_ev:.1f}%; max overlap frac {max_frac:.1%}")
print("shipped claim (child x4, live data Nov 18): 76/280 = 27.1%")
print("child-bug replay (today live): 25.3% | correct-flag replay (today live): 40.4%")
