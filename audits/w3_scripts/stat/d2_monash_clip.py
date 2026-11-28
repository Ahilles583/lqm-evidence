#!/usr/bin/env python3
"""W3-stat D2: does the Monash inversion sign depend on the clip threshold?

Independent reimplementation (no src/ import):
- MASE denominator: in-sample seasonal-naive MAE on ctx (m=12 monthly, m=7 daily),
  m_eff=min(m, n-1), NaN if den<=0 (verified by reading src/x7_metrics.py:53-81).
- V_old = 0.5*V1(range/bounded on ctx) + 0.5*V2(fraction of other tools with
  mean|pred-pred_o| < 0.5); NaN preds -> NaN score (matches np.all behavior).
- c_a = clip(1-MASE, -a, 1) for a in {0 (shipped), 0.5, 2.0} plus unclipped.
- Guard: recomputed r_clip per dataset vs results/x7/x7_results.json r_clip_mean.
- Per dataset: mean over 5 seeds of pooled Pearson r; series-cluster bootstrap
  CI (B=2000, seed 20261118, unit=series) at shipped clip for guard, and
  point r for alternative floors. Also fraction of rows clipped at 0.
Run: python d2_monash_clip.py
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
OUT = os.path.join(REPO, "audits/w3_scripts/stat/d2_monash_clip_out.json")
TOOLS = ["arima", "ridge", "knn", "gp", "ode_solver", "core_icl"]
FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12,
          "nn5_daily": 7, "cif_2016": 12, "m3_monthly": 12}
N_BOOT, BOOT_SEED = 2000, 20261118
FLOORS = {"clip0": 0.0, "clip0.5": -0.5, "clip2": -2.0, "unclip": None}


def mase_den(ctx):
    y = np.asarray(ctx, dtype=np.float64)
    n = len(y)
    m = FREQ_M[DS]
    m_eff = min(m, n - 1) if n > 1 else 1
    if n <= m_eff:
        return np.nan
    den = float(np.abs(y[m_eff:] - y[:-m_eff]).mean())
    return den if np.isfinite(den) and den > 0 else np.nan


def v_old(ctx, preds, tool):
    pred = np.asarray([np.nan if x is None else x for x in preds[tool]], dtype=np.float64)
    if not np.isfinite(pred).all():
        return np.nan
    sy = np.asarray(ctx, dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    agree = 0
    for o in TOOLS:
        if o == tool:
            continue
        po = np.asarray([np.nan if x is None else x for x in preds[o]], dtype=np.float64)
        agree += int(np.abs(pred - po).mean() < 0.5)
    return 0.5 * v1 + 0.5 * agree / (len(TOOLS) - 1)


def boot_ci(S, C, sids, seed=BOOT_SEED):
    rng = np.random.default_rng(seed)
    us = np.unique(sids)
    by = {u: np.where(sids == u)[0] for u in us}
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([by[u] for u in pick])
        ss, cc = S[idx], C[idx]
        if np.std(ss) > 1e-12 and np.std(cc) > 1e-12:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    boots.sort()
    return [boots[int(0.025 * len(boots))], boots[min(int(0.975 * len(boots)), len(boots) - 1)]]


preds = json.load(open(os.path.join(REPO, "results/x7/preds.json")))
ref = json.load(open(os.path.join(REPO, "results/x7/x7_results.json")))
out = {}
print(f"{'dataset':16s} {'r_clip0':>9s} {'guard_dr':>9s} {'clip0 CI':>22s} "
      f"{'r_clip0.5':>9s} {'r_clip2':>9s} {'r_unclip':>9s} {'frac_c=0':>8s} {'frac_c<-.5':>10s}")
for DS in FREQ_M:
    ds = preds["datasets"][DS]
    per_seed = {k: [] for k in FLOORS}
    ci0 = None
    frac0, fracneg, nrows = [], [], 0
    for seed, sd in ds["seeds"].items():
        S, C_raw, sids = [], [], []
        for w in sd["windows"]:
            den = mase_den(w["ctx"])
            if not np.isfinite(den):
                continue
            y = np.asarray(w["y"], dtype=np.float64)
            for t in TOOLS:
                p = np.asarray([np.nan if x is None else x for x in w["preds"][t]], dtype=np.float64)
                mase = float(np.abs(p - y).mean()) / den
                S.append(v_old(w["ctx"], w["preds"], t))
                C_raw.append(1.0 - mase)
                sids.append(w["series_idx"])
        S, C_raw, sids = np.asarray(S), np.asarray(C_raw), np.asarray(sids)
        ok = np.isfinite(S) & np.isfinite(C_raw)
        S, C_raw, sids = S[ok], C_raw[ok], sids[ok]
        nrows += len(S)
        frac0.append(float(np.mean(C_raw <= 0)))
        fracneg.append(float(np.mean(C_raw < -0.5)))
        for name, a in FLOORS.items():
            C = C_raw if a is None else np.clip(C_raw, a, 1.0)
            r = float(stats.pearsonr(S, C)[0])
            per_seed[name].append(r)
            if name == "clip0" and seed == "20261118":
                ci0 = boot_ci(S, C, sids)
    means = {k: float(np.mean(v)) for k, v in per_seed.items()}
    shipped = ref["datasets"][DS]["r_clip_mean"]
    dr = abs(means["clip0"] - shipped)
    out[DS] = {"r_means": means, "per_seed_clip0": per_seed["clip0"],
               "shipped_r_clip_mean": shipped, "guard_abs_dr": dr,
               "ci_clip0_seed20261118": ci0,
               "shipped_ci_seed0": ref["datasets"][DS]["ci_clip_seedwise"][0],
               "frac_c_at_floor0_mean": float(np.mean(frac0)),
               "frac_c_below_-0.5_mean": float(np.mean(fracneg)),
               "n_rows_per_seed_mean": nrows / 5}
    print(f"{DS:16s} {means['clip0']:+9.4f} {dr:9.2e} "
          f"[{ci0[0]:+.4f},{ci0[1]:+.4f}] "
          f"{means['clip0.5']:+9.4f} {means['clip2']:+9.4f} {means['unclip']:+9.4f} "
          f"{np.mean(frac0):8.3f} {np.mean(fracneg):10.3f}")
json.dump(out, open(OUT, "w"), indent=1)
print("saved", OUT)
