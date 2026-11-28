#!/usr/bin/env python3
"""W3-stat D3: independent recompute of P1 estimands.

Own implementation (no import of src/ or audits/ code):
- V_old_real per (task,tool) from shipped preds_real.json (formula from
  protocols/p1_replication-protocol.md / paper P1 §2.2, verified against
  src/p1_run_replication.py:21-27 by reading, not importing).
- per-seed Pearson r vs shipped replication.json (guard: max|delta|).
- estimand A: mean of per-seed task-bootstrap CI bounds (recomputed, guard).
- estimand B: pooled cluster bootstrap across all 5 seeds:
    D1 cluster = asset (53 clusters), D2 cluster = (seed, task_id) (750 clusters).
  Guards vs audits/x1_scripts/x1_recompute5_out.json (same seed 20261117, B=2000).
- extra: seed-level t-CI over the 5 per-seed r (df=4) — the interval that
  actually treats seeds as the unit; and D1 two-way asset x seed structure note.
Run: python d3_p1_ci.py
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
OUT = os.path.join(REPO, "audits/w3_scripts/stat/d3_p1_ci_out.json")
N_BOOT, BOOT_SEED = 2000, 20261117


def v_old(rec, tool):
    sy = np.asarray(rec["sy"], dtype=np.float64)
    pred = np.asarray(rec["preds"][tool], dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in rec["preds"] if t != tool]
    agree = sum(int(np.abs(pred - np.asarray(rec["preds"][o], dtype=np.float64)).mean() < 0.5)
                for o in others)
    return 0.5 * v1 + 0.5 * agree / len(others)


def cluster_boot(S, C, cluster, seed=BOOT_SEED, B=N_BOOT):
    rng = np.random.default_rng(seed)
    uc = np.unique(cluster)
    by = {u: np.where(cluster == u)[0] for u in uc}
    boots = []
    for _ in range(B):
        pick = rng.choice(uc, size=len(uc), replace=True)
        idx = np.concatenate([by[u] for u in pick])
        ss, cc = S[idx], C[idx]
        if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    boots.sort()
    return [boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]], len(boots)


def main():
    data = json.load(open(os.path.join(REPO, "results/p1/preds_real.json")))
    rep = json.load(open(os.path.join(REPO, "results/p1/replication.json")))
    x1 = json.load(open(os.path.join(REPO, "audits/x1_scripts/x1_recompute5_out.json")))
    out = {}
    for dom in ["D1", "D2"]:
        seeds = sorted(data["seeds"].keys())
        per_seed_r, per_seed_ci, pool_S, pool_C, pool_cl = [], [], [], [], []
        max_dr = 0.0
        for sk in seeds:
            ev = [r for r in data["seeds"][sk]["eval"] if r["domain"] == dom]
            tools = sorted(ev[0]["preds"].keys())
            S, C, task = [], [], []
            for ti, rec in enumerate(ev):
                for t in tools:
                    s = v_old(rec, t)
                    S.append(s); C.append(rec["corr"][t]); task.append(ti)
                    pool_S.append(s); pool_C.append(rec["corr"][t])
                    pool_cl.append(rec["asset"] if dom == "D1" else f"{sk}:{rec.get('task_id', ti)}")
            S, C = np.asarray(S), np.asarray(C)
            r = float(stats.pearsonr(S, C)[0])
            shipped_r = rep["results"][dom]["per_seed"][sk]["V_old_real"]["r"]
            max_dr = max(max_dr, abs(r - shipped_r))
            ci, nb = cluster_boot(S, C, np.asarray(task))
            per_seed_r.append(r); per_seed_ci.append(ci)
        S, C, cl = np.asarray(pool_S), np.asarray(pool_C), np.asarray(pool_cl)
        r_pooled = float(stats.pearsonr(S, C)[0])
        ci_pooled, nb = cluster_boot(S, C, cl)
        mean_lo = float(np.mean([c[0] for c in per_seed_ci]))
        mean_hi = float(np.mean([c[1] for c in per_seed_ci]))
        agg = rep["results"][dom]["aggregate"]["V_old_real"]
        # seed-level t interval (unit = seed, df=4)
        rs = np.asarray(per_seed_r)
        tci = stats.t.interval(0.95, df=len(rs) - 1, loc=rs.mean(),
                               scale=stats.sem(rs, ddof=1))
        key = "D1_pooled_asset_cluster" if dom == "D1" else "D2_pooled_task_cluster"
        ref = x1[key]
        out[dom] = {
            "n_seeds": len(seeds), "n_rows_pooled": len(S),
            "n_clusters_pooled": int(len(np.unique(cl))),
            "guard_max_abs_dr_per_seed_vs_shipped": max_dr,
            "per_seed_r": per_seed_r,
            "per_seed_ci_recomputed": per_seed_ci,
            "mean_of_per_seed_ci_bounds_recomputed": [mean_lo, mean_hi],
            "mean_of_per_seed_ci_bounds_shipped": [agg["ci_lo_mean"], agg["ci_hi_mean"]],
            "shipped_mean_r": agg["mean_r"], "recomputed_mean_r": float(rs.mean()),
            "shipped_std_r_ddof0": agg["std_r"], "recomputed_std_r_ddof0": float(rs.std()),
            "pooled_r": r_pooled, "pooled_cluster_ci": ci_pooled, "n_boot_valid": nb,
            "x1_reference": ref,
            "pooled_r_abs_diff_vs_x1": abs(r_pooled - ref["r"]),
            "seed_level_t_ci_df4": [float(tci[0]), float(tci[1])],
        }
        o = out[dom]
        print(f"== {dom} ==")
        print(f" guard max|dr| per-seed vs shipped: {max_dr:.3e}")
        print(f" per-seed r: {[round(x,6) for x in per_seed_r]}")
        print(f" A) mean of per-seed CI bounds (recomputed): [{mean_lo:.6f}, {mean_hi:.6f}]")
        print(f"    shipped ci_lo_mean/ci_hi_mean:           [{agg['ci_lo_mean']:.6f}, {agg['ci_hi_mean']:.6f}]")
        print(f" B) pooled cluster CI ({o['n_clusters_pooled']} clusters, {len(S)} rows): "
              f"r={r_pooled:.6f} CI [{ci_pooled[0]:.6f}, {ci_pooled[1]:.6f}]")
        print(f"    X1 reference: r={ref['r']:.6f} CI [{ref['ci95'][0]:.6f}, {ref['ci95'][1]:.6f}] "
              f"|dr|={o['pooled_r_abs_diff_vs_x1']:.2e}")
        print(f" C) seed-level t-CI (df=4): [{tci[0]:.6f}, {tci[1]:.6f}] "
              f"width={tci[1]-tci[0]:.4f} vs A width={mean_hi-mean_lo:.4f} "
              f"vs B width={ci_pooled[1]-ci_pooled[0]:.4f}")
    json.dump(out, open(OUT, "w"), indent=1)
    print("saved", OUT)


if __name__ == "__main__":
    main()
