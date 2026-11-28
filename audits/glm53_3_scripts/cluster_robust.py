#!/usr/bin/env python3
"""G53-3 §5: is naive pooled r pseudo-replicated? Compare:
(a) naive pooled r + naive p (as if rows independent),
(b) cluster-robust: series/asset-cluster bootstrap CI (already computed in x7/x10),
(c) group-level r: per-series (X7) / per-asset (X10) r then mean and t-test /
    sign test across groups; and for X7 per-dataset (6 groups) r.
For X10 additionally: r within each eval asset, distribution of per-asset r,
sign test, and cluster-robust p vs naive p.
"""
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
OUT = f"{REPO}/audits/glm53_3_scripts/cluster_robust.json"

TOOLS7 = ["arima", "ridge", "knn", "gp", "ode_solver", "core_icl"]
SEEDS = ["20261118", "20261119", "20261120", "20261121", "20261122"]
DATASETS = ["tourism_monthly", "m3_monthly", "hospital", "fred_md", "nn5_daily", "cif_2016"]
FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12, "nn5_daily": 7,
          "cif_2016": 12, "m3_monthly": 12}


def v1(pred, sy):
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    return float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))


def v_old(preds_t, sy):
    out = {}
    for t in TOOLS7:
        pred = preds_t[t]
        if not np.isfinite(pred).all():
            out[t] = np.nan
            continue
        val1 = v1(pred, sy)
        others = [o for o in TOOLS7 if o != t]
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


def correctness(w, m):
    y = np.array(w["y"], dtype=np.float64)
    ctx = np.array(w["ctx"], dtype=np.float64)
    den = mase_den(ctx, m)
    out = {}
    if not np.isfinite(den):
        for t in TOOLS7:
            out[t] = np.nan
        return out
    for t in TOOLS7:
        p = np.array([np.nan if x is None else x for x in w["preds"][t]], dtype=np.float64)
        mase = np.abs(p - y).mean() / den
        out[t] = float(np.clip(1.0 - mase, 0.0, 1.0))
    return out


def pr(x, y):
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 3 or np.std(x[ok]) < 1e-12 or np.std(y[ok]) < 1e-12:
        return np.nan, np.nan
    r, p = stats.pearsonr(x[ok], y[ok])
    return float(r), float(p)


res = {"x7": {}, "x10": {}}

# ---------------- X7 ----------------
preds = json.load(open(f"{REPO}/results/x7/preds.json"))
for ds in DATASETS:
    m = FREQ_M[ds]
    V, C, S = [], [], []
    per_series = {}
    for seed in SEEDS:
        for w in preds["datasets"][ds]["seeds"][seed]["windows"]:
            ctx = np.array(w["ctx"], dtype=np.float64)
            preds_t = {t: np.array([np.nan if x is None else x for x in w["preds"][t]],
                                   dtype=np.float64) for t in TOOLS7}
            vv = v_old(preds_t, ctx)
            cc = correctness(w, m)
            sid = w["series_idx"]
            for t in TOOLS7:
                V.append(vv[t]); C.append(cc[t]); S.append(sid)
                per_series.setdefault((sid, t), []).append((vv[t], cc[t]))
    V = np.array(V); C = np.array(C); S = np.array(S)
    ok = np.isfinite(V) & np.isfinite(C)
    r_naive, p_naive = pr(V, C)
    # per-series r (across that series' tools x windows)
    rs = []
    for (sid, t), rows in per_series.items():
        arr = np.array(rows)
        rr, _ = pr(arr[:, 0], arr[:, 1])
        if np.isfinite(rr):
            rs.append(rr)
    rs = np.array(rs)
    # group-level t-test on per-series r
    if len(rs) > 1 and np.std(rs) > 1e-12:
        t, pt = stats.ttest_1samp(rs, 0.0)
    else:
        t, pt = np.nan, np.nan
    n_pos = int((rs > 0).sum())
    res["x7"][ds] = {
        "r_naive_pooled": r_naive, "p_naive": p_naive,
        "n_rows": int(ok.sum()),
        "per_series_r_mean": float(np.mean(rs)), "per_series_r_std": float(np.std(rs)),
        "n_series_r": len(rs), "n_series_r_pos": n_pos,
        "ttest_t": float(t), "ttest_p_two_sided": float(pt),
        "sign_test_p": float(stats.binomtest(n_pos, len(rs), 0.5).pvalue)
        if len(rs) > 0 else np.nan,
    }
    print("X7 %s: naive r=%.4f p=%.2e | per-series mean r=%.4f (n=%d, pos=%d) "
          "t=%.2f p=%.4g" % (ds, r_naive, p_naive, np.mean(rs), len(rs), n_pos, t, pt))

# cross-dataset (6 groups): r per dataset -> sign test
dsr = [res["x7"][ds]["r_naive_pooled"] for ds in DATASETS]
res["x7_group_level"] = {
    "r_by_dataset": {ds: res["x7"][ds]["r_naive_pooled"] for ds in DATASETS},
    "mean_r": float(np.mean(dsr)),
    "n_neg": int(sum(1 for x in dsr if x < 0)),
    "sign_test_p": float(stats.binomtest(int(sum(1 for x in dsr if x < 0)), 6, 0.5).pvalue),
}
print("X7 group-level: mean r=%.4f, neg=%d/6, sign p=%.3f"
      % (np.mean(dsr), res["x7_group_level"]["n_neg"], res["x7_group_level"]["sign_test_p"]))

# ---------------- X10 ----------------
import sys
sys.path.insert(0, f"{REPO}/audits/glm53_3_scripts")
from x10_recompute import ar3_ref, v_old_6tools, mase_base  # noqa

p10 = json.load(open(f"{REPO}/results/x10/preds_d1_nonoverlap.json"))
TOOLS10 = ["knn", "ridge", "gp", "arima", "ode_solver"]
V, C, G = [], [], []
per_asset = {}
for w in p10["windows"]:
    if w["split"] != "eval":
        continue
    sy = np.asarray(w["sy"], dtype=np.float64)
    qy = np.asarray(w["qy"], dtype=np.float64)
    ref = ar3_ref(sy, len(qy))
    vv = v_old_6tools(w["preds"], ref, sy)
    base = mase_base(qy, sy)
    for t in TOOLS10:
        pred = np.asarray(w["preds"][t], dtype=np.float64)
        mase = np.abs(pred - qy).mean() / base
        c_clip = float(np.clip(1.0 - mase, 0.0, 1.0))
        V.append(vv[t]); C.append(c_clip); G.append(w["asset"])
        per_asset.setdefault((w["asset"], t), []).append((vv[t], c_clip))
V = np.array(V); C = np.array(C); G = np.array(G)
r_naive, p_naive = pr(V, C)
rs = []
for (a, t), rows in per_asset.items():
    arr = np.array(rows)
    rr, _ = pr(arr[:, 0], arr[:, 1])
    if np.isfinite(rr):
        rs.append(rr)
rs = np.array(rs)
t, pt = stats.ttest_1samp(rs, 0.0)
n_pos = int((rs > 0).sum())
res["x10"] = {
    "r_naive_pooled": r_naive, "p_naive": p_naive, "n_rows": len(V),
    "per_asset_tool_r_mean": float(np.mean(rs)), "per_asset_tool_r_std": float(np.std(rs)),
    "n_groups": len(rs), "n_pos": n_pos,
    "ttest_t": float(t), "ttest_p_two_sided": float(pt),
    "sign_test_p": float(stats.binomtest(n_pos, len(rs), 0.5).pvalue),
}
print("X10: naive r=%.4f p=%.2e | per-(asset,tool) mean r=%.4f (n=%d pos=%d) t=%.2f p=%.4g"
      % (r_naive, p_naive, np.mean(rs), len(rs), n_pos, t, pt))

# per-asset r (tools pooled within asset)
rs_a = []
per_asset_all = {}
for w in p10["windows"]:
    if w["split"] != "eval":
        continue
    sy = np.asarray(w["sy"], dtype=np.float64)
    qy = np.asarray(w["qy"], dtype=np.float64)
    ref = ar3_ref(sy, len(qy))
    vv = v_old_6tools(w["preds"], ref, sy)
    base = mase_base(qy, sy)
    for t in TOOLS10:
        pred = np.asarray(w["preds"][t], dtype=np.float64)
        mase = np.abs(pred - qy).mean() / base
        per_asset_all.setdefault(w["asset"], []).append(
            (vv[t], float(np.clip(1.0 - mase, 0.0, 1.0))))
for a, rows in per_asset_all.items():
    arr = np.array(rows)
    rr, _ = pr(arr[:, 0], arr[:, 1])
    if np.isfinite(rr):
        rs_a.append(rr)
rs_a = np.array(rs_a)
ta, pta = stats.ttest_1samp(rs_a, 0.0)
res["x10"]["per_asset_r_mean"] = float(np.mean(rs_a))
res["x10"]["per_asset_r_std"] = float(np.std(rs_a))
res["x10"]["per_asset_n"] = len(rs_a)
res["x10"]["per_asset_n_pos"] = int((rs_a > 0).sum())
res["x10"]["per_asset_ttest_p"] = float(pta)
res["x10"]["per_asset_sign_p"] = float(
    stats.binomtest(int((rs_a > 0).sum()), len(rs_a), 0.5).pvalue)
print("X10 per-asset (tools pooled): mean r=%.4f (n=%d pos=%d) t=%.2f p=%.4g"
      % (np.mean(rs_a), len(rs_a), (rs_a > 0).sum(), ta, pta))

# ICC-style: share of variance at cluster level (one-way random effects on V)
# between-cluster variance of V vs within
gm = V.mean()
ssb = sum(len(np.where(G == g)[0]) * (V[G == g].mean() - gm) ** 2
          for g in np.unique(G))
ssw = sum(((V[G == g] - V[G == g].mean()) ** 2).sum() for g in np.unique(G))
k0 = len(V) / len(np.unique(G))
msb = ssb / (len(np.unique(G)) - 1)
msw = ssw / (len(V) - len(np.unique(G)))
icc = (msb - msw) / (msb + (k0 - 1) * msw)
res["x10"]["icc_V_within_asset"] = float(icc)
print("X10 ICC(V) within-asset = %.4f" % icc)

with open(OUT, "w") as f:
    json.dump(res, f, indent=1)
print("saved", OUT)
