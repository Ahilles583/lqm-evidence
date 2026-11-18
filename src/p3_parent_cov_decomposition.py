#!/usr/bin/env python3
"""Parent independent recheck: covariance decomposition of pooled verifier corr.
Cov(V,C) = Cov(task-mean V, task-mean C) + E[within-task Cov].
Reports between-task share of covariance and of r^2. Does NOT modify any results.
"""
import json, os, sys
import numpy as np
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
from g8_verifiers import build_verifier_dataset, train_learned_verifier, TOOLS

d = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
out = {}
for skey, s in d["seeds"].items():
    seed = int(skey[-1])
    tr, ev = s["train"], s["eval"]
    Xtr, sr, sb, so, Ctr, ftr, ttr = build_verifier_dataset(tr)
    Xev, sre, sbe, soe, Cev, fev, tev = build_verifier_dataset(ev)
    vev = train_learned_verifier(Xtr, Ctr, Xev, seed=seed).reshape(len(ev), len(TOOLS))
    Cev = np.asarray(Cev, dtype=np.float64).reshape(len(ev), len(TOOLS))
    V = vev.astype(np.float64)
    vf, cf = V.ravel(), Cev.ravel()
    cov_total = float(np.cov(vf, cf, ddof=0)[0, 1])
    mv, mc = V.mean(1), Cev.mean(1)
    cov_between = float(np.cov(mv, mc, ddof=0)[0, 1])
    # within: mean of per-task covariances
    cov_within = float(np.mean([np.cov(V[i], Cev[i], ddof=0)[0, 1] for i in range(len(ev))]))
    r_pooled = float(np.corrcoef(vf, cf)[0, 1])
    r_between = float(np.corrcoef(mv, mc)[0, 1])
    # within-task centered correlation + variance shares (parent addition)
    Vc = V - V.mean(1, keepdims=True); Cc = Cev - Cev.mean(1, keepdims=True)
    r_within = float(np.corrcoef(Vc.ravel(), Cc.ravel())[0, 1])
    out[skey] = {
        "cov_total": cov_total, "cov_between": cov_between, "cov_within_mean": cov_within,
        "between_share_of_cov": cov_between / cov_total,
        "r_pooled": r_pooled, "r_between": r_between,
        "r_within_centered": r_within,
        "varV_between_share": float(V.mean(1).var() / V.ravel().var()),
        "varC_between_share": float(Cev.mean(1).var() / Cev.ravel().var()),
        "r2_ratio": r_between**2 / r_pooled**2,
        "additivity_check": abs(cov_total - (cov_between + cov_within)),
    }
    print(skey, json.dumps(out[skey]), flush=True)
agg = {k: float(np.mean([out[s][k] for s in out])) for k in out["seed0"]}
print("AGG", json.dumps(agg, indent=1))
json.dump({"per_seed": out, "aggregate": agg,
           "note": "parent recheck of between-task share; law of total covariance"},
          open(os.path.join(REPO, "results", "p3", "parent_cov_decomposition.json"), "w"), indent=1)
