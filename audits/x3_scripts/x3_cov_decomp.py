#!/usr/bin/env python3
"""X3 audit: independent covariance decomposition + policy choice analysis.

1. Reproduce V_learn scores per seed (same code path as parent scripts).
2. Independent decomposition Cov(V,C) = Cov(mean V, mean C) + E[within Cov]
   implemented WITHOUT reusing p3_parent_cov_decomposition.py, with BOTH
   clustering variants: (a) by task row (300 eval tasks), (b) by (fam) —
   6 clusters, and (c) by (fam x task) which equals (a).
3. Check within-task r vs. what a policy that USES V would achieve:
   simulate policy choice = argmax( C - w4*cost + wv*V ) on eval — i.e. what
   a perfectly-trained point-estimate policy would pick given the SAME reward.
4. Choice-overlap: fraction of eval tasks where trained policy choice
   (wv=0 vs wv=0.1, retrained) coincides; and argmax-V vs argmax-reward.
"""
import json, os, sys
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
sys.path.insert(0, os.path.join(REPO, "src"))
from g8_verifiers import build_verifier_dataset, train_learned_verifier, TOOLS
from b2_tools import COSTS

d = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
costs = np.array([COSTS[t] for t in TOOLS], dtype=np.float64)

out = {}
for skey in ["seed0", "seed1", "seed2"]:
    seed = int(skey[-1])
    tr, ev = d["seeds"][skey]["train"], d["seeds"][skey]["eval"]
    Xtr, *_ , Ctr, ftr, _ = build_verifier_dataset(tr)
    Xev, *_ , Cev, fev, tev = build_verifier_dataset(ev)
    vev = train_learned_verifier(Xtr, Ctr, Xev, seed=seed).reshape(len(ev), len(TOOLS))
    C = np.asarray(Cev, dtype=np.float64).reshape(len(ev), len(TOOLS))
    V = vev.astype(np.float64)
    n, nt = V.shape

    # ---- (a) task-level clustering (as parent) ----
    vf, cf = V.ravel(), C.ravel()
    cov_total = np.cov(vf, cf, ddof=0)[0, 1]
    mv, mc = V.mean(1), C.mean(1)
    cov_between = np.cov(mv, mc, ddof=0)[0, 1]
    cov_within = float(np.mean([np.cov(V[i], C[i], ddof=0)[0, 1] for i in range(n)]))
    # independent identity check
    cov_within_alt = cov_total - cov_between
    Vc = V - V.mean(1, keepdims=True); Cc = C - C.mean(1, keepdims=True)
    r_within = float(np.corrcoef(Vc.ravel(), Cc.ravel())[0, 1])

    # ---- (b) fam-level clustering (6 clusters) ----
    fams = sorted(set(fev))
    # fev is per (task, tool) row (1800 rows); task fam is fev reshaped by tool-major rows
    fam_task = np.array([fev[i * nt] for i in range(n)])  # fam per task row
    mvf = np.array([V[fam_task == f].mean() for f in fams])
    mcf = np.array([C[fam_task == f].mean() for f in fams])
    # weights = cluster sizes
    ns = np.array([(fam_task == f).sum() for f in fams], dtype=np.float64)
    cov_between_fam = float(np.cov(mvf, mcf, aweights=ns / ns.sum(), ddof=0)[0, 1])
    # within-fam: mean over clusters of Cov within (task-major rows)
    cov_within_fam = 0.0
    for f in fams:
        m = fam_task == f
        Vf, Cf = V[m], C[m]
        # within-fam = between-task(within fam) + within-task
        cov_within_fam += np.mean([(np.cov(Vf[i], Cf[i], ddof=0)[0, 1]) for i in range(m.sum())]) * m.sum()
    cov_within_fam /= n
    between_share_fam = cov_between_fam / cov_total

    # ---- (2) what a reward-following policy would choose ----
    w4 = 0.05
    res_pol = {}
    for wv in [0.0, 0.05, 0.1, 0.2]:
        R = C - w4 * costs[None, :] + wv * V
        ch = R.argmax(1)
        corr = C[np.arange(n), ch].mean()
        res_pol[f"wv={wv}"] = {"corr": float(corr), "cost": float(costs[ch].mean()),
                               "choice": ch.tolist()}
    # argmax V
    chV = V.argmax(1)
    corrV = float(C[np.arange(n), chV].mean())
    chOr = C.argmax(1)
    corrOr = float(C[np.arange(n), chOr].mean())

    # choice overlap between wv=0 and wv>0 reward-argmax policies
    ov01 = float(np.mean(np.array(res_pol["wv=0.0"]["choice"]) == np.array(res_pol["wv=0.1"]["choice"])))
    ov02 = float(np.mean(np.array(res_pol["wv=0.0"]["choice"]) == np.array(res_pol["wv=0.2"]["choice"])))
    # overlap argmaxV vs reward wv=0.2
    ovV2 = float(np.mean(chV == np.array(res_pol["wv=0.2"]["choice"])))

    out[skey] = {
        "cov_total": float(cov_total), "cov_between_task": float(cov_between),
        "cov_within_task": float(cov_within), "cov_within_task_alt": float(cov_within_alt),
        "between_share_of_cov_task": float(cov_between / cov_total),
        "r_within_centered": r_within,
        "between_share_of_cov_fam": float(between_share_fam),
        "reward_argmax": {k: {kk: vv for kk, vv in v.items() if kk != "choice"} for k, v in res_pol.items()},
        "greedy_argmaxV_corr": corrV, "oracle_corr": corrOr,
        "frac_argmaxV_best": float(np.mean(chV == chOr)),
        "overlap_wv0_wv01": ov01, "overlap_wv0_wv02": ov02,
        "overlap_argmaxV_reward_wv02": ovV2,
    }
    print(skey, json.dumps({k: v for k, v in out[skey].items() if k != "reward_argmax"}), flush=True)
    print("  reward_argmax corr:", {k: round(v["corr"], 4) for k, v in res_pol.items()}, flush=True)

agg = {}
for k in out["seed0"]:
    if k == "reward_argmax":
        agg[k] = {kk: float(np.mean([out[s][k][kk]["corr"] for s in out])) for kk in out["seed0"][k]}
    else:
        try:
            agg[k] = float(np.mean([out[s][k] for s in out]))
        except Exception:
            pass
print("AGG", json.dumps(agg, indent=1))
json.dump({"per_seed": out, "aggregate": agg},
          open(os.path.join(REPO, "audits", "x3_scripts", "x3_cov_decomp.json"), "w"), indent=1)
print("saved x3_cov_decomp.json")
