#!/usr/bin/env python3
"""POST-HOC diagnostic for P3 (does NOT change pre-registered verdict).
Decomposes verifier predictiveness: within-task tool ranking vs between-task difficulty.
"""
import json, os, sys
import numpy as np
from scipy import stats

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(REPO, "results", "p3")
R = REPO
sys.path.insert(0, os.path.join(REPO, "src"))
from g8_verifiers import build_verifier_dataset, train_learned_verifier, TOOLS

d = json.load(open(os.path.join(R, "results", "gates", "g8_preds.json")))
res = {}
for skey, s in d["seeds"].items():
    seed = int(skey[-1])
    tr, ev = s["train"], s["eval"]
    Xtr, sr, sb, so, Ctr, ftr, ttr = build_verifier_dataset(tr)
    Xev, sre, sbe, soe, Cev, fev, tev = build_verifier_dataset(ev)
    vev = train_learned_verifier(Xtr, Ctr, Xev, seed=seed).reshape(len(ev), len(TOOLS))
    Cev = np.asarray(Cev, dtype=np.float32).reshape(len(ev), len(TOOLS))
    rhos = []
    for i in range(len(ev)):
        if np.std(vev[i]) > 1e-9 and np.std(Cev[i]) > 1e-9:
            rhos.append(stats.spearmanr(vev[i], Cev[i]).statistic)
    mv, mc = vev.mean(1), Cev.mean(1)
    r_between = float(stats.pearsonr(mv, mc)[0])
    chV = vev.argmax(1)
    corrV = float(Cev[np.arange(len(ev)), chV].mean())
    corrOr = float(Cev.max(1).mean())
    res[skey] = {"within_task_spearman_mean": float(np.mean(rhos)),
                 "within_task_spearman_std": float(np.std(rhos)),
                 "between_task_r": r_between,
                 "greedy_argmaxV_corr": corrV, "oracle_corr": corrOr,
                 "frac_tasks_argmaxV_is_best": float(np.mean(chV == Cev.argmax(1)))}
    print(skey, json.dumps(res[skey]), flush=True)
agg = {k: float(np.mean([res[s][k] for s in res])) for k in res["seed0"]}
print("AGG", json.dumps(agg, indent=1), flush=True)
out = {"per_seed": res, "aggregate": agg,
       "note": "POST-HOC diagnostic, does not change pre-registered verdict"}
json.dump(out, open(os.path.join(HERE, "diagnostic_within_task.json"), "w"), indent=1)
print("Saved diagnostic_within_task.json", flush=True)