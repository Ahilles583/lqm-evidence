#!/usr/bin/env python3
"""Parent independent verification of X7 (protocol freeze clause).

Recomputes headline r(V_old_real, c_clip/c_unclip) per dataset from raw
preds.json with a SEPARATE implementation:
- V_old_real re-derived from the g8 DEFINITION (read from source, not imported):
  V1 = all(pred in [min-3sd, max+3sd]) and all(|pred|<1e3);
  V2 = fraction of other tools with mean|pred-other| < 0.5; V = 0.5*V1+0.5*V2.
- MASE denominator: in-sample seasonal-naive MAE on context, m_eff=min(m,n-1).
- Pearson via covariance formula (not scipy.stats.pearsonr).
- Series-cluster bootstrap 2000, seed 20261118, same resampling convention
  (rng.choice over unique series ids) but independent code path.
Also audits: V2 activity share, c_clip floor share, per-seed determinism.
"""
import json, os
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


REPO = _LQM_ROOT
TOOLS = ["arima", "ridge", "knn", "gp", "ode_solver", "core_icl"]
SEEDS = ["20261118", "20261119", "20261120", "20261121", "20261122"]
FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12,
          "nn5_daily": 7, "cif_2016": 12, "m3_monthly": 12}
N_BOOT, BOOT_SEED = 2000, 20261118


def pearson(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    xm, ym = x - x.mean(), y - y.mean()
    den = np.sqrt((xm * xm).sum() * (ym * ym).sum())
    return float((xm * ym).sum() / den) if den > 0 else np.nan


def v_old_row(ctx, preds):
    """preds: dict tool -> np.array. Returns dict tool -> score."""
    lo, hi = ctx.min() - 3 * ctx.std(), ctx.max() + 3 * ctx.std()
    out = {}
    for t in TOOLS:
        p = preds[t]
        if not np.isfinite(p).all():
            out[t] = np.nan
            continue
        v1 = float(bool(np.all((p >= lo) & (p <= hi)) and np.all(np.abs(p) < 1e3)))
        agree = 0
        for o in TOOLS:
            if o == t:
                continue
            q = preds[o]
            if not np.isfinite(q).all():
                continue  # NaN diff -> not < 0.5, matches int(False)
            agree += int(np.abs(p - q).mean() < 0.5)
        out[t] = 0.5 * v1 + 0.5 * agree / (len(TOOLS) - 1)
    return out


def correctness_row(ctx, y, preds, m):
    n = len(ctx)
    m_eff = min(m, n - 1) if n > 1 else 1
    clip, unc = {}, {}
    if n <= m_eff:
        return {t: np.nan for t in TOOLS}, {t: np.nan for t in TOOLS}
    den = np.abs(ctx[m_eff:] - ctx[:-m_eff]).mean()
    if not np.isfinite(den) or den <= 0:
        return {t: np.nan for t in TOOLS}, {t: np.nan for t in TOOLS}
    for t in TOOLS:
        p = preds[t]
        mae = np.abs(p - y).mean()  # NaN propagates
        mase = mae / den
        clip[t] = float(np.clip(1.0 - mase, 0.0, 1.0))
        unc[t] = float(1.0 - mase)
    return clip, unc


def cluster_boot(v, c, sids, n_boot=N_BOOT, seed=BOOT_SEED):
    ok = np.isfinite(v) & np.isfinite(c)
    v, c, sids = v[ok], c[ok], sids[ok]
    if len(v) < 3 or np.std(v) < 1e-12 or np.std(c) < 1e-12:
        return np.nan, (np.nan, np.nan), np.nan
    r = pearson(v, c)
    rng = np.random.default_rng(seed)
    us = np.unique(sids)
    groups = [np.where(sids == s)[0] for s in us]
    gmap = dict(zip(us, groups))
    boots = []
    for _ in range(n_boot):
        pick = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([gmap[s] for s in pick])
        vv, cc = v[idx], c[idx]
        if np.std(vv) > 1e-12 and np.std(cc) > 1e-12:
            boots.append(pearson(vv, cc))
    boots = np.sort(np.array(boots))
    lo = float(boots[int(0.025 * len(boots))])
    hi = float(boots[min(int(0.975 * len(boots)), len(boots) - 1)])
    p_ge0 = float((boots >= 0).mean())
    return r, (lo, hi), p_ge0


def main():
    preds = json.load(open(os.path.join(REPO, "results", "x7", "preds.json")))
    child = json.load(open(os.path.join(REPO, "results", "x7", "x7_results.json")))
    report = {}
    for ds, m in FREQ_M.items():
        drec = preds["datasets"][ds]
        per_seed_clip, per_seed_unc = [], []
        v2_active = 0; n_rows = 0; floor_rows = 0
        pooled_v, pooled_c, pooled_s = [], [], []
        for seed in SEEDS:
            wins = drec["seeds"][seed]["windows"]
            V, C, U, S = [], [], [], []
            for w in wins:
                ctx = np.array(w["ctx"], float)
                y = np.array(w["y"], float)
                pp = {t: np.array([np.nan if x is None else x for x in w["preds"][t]], float)
                      for t in TOOLS}
                vo = v_old_row(ctx, pp)
                cc, uu = correctness_row(ctx, y, pp, m)
                for t in TOOLS:
                    V.append(vo[t]); C.append(cc[t]); U.append(uu[t])
                    S.append(w["series_idx"])
                    n_rows += 1
                    if np.isfinite(vo[t]) and vo[t] > 0.5 - 1e-9 and vo[t] < 0.5 + 1e-9:
                        pass
                    if np.isfinite(vo[t]) and (vo[t] % 0.5) > 1e-9:
                        v2_active += 1  # score not in {0, 0.5, 1.0} => V2 fractional
                    if np.isfinite(cc[t]) and cc[t] == 0.0:
                        floor_rows += 1
            V, C, U, S = map(np.array, (V, C, U, S))
            ok = np.isfinite(V) & np.isfinite(C) & np.isfinite(U)
            per_seed_clip.append(pearson(V[ok], C[ok]))
            per_seed_unc.append(pearson(V[ok], U[ok]))
            pooled_v.append(V); pooled_c.append(C); pooled_s.append(S)
        v = np.concatenate(pooled_v); c = np.concatenate(pooled_c); s = np.concatenate(pooled_s)
        r_pool, ci_pool, p_ge0 = cluster_boot(v, c, s)
        ch = child["datasets"][ds]
        report[ds] = {
            "parent_r_clip_mean": float(np.mean(per_seed_clip)),
            "child_r_clip_mean": ch["r_clip_mean"],
            "delta_clip": float(np.mean(per_seed_clip) - ch["r_clip_mean"]),
            "parent_r_unclip_mean": float(np.mean(per_seed_unc)),
            "child_r_unclip_mean": ch["r_unclip_mean"],
            "delta_unclip": float(np.mean(per_seed_unc) - ch["r_unclip_mean"]),
            "parent_pooled_r": r_pool, "parent_pooled_ci": list(ci_pool),
            "child_pooled_ci": ch["ci_clip_pooled_across_seeds"],
            "parent_boot_p_ge0": p_ge0, "child_boot_p_ge0": ch["boot_p_one_sided_r_ge_0"],
            "v2_fractional_share": v2_active / max(n_rows, 1),
            "c_clip_zero_share": floor_rows / max(n_rows, 1),
            "n_rows_per_seed_x6": n_rows // len(SEEDS),
        }
        print(f"{ds}: parent r_clip={np.mean(per_seed_clip):+.4f} (child {ch['r_clip_mean']:+.4f}, "
              f"d={report[ds]['delta_clip']:+.2e}) | r_unclip={np.mean(per_seed_unc):+.4f} "
              f"(child {ch['r_unclip_mean']:+.4f}) | pooledCI=[{ci_pool[0]:+.4f},{ci_pool[1]:+.4f}] "
              f"| V2frac={report[ds]['v2_fractional_share']:.3f} floor={report[ds]['c_clip_zero_share']:.3f}",
              flush=True)
    # Holm on parent p-values
    order = sorted(FREQ_M, key=lambda d: report[d]["parent_boot_p_ge0"])
    holm, prev = {}, 0.0
    for i, ds in enumerate(order):
        adj = max(prev, min(1.0, (6 - i) * report[ds]["parent_boot_p_ge0"]))
        holm[ds] = adj; prev = adj
    n_sig = sum(1 for ds in FREQ_M
                if holm[ds] < 0.05 and report[ds]["parent_r_clip_mean"] < 0)
    n_pos_or_ci0 = sum(1 for ds in FREQ_M
                       if not (report[ds]["parent_r_clip_mean"] < 0
                               and report[ds]["parent_pooled_ci"][1] < 0))
    verdict = ("INVERSION-REPLICATES" if n_sig >= 4 else
               "INVERSION-NOT-REPLICATED" if n_pos_or_ci0 >= 4 else "MIXED")
    flips = sum(1 for ds in FREQ_M
                if np.sign(report[ds]["parent_r_clip_mean"]) != np.sign(report[ds]["parent_r_unclip_mean"]))
    out = {"per_dataset": report, "parent_holm": holm,
           "parent_verdict": verdict, "n_holm_sig_inversion": n_sig,
           "n_pos_or_ci0": n_pos_or_ci0, "n_sign_flips": flips,
           "child_verdict": child["verdict"]["verdict"]}
    with open(os.path.join(REPO, "audits", "parent_x7_check.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\nPARENT VERDICT:", verdict, f"(sig {n_sig}/6, pos-or-ci0 {n_pos_or_ci0}/6, flips {flips})")
    print("CHILD VERDICT:", child["verdict"]["verdict"])
    maxd = max(abs(report[ds]["delta_clip"]) for ds in FREQ_M)
    print(f"max |parent-child| r_clip delta = {maxd:.2e}")


if __name__ == "__main__":
    main()
