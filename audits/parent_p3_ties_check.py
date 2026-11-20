#!/usr/bin/env python3
"""Parent audit (Sol6.2 finding): frac_best_exact counts a task as 'best'
only when argmax(V) hits the FIRST argmax index of C (np.argmax tie-break).
Quantify how many tasks have tied best tools and whether tie-aware counting
changes frac-best. Reads shipped g8_preds.json; retrains V_learn exactly as
src/p3_diagnostic_within_task.py (same seed logic). No verdict change.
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
    Xtr, _, _, _, Ctr, _, _ = build_verifier_dataset(tr)
    Xev, _, _, _, Cev, _, _ = build_verifier_dataset(ev)
    vev = train_learned_verifier(Xtr, Ctr, Xev, seed=seed).reshape(len(ev), len(TOOLS))
    Cev = np.asarray(Cev, dtype=np.float32).reshape(len(ev), len(TOOLS))
    chV = vev.argmax(1)
    best = Cev.max(1)
    n_tied = (Cev == best[:, None]).sum(1)
    pick = Cev[np.arange(len(ev)), chV]
    strict = float(np.mean(chV == Cev.argmax(1)))
    tie_aware = float(np.mean(pick == best))
    out[skey] = {
        "n_tasks": int(len(ev)),
        "frac_tasks_with_tied_best": float(np.mean(n_tied > 1)),
        "frac_best_strict_first_argmax": strict,
        "frac_best_tie_aware": tie_aware,
        "delta": tie_aware - strict,
    }
    print(skey, json.dumps(out[skey]))
agg = {k: float(np.mean([out[s][k] for s in out])) for k in
       ["frac_tasks_with_tied_best", "frac_best_strict_first_argmax", "frac_best_tie_aware", "delta"]}
print("aggregate", json.dumps(agg))
json.dump({"per_seed": out, "aggregate": agg,
           "source": "results/gates/g8_preds.json; strict rule src/p3_diagnostic_within_task.py:37 and audits/x3_scripts/x3_probes.py:162"},
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "parent_p3_ties_check.json"), "w"), indent=1)
print("OK")
