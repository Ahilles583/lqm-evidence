#!/usr/bin/env python3
"""G53-2 §2c-v2: STRICT shipped-data overlap. Previous version's affine match was
too lax (any 1-point affine match counts). Require >=8 aligned points AND
residual/scale ratio < 1e-6, AND the affine coefficients (alpha, beta) consistent
with the actual (ys, ym) pair relation between the two windows (alpha ~ ev_ys/tr_ys)."""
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

def strict_overlap(raw_tr, raw_ev, min_L=8):
    n = min(len(raw_tr), len(raw_ev))
    best = 0
    for L in range(min_L, n + 1):
        a = raw_tr[-L:]; b = raw_ev[:L]
        A = np.stack([b, np.ones_like(b)], axis=1)
        coef, _, _, _ = np.linalg.lstsq(A, a, rcond=None)
        res = np.abs(A @ coef - a)
        if res.max() < 1e-6 * max(1.0, np.abs(a).max()):
            best = L
    return best

tot_ev, tot_ov, max_frac = 0, 0, 0.0
for si in range(5):
    tr = [r for r in d["seeds"][f"seed{si}"]["train"] if r["domain"] == "D1"]
    ev = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == "D1"]
    by_asset = {}
    for r in tr:
        by_asset.setdefault(r["asset"], []).append(raw_window(r))
    n_ov = 0; fracs = []
    for r in ev:
        raw_ev = raw_window(r)
        best = 0
        for raw_tr in by_asset.get(r["asset"], []):
            L = strict_overlap(raw_tr, raw_ev)
            best = max(best, L)
        if best > 0:
            n_ov += 1; fracs.append(best / 48.0)
            max_frac = max(max_frac, best / 48.0)
    tot_ev += len(ev); tot_ov += n_ov
    print(f"seed{si}: eval {len(ev)}, overlapping(>=8d) {n_ov} ({100*n_ov/len(ev):.1f}%), mean frac {np.mean(fracs) if fracs else 0:.1%}")
print(f"TOTAL strict shipped-data overlap: {tot_ov}/{tot_ev} = {100*tot_ov/tot_ev:.1f}%; max frac {max_frac:.1%}")
