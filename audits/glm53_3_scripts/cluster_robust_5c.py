#!/usr/bin/env python3
"""G53-3 §5c: CORRECT per-series group-level r for X7 (all windows x tools of a
series pooled; seeds included — uniform x5 duplication leaves r invariant).
Also X10 per-asset with 6th-twin V (same as shipped)."""
import json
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
OUT = f"{REPO}/audits/glm53_3_scripts/cluster_robust_5c.json"

TOOLS = ["arima", "ridge", "knn", "gp", "ode_solver", "core_icl"]
SEEDS = ["20261118", "20261119", "20261120", "20261121", "20261122"]
DATASETS = ["tourism_monthly", "m3_monthly", "hospital", "fred_md", "nn5_daily", "cif_2016"]
FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12, "nn5_daily": 7,
          "cif_2016": 12, "m3_monthly": 12}


def v1(pred, sy):
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    return float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))


def v_old(preds_t, sy):
    out = {}
    for t in TOOLS:
        pred = preds_t[t]
        if not np.isfinite(pred).all():
            out[t] = np.nan
            continue
        val1 = v1(pred, sy)
        others = [o for o in TOOLS if o != t]
        agree = sum(int(np.abs(pred - preds_t[o]).mean() < 0.5)
                    for o in others if np.isfinite(preds_t[o]).all())
        out[t] = 0.5 * val1 + 0.5 * agree / len(others)
    return out


def mase_den(ctx, m):
    y = np.asarray(ctx, dtype=np.float64)
    n = len(y)
    m_eff = min(m, n - 1) if n > 1 else 1
    if n <= m_eff:
        return np.nan
    den = float(np.abs(y[m_eff:] - y[:-m_eff]).mean())
    return den if (np.isfinite(den) and den > 0) else np.nan


def pr(x, y):
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 3 or np.std(x[ok]) < 1e-12 or np.std(y[ok]) < 1e-12:
        return np.nan
    return float(stats.pearsonr(x[ok], y[ok])[0])


preds = json.load(open(f"{REPO}/results/x7/preds.json"))
res = {}
for ds in DATASETS:
    m = FREQ_M[ds]
    per_series = {}
    for seed in SEEDS:
        for w in preds["datasets"][ds]["seeds"][seed]["windows"]:
            ctx = np.array(w["ctx"], dtype=np.float64)
            preds_t = {t: np.array([np.nan if x is None else x for x in w["preds"][t]],
                                   dtype=np.float64) for t in TOOLS}
            vv = v_old(preds_t, ctx)
            den = mase_den(ctx, m)
            y = np.array(w["y"], dtype=np.float64)
            for t in TOOLS:
                p = preds_t[t]
                if not np.isfinite(p).all() or not np.isfinite(den):
                    c = np.nan
                else:
                    mase = np.abs(p - y).mean() / den
                    c = float(np.clip(1.0 - mase, 0.0, 1.0))
                per_series.setdefault(w["series_idx"], []).append((vv[t], c))
    rs = []
    for sid, rows in per_series.items():
        arr = np.array(rows)
        rr = pr(arr[:, 0], arr[:, 1])
        if np.isfinite(rr):
            rs.append(rr)
    rs = np.array(rs)
    n_pos = int((rs > 0).sum())
    if len(rs) > 1 and np.std(rs) > 1e-12:
        t, pt = stats.ttest_1samp(rs, 0.0)
    else:
        t, pt = np.nan, np.nan
    res[ds] = {
        "n_series_total": len(per_series), "n_series_finite_r": len(rs), "n_pos": n_pos,
        "per_series_r_mean": float(np.mean(rs)) if len(rs) else None,
        "per_series_r_std": float(np.std(rs)) if len(rs) else None,
        "t": float(t) if np.isfinite(t) else None,
        "p_two_sided": float(pt) if np.isfinite(pt) else None,
        "sign_p": float(stats.binomtest(n_pos, len(rs), 0.5).pvalue) if len(rs) else None,
    }
    print("%s: series finite r=%d/%d pos=%d mean=%.4f std=%.4f t=%.2f p=%.4g sign_p=%.3f"
          % (ds, len(rs), len(per_series), n_pos,
             np.mean(rs) if len(rs) else float("nan"),
             np.std(rs) if len(rs) else float("nan"), t, pt,
             res[ds]["sign_p"]))

with open(OUT, "w") as f:
    json.dump(res, f, indent=1)
print("saved", OUT)
