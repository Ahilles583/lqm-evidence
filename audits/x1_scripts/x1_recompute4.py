#!/usr/bin/env python3
"""X1 audit part 4: P3-style decomposition applied to P1's V_old + selection utility.
Q1: how much of pooled r(V_old, correctness) is BETWEEN-task (difficulty) vs
    WITHIN-task (tool ranking, the deployment-relevant part)?
Q2: does selecting the tool by V_old within a task actually pick a WORSE tool
    than random selection (MASE-based utility)?
Q3: is V2 (agreement) mostly an indicator of flat/degenerate predictions?"""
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
PREDS = os.path.join(REPO, "results/p1/preds_real.json")
OUT = os.path.join(REPO, "audits/x1_scripts/x1_recompute4_out.json")

def v_old(rec, tool):
    sy = np.array(rec["sy"], dtype=np.float64)
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in rec["preds"] if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o], dtype=np.float64)).mean() < 0.5) for o in others)
    return 0.5 * v1 + 0.5 * agree / len(others)

def main():
    data = json.load(open(PREDS))
    out = {}
    for dom in ["D1", "D2"]:
        seeds = {}
        for skey, sdata in data["seeds"].items():
            ev = [r for r in sdata["eval"] if r["domain"] == dom]
            tools = sorted(ev[0]["preds"].keys())
            # rows
            S, C, task = [], [], []
            flat = []  # pred std as fraction of support std (flatness)
            for ti, rec in enumerate(ev):
                sy_std = float(np.std(rec["sy"]))
                for t in tools:
                    S.append(v_old(rec, t)); C.append(rec["corr"][t]); task.append(ti)
                    p = np.array(rec["preds"][t], dtype=np.float64)
                    flat.append(float(np.std(p) / (sy_std + 1e-9)))
            S, C, task = np.array(S), np.array(C), np.array(task)
            flat = np.array(flat)
            # within-task centering
            Sm, Cm = S.copy(), C.copy()
            for ti in np.unique(task):
                m = task == ti
                Sm[m] -= Sm[m].mean(); Cm[m] -= Cm[m].mean()
            r_within = float(stats.pearsonr(Sm, Cm)[0])
            # between-task: task means
            tmean_S = np.array([S[task == t].mean() for t in np.unique(task)])
            tmean_C = np.array([C[task == t].mean() for t in np.unique(task)])
            r_between = float(stats.pearsonr(tmean_S, tmean_C)[0])
            # covariance decomposition (like p3_parent_cov_decomposition)
            cov_pooled = float(np.cov(S, C, ddof=1)[0, 1])
            cov_between = float(np.cov(tmean_S, tmean_C, ddof=1)[0, 1])
            cov_within = cov_pooled - cov_between * (len(np.unique(task)) / len(S))  # approx
            # selection utility: pick argmax V_old within task vs random pick vs argmin
            rng = np.random.default_rng(0)
            u_vmax, u_rand, u_vmin, u_best = [], [], [], []
            for ti in np.unique(task):
                m = np.where(task == ti)[0]
                if len(m) < len(tools): continue
                c = C[m]
                if len(set(c)) < 2: continue
                u_vmax.append(c[np.argmax(S[m])])
                u_vmin.append(c[np.argmin(S[m])])
                u_rand.append(float(np.mean(rng.choice(c, size=len(c), replace=False))))
                u_best.append(float(np.max(c)))
            seeds[skey] = {
                "r_pooled": float(stats.pearsonr(S, C)[0]),
                "r_within_centered": r_within,
                "r_between_taskmeans": r_between,
                "between_share_of_cov": float(cov_between / cov_pooled),
                "util_select_argmax_Vold": float(np.mean(u_vmax)),
                "util_random": float(np.mean(u_rand)),
                "util_select_argmin_Vold": float(np.mean(u_vmin)),
                "util_oracle_best": float(np.mean(u_best)),
                "n_tasks_util": len(u_vmax),
                "corr_V2_flatness": float(stats.spearmanr(S, flat)[0]),
            }
            print(dom, skey, json.dumps({k: round(v, 4) if isinstance(v, float) else v
                                          for k, v in seeds[skey].items()}))
        out[dom] = seeds
    json.dump(out, open(OUT, "w"), indent=1)

if __name__ == "__main__":
    main()
