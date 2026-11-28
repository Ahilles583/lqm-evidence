#!/usr/bin/env python3
"""X7 step 4+5: verifiers, metrics, series-cluster bootstrap, Holm-Bonferroni.

Per protocol (fixed):
- V_old_real = 0.5*V1 + 0.5*V2 via IMPORT of g8_verifiers.v_old_real_scores (not reimplemented).
  g8 expects records with keys preds/sy; we adapt per-window records: sy = context y.
  g8's TOOLS list matches ours exactly (arima, ridge, knn, gp, ode_solver, core_icl).
- V_ref = reference-model residual score (arima p=3), as in P1 (p1_run_replication.v_ref).
- V_learn: MLP 64-64 as in P1, features WITHOUT tool-identity channels (X3 leak fix),
  reference model = AR(p=5) (differs from all six tools; arima tool uses p<=3).
- c_clip = clip(1 - MASE, 0, 1); c_unclip = 1 - MASE (MASE denominator: seasonal-naive
  m=12 monthly, m=7 daily; in-sample naive on context).
- r(d,m) = mean over 5 seeds of Pearson(V, c_m) pooled across eval windows.
- Bootstrap 2000, seed 20261118, resampling unit = SERIES (cluster).
- Holm-Bonferroni on the 6 primary (clipped) CIs at alpha=0.05.
- Decision rule: H1 if >=4/6 datasets r(d,clip)<0 with Holm-adjusted CI excluding 0;
  H0 if >=4/6 CI includes 0 or r>0; else MIXED.
"""
import importlib.util
import json, os, sys, time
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
OUT = os.path.join(REPO, "results", "x7")
PROTO_PY = os.path.join(REPO, "src", "p1_run_replication.py")
sys.path.insert(0, os.path.join(REPO, "src"))

# import g8 verifiers module (b2_tools import is guarded)
spec = importlib.util.spec_from_file_location("g8_verifiers", os.path.join(REPO, "src", "g8_verifiers.py"))
try:
    g8 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(g8)
    HAVE_G8 = True
except Exception as e:
    print("g8 import failed:", e)
    HAVE_G8 = False

import p1_run_replication as p1  # arima_ref, v_ref, train_learned (P1 implementations)

TOOLS = ["arima", "ridge", "knn", "gp", "ode_solver", "core_icl"]
SEEDS = ["20261118", "20261119", "20261120", "20261121", "20261122"]
DATASETS = ["tourism_monthly", "hospital", "fred_md", "nn5_daily", "cif_2016", "m3_monthly"]
FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12, "nn5_daily": 7,
          "cif_2016": 12, "m3_monthly": 12}
N_BOOT = 2000
BOOT_SEED = 20261118
ALPHA = 0.05


# ------------- MASE -------------

def mase_denominator(ctx, m):
    """In-sample seasonal-naive MAE on the context window."""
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


def correctness(rec_window, m):
    y = np.array(rec_window["y"], dtype=np.float64)
    ctx = np.array(rec_window["ctx"], dtype=np.float64)
    den = mase_denominator(ctx, m)
    out = {}
    if not np.isfinite(den):
        for t in TOOLS:
            out[t] = (np.nan, np.nan)
        return out
    for t in TOOLS:
        p = np.array([np.nan if x is None else x for x in rec_window["preds"][t]], dtype=np.float64)
        mae = np.abs(p - y).mean()  # NaNs stay NaN -> failure recorded, not dropped
        mase = mae / den
        out[t] = (float(np.clip(1.0 - mase, 0.0, 1.0)), float(1.0 - mase))
    return out


# ------------- V_learn features (NO tool identity) -------------

def window_feats(ctx, pred, ref_p5):
    """P1-style features minus tool-identity channels. Reference = AR(p=5)."""
    y = np.asarray(ctx, dtype=np.float64)
    v = np.asarray(pred, dtype=np.float64)
    scale = np.std(y) + 1e-6
    last = y[-1]
    base = [
        float(len(y)),
        float(y.mean() / scale), float(y.std() / scale),
        float((y[-1] - y.mean()) / scale),              # last displacement
        float((y[-1] - y[0]) / scale),                  # trend
        float(np.mean(np.diff(y)) / scale),             # mean drift
        float(np.abs(np.diff(y)).mean() / scale),       # roughness
        float(pred_mean := v.mean() / scale),
        float(v.std() / scale),
        float(np.abs(v - last).mean() / scale),         # pred vs last value
        float(np.abs(v - ref_p5).mean() / scale),       # pred vs AR(5) reference
        float((v > y.max()).mean()), float((v < y.min()).mean()),
        float(np.abs(v[-1] - v[0]) / scale),            # pred internal trend
    ]
    return base


def arima_p5(ctx, H):
    return p1.arima_ref(np.column_stack([np.arange(len(ctx))]), np.asarray(ctx, dtype=np.float64),
                        np.column_stack([np.arange(len(ctx), len(ctx) + H)]), p=5)


def v_learn_dataset(ds_rec, m):
    """Train V_learn on SUPPORT-series windows, predict on EVAL windows.
    Series-disjoint by construction (support/eval split is by series).
    Returns dict seed -> array of scores aligned with eval windows."""
    pass  # implemented in main loop (needs support windows from preds.json: we stored
    # support windows? NO - preds.json holds eval windows only. Support rows built here
    # from data files, mirroring window construction with the same split seed.


def build_support_rows(ds, ds_rec, m):
    """Rebuild support windows (same construction as x7_run_tools) and produce
    (features, correctness) rows for V_learn training."""
    data = json.load(open(os.path.join(REPO, "data", "monash", ds, f"{ds}.json")))
    sers = []
    for tg in data["series"]:
        y = np.array([np.nan if x is None else float(x) for x in tg], dtype=np.float64)
        fin = np.where(np.isfinite(y))[0]
        if len(y) < 24 or len(fin) < 24:
            continue
        y2 = y[fin[0]:fin[-1] + 1]
        # linear interp internal NaNs
        idx = np.arange(len(y2)); good = np.isfinite(y2)
        if not good.all():
            y2 = np.interp(idx, idx[good], y2[good])
        sers.append(y2)
    sers = sers[:60]
    rng = np.random.default_rng(20261118)
    perm = rng.permutation(len(sers))
    n_sup = int(0.7 * len(sers))
    sup_idx = sorted(perm[:n_sup])
    L, H = 48, 12
    rows, corr = [], []
    from x7_run_tools import t_arima, t_ridge, t_knn, t_gp, t_ode_solver, t_core_icl, run_tool
    for i in sup_idx:
        y = sers[i]
        LL = L if len(y) >= L + H else max(12, len(y) // 3)
        if LL < 12 or len(y) < LL + H:
            continue
        start = LL
        # use ONE window per support series (the last) to bound cost; features identical
        starts = list(range(LL, len(y) - H + 1, H))
        if not starts:
            continue
        start = starts[-1]
        ctx, fut = y[start - LL:start], y[start:start + H]
        den = mase_denominator(ctx, m)
        ref = arima_p5(ctx, H)
        support_pool = None  # core_icl on support: use analog pool of OTHER support series
        pool = []
        for j in sup_idx:
            if j == i:
                continue
            yj = sers[j]
            LLj = L if len(yj) >= L + H else max(12, len(yj) // 3)
            if len(yj) >= LLj + H:
                cut = len(yj) - H
                pool.append((yj[cut - LLj:cut], yj[cut:cut + H]))
        for t in TOOLS:
            if t == "core_icl":
                out, fail = run_tool("core_icl", ctx, H, pool)
            else:
                out, fail = run_tool(t, ctx, H, None)
            v = np.asarray(out, dtype=np.float64)
            v = np.where(np.isfinite(v), v, np.nan)
            if fail or not np.isfinite(v).all():
                continue  # failures: not dropped globally, but unusable as feature rows
            if not np.isfinite(den):
                continue
            mae = np.abs(v - fut).mean()
            mase = mae / den
            c = float(np.clip(1.0 - mase, 0.0, 1.0))
            rows.append(window_feats(ctx, v, ref))
            corr.append(c)
    return np.array(rows, dtype=np.float64), np.array(corr, dtype=np.float64)


def cluster_boot_ci(scores, corrs, series_ids, n_boot=N_BOOT, seed=BOOT_SEED):
    """Series-cluster bootstrap of Pearson r; returns (lo, hi) 95% CI and r."""
    scores = np.asarray(scores, dtype=np.float64)
    corrs = np.asarray(corrs, dtype=np.float64)
    sids = np.asarray(series_ids)
    mask = np.isfinite(scores) & np.isfinite(corrs)
    scores, corrs, sids = scores[mask], corrs[mask], sids[mask]
    if len(scores) < 3 or np.std(scores) < 1e-12 or np.std(corrs) < 1e-12:
        return np.nan, (np.nan, np.nan)
    r = float(stats.pearsonr(scores, corrs)[0])
    rng = np.random.default_rng(seed)
    us = np.unique(sids)
    by_s = {s: np.where(sids == s)[0] for s in us}
    boots = []
    for _ in range(n_boot):
        pick = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([by_s[s] for s in pick])
        ss, cc = scores[idx], corrs[idx]
        if np.std(ss) > 1e-12 and np.std(cc) > 1e-12:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    if len(boots) < 100:
        return r, (np.nan, np.nan)
    boots.sort()
    lo = boots[int(0.025 * len(boots))]
    hi = boots[min(int(0.975 * len(boots)), len(boots) - 1)]
    return r, (float(lo), float(hi))


def v_ref_scores_for_windows(windows):
    """V_ref via p1.v_ref with reference = p1.arima_ref (AR p=3), as in P1."""
    out = []
    for w in windows:
        ctx = np.array(w["ctx"], dtype=np.float64)
        qx = np.column_stack([np.arange(len(ctx), len(ctx) + len(w["y"]))])
        sx = np.column_stack([np.arange(len(ctx))])
        rec = {"preds": {t: np.array([np.nan if x is None else x for x in w["preds"][t]])
                         for t in TOOLS},
               "sy": ctx, "sx": sx, "qx": qx}
        ref = p1.arima_ref(sx, ctx, qx, p=3)
        row = []
        for t in TOOLS:
            try:
                row.append(p1.v_ref(rec, t, ref))
            except Exception:
                row.append(np.nan)
        out.append(row)
    return out  # n_windows x n_tools


def v_old_scores_for_windows(windows):
    """V_old_real via g8_verifiers.v_old_real_scores (imported). rec: preds + sy."""
    out = []
    for w in windows:
        ctx = np.array(w["ctx"], dtype=np.float64)
        preds = {t: np.array([np.nan if x is None else x for x in w["preds"][t]]) for t in TOOLS}
        rec = {"preds": preds, "sy": ctx}
        row = []
        for t in TOOLS:
            try:
                row.append(float(g8.v_old_real_scores(rec, t)))
            except Exception:
                row.append(np.nan)
        out.append(row)
    return out


def main():
    t0 = time.time()
    preds = json.load(open(os.path.join(OUT, "preds.json")))
    results = {"config": {"n_boot": N_BOOT, "boot_seed": BOOT_SEED, "alpha": ALPHA,
                          "metrics": ["clip", "unclip"], "primary": "clip",
                          "g8_verifiers_imported": HAVE_G8},
               "datasets": {}}
    per_ds = {}
    for ds in DATASETS:
        m = FREQ_M[ds]
        ds_rec = preds["datasets"][ds]
        seed_r = {"clip": [], "unclip": [], "V_learn": [], "V_ref": []}
        seed_ci = {"clip": []}
        v_learn_by_seed = {}
        all_scores = {"V_old_real": [], "V_ref": [], "V_learn": []}
        all_corr = {"clip": [], "unclip": []}
        all_sids = []
        # support rows for V_learn (trained per seed)
        Xsup, Csup = build_support_rows(ds, ds_rec, m)
        for seed in SEEDS:
            windows = ds_rec["seeds"][seed]["windows"]
            corr_rows = []
            for w in windows:
                cc = correctness(w, m)
                corr_rows.append(cc)
            # arrays: n_windows x n_tools
            c_clip = np.array([[cc[t][0] for t in TOOLS] for cc in corr_rows])
            c_unclip = np.array([[cc[t][1] for t in TOOLS] for cc in corr_rows])
            v_old = np.array(v_old_scores_for_windows(windows))
            v_ref = np.array(v_ref_scores_for_windows(windows))
            # V_learn: features per window/tool, trained on support rows
            Xev_rows = []
            ev_keep = []
            for wi, w in enumerate(windows):
                ctx = np.array(w["ctx"], dtype=np.float64)
                ref = arima_p5(ctx, len(w["y"]))
                for ti, t in enumerate(TOOLS):
                    v = np.array([np.nan if x is None else x for x in w["preds"][t]], dtype=np.float64)
                    if w["fail"].get(t) or not np.isfinite(v).all():
                        continue
                    Xev_rows.append(window_feats(ctx, v, ref))
                    ev_keep.append((wi, ti))
            Xev = np.array(Xev_rows, dtype=np.float64) if Xev_rows else np.zeros((0, 14))
            seed_i = int(seed[-1])
            if len(Xsup) > 20 and len(Xev) > 0:
                v_learn_ev = p1.train_learned(Xsup, Csup, Xev, epochs=400, seed=seed_i)
            else:
                v_learn_ev = np.full(len(Xev), np.nan)
            # align V_learn back to (window, tool) grid
            v_learn_grid = np.full(c_clip.shape, np.nan)
            for (wi, ti), s in zip(ev_keep, v_learn_ev):
                v_learn_grid[wi, ti] = float(s)
            # pool per seed
            flat = lambda a: a.reshape(-1)
            ok = np.isfinite(flat(v_old)) & np.isfinite(flat(c_clip)) & np.isfinite(flat(c_unclip))
            sids = np.repeat([w["series_idx"] for w in windows], len(TOOLS))
            r_clip, ci_clip = cluster_boot_ci(flat(v_old)[ok], flat(c_clip)[ok], sids[ok])
            r_unc = float(stats.pearsonr(flat(v_old)[ok], flat(c_unclip)[ok])[0]) if ok.sum() > 3 else np.nan
            # V_ref and V_learn pooled r (clip) for control
            okr = np.isfinite(flat(v_ref)) & np.isfinite(flat(c_clip))
            r_vref = float(stats.pearsonr(flat(v_ref)[okr], flat(c_clip)[okr])[0]) if okr.sum() > 3 else np.nan
            okl = np.isfinite(flat(v_learn_grid)) & np.isfinite(flat(c_clip))
            r_vlearn = float(stats.pearsonr(flat(v_learn_grid)[okl], flat(c_clip)[okl])[0]) if okl.sum() > 3 else np.nan
            r_vlearn_unc = float(stats.pearsonr(flat(v_learn_grid)[okl], flat(c_unclip)[okl])[0]) if okl.sum() > 3 else np.nan
            seed_r["clip"].append(r_clip); seed_ci["clip"].append(ci_clip)
            seed_r["unclip"].append(r_unc)
            seed_r["V_learn"].append(r_vlearn); seed_r["V_ref"].append(r_vref)
            v_learn_by_seed[seed] = {"r_clip": r_vlearn, "r_unclip": r_vlearn_unc,
                                     "n_support_rows": int(len(Xsup)), "n_eval_rows": int(okl.sum())}
            print(f"[{time.time()-t0:.0f}s] {ds} {seed}: r_clip={r_clip:+.4f} ci={ci_clip} "
                  f"r_unclip={r_unc:+.4f} Vlearn={r_vlearn:+.3f} Vref={r_vref:+.3f}", flush=True)
            all_scores["V_old_real"].append(flat(v_old)); all_scores["V_ref"].append(flat(v_ref))
            all_scores["V_learn"].append(flat(v_learn_grid))
            all_corr["clip"].append(flat(c_clip)); all_corr["unclip"].append(flat(c_unclip))
            all_sids.append(sids)
        per_ds[ds] = {
            "n_windows_per_seed": ds_rec["seeds"][SEEDS[0]]["n_windows"],
            "n_eval_series": ds_rec["n_eval_series"],
            "r_clip_mean": float(np.mean(seed_r["clip"])),
            "r_clip_seeds": [float(x) for x in seed_r["clip"]],
            "ci_clip_seedwise": [[float(a), float(b)] for a, b in seed_ci["clip"]],
            "r_unclip_mean": float(np.mean(seed_r["unclip"])),
            "r_unclip_seeds": [float(x) for x in seed_r["unclip"]],
            "r_V_ref_mean": float(np.mean(seed_r["V_ref"])),
            "r_V_learn_mean": float(np.mean(seed_r["V_learn"])),
            "v_learn_by_seed": v_learn_by_seed,
            "mase_m": m,
        }
        results["datasets"][ds] = per_ds[ds]
        with open(os.path.join(OUT, "x7_results.json"), "w") as f:
            json.dump(results, f, indent=1)
    # pooled (across seeds) cluster bootstrap for headline CI (protocol: r = mean over seeds;
    # CI: series-cluster bootstrap on pooled windows across seeds)
    for ds in DATASETS:
        m = FREQ_M[ds]
        ds_rec = preds["datasets"][ds]
        v_all, c_all, s_all = [], [], []
        for seed in SEEDS:
            windows = ds_rec["seeds"][seed]["windows"]
            v_old = np.array(v_old_scores_for_windows(windows))
            corr_rows = [correctness(w, m) for w in windows]
            c_clip = np.array([[cc[t][0] for t in TOOLS] for cc in corr_rows])
            v_all.append(v_old.reshape(-1)); c_all.append(c_clip.reshape(-1))
            s_all.append(np.repeat([w["series_idx"] for w in windows], len(TOOLS)))
        v = np.concatenate(v_all); c = np.concatenate(c_all); s = np.concatenate(s_all)
        ok = np.isfinite(v) & np.isfinite(c)
        r_pool, ci_pool = cluster_boot_ci(v[ok], c[ok], s[ok])
        results["datasets"][ds]["r_clip_pooled_across_seeds"] = float(r_pool)
        results["datasets"][ds]["ci_clip_pooled_across_seeds"] = [float(ci_pool[0]), float(ci_pool[1])]
        results["datasets"][ds]["n_rows_pooled"] = int(ok.sum())
        print(f"{ds}: pooled r_clip={r_pool:+.4f} CI=[{ci_pool[0]:+.4f}, {ci_pool[1]:+.4f}] n={ok.sum()}", flush=True)

    # Holm-Bonferroni on 6 primary clipped tests
    # test per dataset: H0: r >= 0 vs H1: r < 0; p-value from cluster bootstrap:
    # p = fraction of bootstrap r >= 0 (one-sided); Holm adjusts and compares to CI exclusion of 0.
    pvals = {}
    for ds in DATASETS:
        m = FREQ_M[ds]
        ds_rec = preds["datasets"][ds]
        # recompute bootstrap distribution once for p-value (same seed -> same resamples)
        v_all, c_all, s_all = [], [], []
        for seed in SEEDS:
            windows = ds_rec["seeds"][seed]["windows"]
            v_old = np.array(v_old_scores_for_windows(windows))
            corr_rows = [correctness(w, m) for w in windows]
            c_clip = np.array([[cc[t][0] for t in TOOLS] for cc in corr_rows])
            v_all.append(v_old.reshape(-1)); c_all.append(c_clip.reshape(-1))
            s_all.append(np.repeat([w["series_idx"] for w in windows], len(TOOLS)))
        v = np.concatenate(v_all); c = np.concatenate(c_all); s = np.concatenate(s_all)
        ok = np.isfinite(v) & np.isfinite(c)
        v, c, s = v[ok], c[ok], s[ok]
        rng = np.random.default_rng(BOOT_SEED)
        us = np.unique(s)
        by_s = {x: np.where(s == x)[0] for x in us}
        boots = []
        for _ in range(N_BOOT):
            pick = rng.choice(us, size=len(us), replace=True)
            idx = np.concatenate([by_s[x] for x in pick])
            ss, cc2 = v[idx], c[idx]
            if np.std(ss) > 1e-12 and np.std(cc2) > 1e-12:
                boots.append(float(stats.pearsonr(ss, cc2)[0]))
        boots = np.array(boots)
        pvals[ds] = float((boots >= 0).mean())
        results["datasets"][ds]["boot_p_one_sided_r_ge_0"] = pvals[ds]
        results["datasets"][ds]["boot_r_median"] = float(np.median(boots))
    # Holm
    order = sorted(DATASETS, key=lambda d: pvals[d])
    holm = {}
    m_tests = len(DATASETS)
    prev = 0.0
    for i, ds in enumerate(order):
        adj = min(1.0, (m_tests - i) * pvals[ds])
        adj = max(adj, prev)  # monotonicity
        prev = adj
        holm[ds] = float(adj)
    results["holm_adjusted_p_one_sided"] = holm
    # Holm-adjusted CIs: shift CI by (r - r_adj)? Protocol: "Decision rule uses Holm-adjusted CIs".
    # Implementation: dataset counts as inversion-supporting if Holm-adjusted one-sided p < 0.05
    # (equivalent to CI excluding 0 after adjustment) AND r < 0.
    n_support = 0
    for ds in DATASETS:
        r = results["datasets"][ds]["r_clip_mean"]
        adj_p = holm[ds]
        sig = adj_p < ALPHA and r < 0
        results["datasets"][ds]["holm_significant_inversion"] = bool(sig)
        n_support += int(sig)
    # decision rule
    n_ci0_or_pos = 0
    for ds in DATASETS:
        r = results["datasets"][ds]["r_clip_mean"]
        ci = results["datasets"][ds]["ci_clip_pooled_across_seeds"]
        if not (r < 0 and np.isfinite(ci[0]) and np.isfinite(ci[1]) and (ci[1] < 0 or ci[0] > 0)):
            n_ci0_or_pos += 1
        else:
            if ci[1] < 0:  # negative CI
                pass
    n_neg_ci = 0
    for ds in DATASETS:
        r = results["datasets"][ds]["r_clip_mean"]
        ci = results["datasets"][ds]["ci_clip_pooled_across_seeds"]
        if r < 0 and np.isfinite(ci[1]) and ci[1] < 0:
            n_neg_ci += 1
    # H1: >=4/6 datasets r<0 with Holm-adjusted CI excluding 0
    h1_count = sum(1 for ds in DATASETS if results["datasets"][ds]["holm_significant_inversion"])
    if h1_count >= 4:
        verdict = "INVERSION-REPLICATES"
    elif n_ci0_or_pos >= 4:
        verdict = "INVERSION-NOT-REPLICATED"
    else:
        verdict = "MIXED"
    results["verdict"] = {"verdict": verdict, "n_holm_significant_inversion": h1_count,
                          "n_neg_ci": n_neg_ci, "n_ci0_or_pos": n_ci0_or_pos}
    # metric sensitivity: sign flips clip vs unclip
    flips = 0
    for ds in DATASETS:
        rc = results["datasets"][ds]["r_clip_mean"]
        ru = results["datasets"][ds]["r_unclip_mean"]
        if np.sign(rc) != np.sign(ru):
            flips += 1
    results["metric_sensitivity"] = {"n_sign_flips_clip_vs_unclip": flips}
    with open(os.path.join(OUT, "x7_results.json"), "w") as f:
        json.dump(results, f, indent=1)
    print("\nVERDICT:", verdict, f"(holm-sig {h1_count}/6, neg-CI {n_neg_ci}/6, ci0-or-pos {n_ci0_or_pos}/6, flips {flips})")
    print(f"saved {OUT}/x7_results.json total {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
