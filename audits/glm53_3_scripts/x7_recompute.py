#!/usr/bin/env python3
"""G53-3: independent re-computation of X7 verifier scores from raw preds.

V_old_real = 0.5*V1 + 0.5*V2 (formula taken from src/g8_verifiers.py, lines 69-81;
re-implemented here independently):
  V1 = all(pred within [min(sy)-3sd, max(sy)+3sd]) AND all(|pred| < 1e3)
  V2 = fraction of OTHER tools with mean|p - q| < 0.5
  sy = context y (per x7_metrics.py adaptation, line 243-245).
c_clip = clip(1 - MASE, 0, 1); c_unclip = 1 - MASE.
r(d, m) = mean over 5 seeds of Pearson(V, c_m) pooled across eval windows.

Outputs a compact JSON with per-dataset r, CI (cluster bootstrap by series,
2000 resamples, seed 20261118), floored fraction, and sanity counts.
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
PREDS = f"{REPO}/results/x7/preds.json"
OUT = f"{REPO}/audits/glm53_3_scripts/x7_recompute.json"

TOOLS = ["arima", "ridge", "knn", "gp", "ode_solver", "core_icl"]
SEEDS = ["20261118", "20261119", "20261120", "20261121", "20261122"]
DATASETS = ["tourism_monthly", "m3_monthly", "hospital", "fred_md", "nn5_daily", "cif_2016"]
FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12, "nn5_daily": 7,
          "cif_2016": 12, "m3_monthly": 12}
N_BOOT = 2000
BOOT_SEED = 20261118

# ---- independent implementations -------------------------------------------


def v1(pred, sy):
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    return float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))


def v_old(preds_t, sy):
    """preds_t: dict tool -> np.array (NaN where tool failed)."""
    out = {}
    for t in TOOLS:
        pred = preds_t[t]
        if not np.isfinite(pred).all():
            out[t] = np.nan
            continue
        val1 = v1(pred, sy)
        others = [o for o in TOOLS if o != t]
        agree = 0
        for o in others:
            q = preds_t[o]
            if not np.isfinite(q).all():
                continue
            d = np.abs(pred - q).mean()
            agree += int(d < 0.5)
        out[t] = 0.5 * val1 + 0.5 * (agree / len(others))
    return out


def mase_den(ctx, m):
    y = np.asarray(ctx, dtype=np.float64)
    n = len(y)
    m_eff = min(m, n - 1) if n > 1 else 1
    if n <= m_eff:
        return np.nan
    num = np.abs(y[m_eff:] - y[:-m_eff])
    den = float(num.mean())
    if not np.isfinite(den) or den <= 0:
        return np.nan
    return den


def correctness(w, m):
    y = np.array(w["y"], dtype=np.float64)
    ctx = np.array(w["ctx"], dtype=np.float64)
    den = mase_den(ctx, m)
    out = {}
    if not np.isfinite(den):
        for t in TOOLS:
            out[t] = (np.nan, np.nan)
        return out
    for t in TOOLS:
        p = np.array([np.nan if x is None else x for x in w["preds"][t]], dtype=np.float64)
        mae = np.abs(p - y).mean()
        mase = mae / den
        out[t] = (float(np.clip(1.0 - mase, 0.0, 1.0)), float(1.0 - mase))
    return out


def pearson(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 3 or np.std(x[m]) < 1e-12 or np.std(y[m]) < 1e-12:
        return np.nan
    return float(stats.pearsonr(x[m], y[m])[0])


def main():
    preds = json.load(open(PREDS))
    res = {}
    rng = np.random.default_rng(BOOT_SEED)
    for ds in DATASETS:
        m = FREQ_M[ds]
        ds_rec = preds["datasets"][ds]
        # per-seed rows: v (n_w x n_tools), c_clip, c_unclip, series ids
        per_seed = []
        for seed in SEEDS:
            windows = ds_rec["seeds"][seed]["windows"]
            v_rows, clip_rows, unclip_rows, sids = [], [], [], []
            for w in windows:
                ctx = np.array(w["ctx"], dtype=np.float64)
                preds_t = {t: np.array([np.nan if x is None else x for x in w["preds"][t]],
                                       dtype=np.float64) for t in TOOLS}
                vv = v_old(preds_t, ctx)
                cc = correctness(w, m)
                v_rows.append([vv[t] for t in TOOLS])
                clip_rows.append([cc[t][0] for t in TOOLS])
                unclip_rows.append([cc[t][1] for t in TOOLS])
                sids.append(w["series_idx"])
            per_seed.append({
                "v": np.array(v_rows), "clip": np.array(clip_rows),
                "unclip": np.array(unclip_rows), "sids": np.array(sids, dtype=object),
                "n_windows": len(windows),
            })
        # r per seed and mean r (pooled across windows *within* a seed)
        r_clip = [pearson(s["v"].ravel(), s["clip"].ravel()) for s in per_seed]
        r_unclip = [pearson(s["v"].ravel(), s["unclip"].ravel()) for s in per_seed]
        mean_r_clip = float(np.nanmean(r_clip))
        mean_r_unclip = float(np.nanmean(r_unclip))

        # floored fraction (c_clip == 0) over all windows x tools x seeds
        clip_all = np.concatenate([s["clip"].ravel() for s in per_seed])
        floored = float((clip_all == 0).mean())

        # cluster bootstrap by series, unit = series, resample across pooled rows
        # build series -> row indices map over concatenated (seed, window, tool) rows
        concat_v = np.concatenate([s["v"].ravel() for s in per_seed])
        concat_c = np.concatenate([s["clip"].ravel() for s in per_seed])
        concat_s = np.concatenate([s["sids"] for s in per_seed])
        # extend sids per row: each window has n_tools rows
        row_sid = np.concatenate([np.repeat(s["sids"], len(TOOLS)) for s in per_seed])
        uniq = np.unique(row_sid)
        sid_to_idx = {s: i for i, s in enumerate(uniq)}
        cl = np.array([sid_to_idx[s] for s in row_sid])
        n_clusters = len(uniq)
        boot = []
        for b in range(N_BOOT):
            pick = rng.integers(0, n_clusters, n_clusters)
            # rebuild sampled rows
            idx_lists = []
            for c in pick:
                idx_lists.append(np.where(cl == c)[0])
            idx = np.concatenate(idx_lists)
            boot.append(pearson(concat_v[idx], concat_c[idx]))
        boot = np.array(boot)
        ci = [float(np.nanpercentile(boot, 2.5)), float(np.nanpercentile(boot, 97.5))]

        res[ds] = {
            "r_clip_mean": mean_r_clip,
            "r_clip_per_seed": [float(x) for x in r_clip],
            "r_unclip_mean": mean_r_unclip,
            "ci_clip_boot": ci,
            "floored_frac": floored,
            "n_windows_per_seed": [s["n_windows"] for s in per_seed],
            "n_series": int(n_clusters),
            "n_boot": N_BOOT,
        }
        print(f"{ds}: r_clip={mean_r_clip:+.4f} CI=[{ci[0]:+.4f},{ci[1]:+.4f}] "
              f"r_unclip={mean_r_unclip:+.4f} floored={floored:.3f} "
              f"n_series={n_clusters} n_win={per_seed[0]['n_windows']}", flush=True)

    with open(OUT, "w") as f:
        json.dump(res, f, indent=1)
    print("saved", OUT)


if __name__ == "__main__":
    main()
