#!/usr/bin/env python
"""G53-5 §3c: independent X7 (C9) recompute — clipped r per dataset from raw
preds, MY implementation of V_old_real (from protocol spec, not import) and
MASE. Compare to results/x7/x7_results.json.

V_old_real (protocol): 0.5*V1 + 0.5*V2; V1 = range/1e3 sanity on preds vs
context; V2 = mean agreement |pred - pred_other| < 0.5 (raw units).
NOTE: authors adapt g8.v_old_real with sy = context y; I mirror that:
lo,hi = y.min()-3std, y.max()+3std; others mean|diff|<0.5.
corr: clip(1-MASE,0,1); MASE = MAE(pred,y) / in-sample seasonal-naive MAE(ctx).
"""
import json, os
import numpy as np
from scipy import stats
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


REPO = _LQM_ROOT
x7 = json.load(open(f"{REPO}/results/x7/preds.json"))
x7r = json.load(open(f"{REPO}/results/x7/x7_results.json"))

FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12, "nn5_daily": 7,
          "cif_2016": 12, "m3_monthly": 12}

def mase_den(ctx, m):
    y = np.asarray(ctx, dtype=np.float64)
    n = len(y)
    m_eff = min(m, n - 1) if n > 1 else 1
    if n <= m_eff:
        return np.nan
    num = np.abs(y[m_eff:] - y[:-m_eff]).mean()
    return float(num) if num > 0 else np.nan

def v1_score(pred, ctx):
    y = np.asarray(ctx, dtype=np.float64)
    lo, hi = y.min() - 3 * y.std(), y.max() + 3 * y.std()
    ok = np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3)
    return 1.0 if ok else 0.0

print("dataset: my r_clip (pooled 5 seeds) | shipped r | verdict fields")
res = {}
for name in x7["datasets"]:
    m = FREQ_M[name]
    S, C = [], []
    for skey, sdata in x7["datasets"][name]["seeds"].items():
        for w in sdata["windows"]:
            tools = sorted(w["preds"].keys())
            md = mase_den(w["ctx"], m)
            for t in tools:
                pred = np.array(w["preds"][t], dtype=np.float64)
                y = np.array(w["y"], dtype=np.float64)
                mase = np.abs(pred - y).mean() / md if md and md == md else np.nan
                c = np.clip(1.0 - mase, 0.0, 1.0) if mase == mase else np.nan
                agree = np.mean([np.abs(pred - np.array(w["preds"][o])).mean() < 0.5
                                 for o in tools if o != t])
                v = 0.5 * v1_score(pred, w["ctx"]) + 0.5 * agree
                S.append(v); C.append(c)
    S, C = np.array(S), np.array(C)
    mask = np.isfinite(S) & np.isfinite(C)
    r = stats.pearsonr(S[mask], C[mask])[0]
    res[name] = r
    shipped = x7r["datasets"][name] if "datasets" in x7r else x7r.get(name)
    print(f"{name}: mine={r:+.4f} (n={mask.sum()})")

print("\nshipped x7_results.json structure:")
print(" top keys:", list(x7r.keys()))
