#!/usr/bin/env python3
"""G53-3: X10 re-computation from results/x10/preds_d1_nonoverlap.json.

Independently recomputes:
- V_old_real per window/tool with the g8 formula BUT respecting the X10
  adaptation (5 D1 tools + core_icl = AR(3) reference twin, per
  x10_d1_nonoverlap.py lines 72-105 and deviations D1).
- c_clip (stored 'corr' is verified against my own recompute of
  clip(1 - mase, 0, 1) with the D1 base = mean|qy - mean(sy)| + 1e-6),
  c_unclip, non-floored subset.
- r = Pearson(V, c) over eval rows (5 tools x 189 windows = 945),
  asset-cluster bootstrap (2000, seed 20261118).
- Non-overlap check by window indices: for each (asset, run) verify that
  start_{i+1} >= start_i + K + M and starts are exactly {0, K+M, 2(K+M), ...}.
- Counts: 578 windows, 389/189, floored fraction 25.4%.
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
PREDS = f"{REPO}/results/x10/preds_d1_nonoverlap.json"
OUT = f"{REPO}/audits/glm53_3_scripts/x10_recompute.json"

TOOLS = ["knn", "ridge", "gp", "arima", "ode_solver"]
N_BOOT = 2000
BOOT_SEED = 20261118
K, M = 32, 16


def ar3_ref(sy, H):
    """AR(3) reference prediction, EXACTLY p1_collect_real.arima_predict (p=3):
    X rows = lag windows of length 3, Y = y[3:], OLS, iterate forward.
    Used ONLY as the core_icl twin for V2 agreement, exactly as
    x10_d1_nonoverlap.ref_pred_for_rec does (sx/qx only carry time index)."""
    y = np.asarray(sy, dtype=np.float64)
    p = 3
    n = len(y)
    if n <= p:
        return np.full(H, y.mean())
    X = np.array([y[i:i + p] for i in range(n - p)])
    Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    hist = list(y[-p:])
    out = np.zeros(H)
    for qi in range(H):
        nxt = float(np.dot(hist[-p:], w))
        out[qi] = nxt
        hist.append(nxt)
    return out


def v1(pred, sy):
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    return float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))


def v_old_6tools(preds, ref, sy):
    """V_old_real over the 6-tool list (5 D1 tools + core_icl=ref twin)."""
    allp = dict(preds)
    allp["core_icl"] = ref
    names = TOOLS + ["core_icl"]
    out = {}
    for t in names:
        pred = np.asarray(allp[t], dtype=np.float64)
        if not np.isfinite(pred).all():
            out[t] = np.nan
            continue
        val1 = v1(pred, sy)
        others = [o for o in names if o != t]
        agree = 0
        for o in others:
            q = np.asarray(allp[o], dtype=np.float64)
            if np.isfinite(q).all() and np.abs(pred - q).mean() < 0.5:
                agree += 1
        out[t] = 0.5 * val1 + 0.5 * agree / len(others)
    return out


def mase_base(qy, sy):
    return np.abs(np.asarray(qy) - np.mean(sy)).mean() + 1e-6


def pearson(x, y):
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    if len(x) < 3 or np.std(x) < 1e-12 or np.std(y) < 1e-12:
        return np.nan
    return float(stats.pearsonr(x, y)[0])


def boot_ci(v, c, g):
    r = pearson(v, c)
    rng = np.random.default_rng(BOOT_SEED)
    us = np.unique(g)
    by = {x: np.where(g == x)[0] for x in us}
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([by[x] for x in pick])
        b = pearson(v[idx], c[idx])
        if np.isfinite(b):
            boots.append(b)
    boots = np.array(boots)
    return r, float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5)), len(us)


def main():
    p = json.load(open(PREDS))
    wins = p["windows"]
    res = {}

    # --- non-overlap check by indices ---
    from collections import defaultdict
    by_ar = defaultdict(list)
    for w in wins:
        by_ar[(w["asset"], w["run"])].append(w["start"])
    viol_overlap, viol_grid = 0, 0
    n_runs = 0
    for (a, r), starts in by_ar.items():
        n_runs += 1
        s = sorted(starts)
        for i in range(1, len(s)):
            if s[i] < s[i - 1] + K + M:
                viol_overlap += 1
        # expected grid: 0, K+M, ... up to max
        expected = list(range(0, s[-1] + 1, K + M)) if s else []
        if s != expected:
            viol_grid += 1
    res["nonoverlap"] = {
        "n_runs": n_runs,
        "n_windows": len(wins),
        "violations_overlap": viol_overlap,
        "violations_grid": viol_grid,
        "note": "grid check: sorted starts == {0, K+M, 2(K+M), ...}",
    }
    print("non-overlap: runs=%d windows=%d overlap_viol=%d grid_viol=%d"
          % (n_runs, len(wins), viol_overlap, viol_grid))

    # --- counts ---
    from collections import Counter
    sp = Counter(w["split"] for w in wins)
    res["counts"] = {"train": sp["train"], "eval": sp["eval"], "total": len(wins)}
    print("split:", dict(sp))

    # --- verifier + metrics on eval windows ---
    V, C_clip, C_unc, G, NF = [], [], [], [], []
    corr_match, corr_tot = 0, 0
    for w in wins:
        if w["split"] != "eval":
            continue
        sy = np.asarray(w["sy"], dtype=np.float64)
        qy = np.asarray(w["qy"], dtype=np.float64)
        ref = ar3_ref(sy, len(qy))
        vv = v_old_6tools(w["preds"], ref, sy)
        base = mase_base(qy, sy)
        for t in TOOLS:
            pred = np.asarray(w["preds"][t], dtype=np.float64)
            mase = np.abs(pred - qy).mean() / base
            c_clip = float(np.clip(1.0 - mase, 0.0, 1.0))
            c_unc = float(1.0 - mase)
            # verify stored corr
            corr_tot += 1
            if abs(w["corr"][t] - c_clip) < 1e-9:
                corr_match += 1
            V.append(vv[t])
            C_clip.append(c_clip)
            C_unc.append(c_unc)
            NF.append(c_clip > 0)
            G.append(w["asset"])
    V = np.array(V); C_clip = np.array(C_clip); C_unc = np.array(C_unc)
    G = np.array(G); NF = np.array(NF)
    res["corr_check"] = {"match": corr_match, "total": corr_tot}
    print("stored corr matches my recompute: %d/%d" % (corr_match, corr_tot))

    ok = np.isfinite(V) & np.isfinite(C_clip)
    r_clip, lo, hi, ncl = boot_ci(V[ok], C_clip[ok], G[ok])
    ok_u = np.isfinite(V) & np.isfinite(C_unc)
    r_unc, ulo, uhi, _ = boot_ci(V[ok_u], C_unc[ok_u], G[ok_u])
    nf = NF & np.isfinite(V)
    r_nf, nlo, nhi, nnf = boot_ci(V[nf], C_clip[nf], G[nf])
    floored = float((C_clip == 0).mean())
    res["metrics"] = {
        "r_clip": r_clip, "ci_clip": [lo, hi],
        "r_unclip": r_unc, "ci_unclip": [ulo, uhi],
        "r_nonfloored": r_nf, "ci_nonfloored": [nlo, nhi],
        "n_rows": int(ok.sum()), "n_nonfloored_rows": int(nf.sum()),
        "frac_floored": floored, "n_floored_rows": int((C_clip == 0).sum()),
        "n_clusters_assets": ncl,
    }
    print("r_clip=%.4f CI=[%.4f,%.4f]" % (r_clip, lo, hi))
    print("r_unclip=%.4f CI=[%.4f,%.4f]" % (r_unc, ulo, uhi))
    print("r_nonfloored=%.4f CI=[%.4f,%.4f]" % (r_nf, nlo, nhi))
    print("floored frac=%.4f (%d/%d), assets=%d" % (floored, (C_clip == 0).sum(), len(C_clip), ncl))

    res["verdict_check"] = {
        "r_clip<0": bool(r_clip < 0), "CI_entirely<0": bool(lo < 0 and hi < 0),
        "per_protocol": "INVERSION-ROBUST-TO-OVERLAP iff r<0 AND CI<0 AND V_learn>0",
    }
    with open(OUT, "w") as f:
        json.dump(res, f, indent=1)
    print("saved", OUT)


if __name__ == "__main__":
    main()
