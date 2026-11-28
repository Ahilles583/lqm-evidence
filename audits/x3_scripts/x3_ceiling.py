#!/usr/bin/env python3
"""X3 audit: best-tool ceiling decomposition (dogma 4).

Is 57% best-tool accuracy a LOW ceiling, or are the remaining 43% near-ties
where several tools are within eps of the best? Also: regret distribution of
the V-router, and oracle regret structure.
"""
import json, os, sys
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
sys.path.insert(0, os.path.join(REPO, "src"))
from g8_verifiers import build_verifier_dataset, train_learned_verifier

d8 = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
rows = []
for skey in ["seed0", "seed1", "seed2"]:
    seed = int(skey[-1])
    tr, ev = d8["seeds"][skey]["train"], d8["seeds"][skey]["eval"]
    Xtr, *_ , Ctr, _, _ = build_verifier_dataset(tr)
    Xev, *_ , Cev, fev, _ = build_verifier_dataset(ev)
    vev = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xev, seed=seed).reshape(len(ev), 6)
    C = np.asarray(Cev).reshape(len(ev), 6)
    chV = vev.argmax(1)
    best = C.argmax(1)
    Csorted = np.sort(C, axis=1)
    regret = Csorted[:, -1] - C[np.arange(len(ev)), chV]
    n_within_005 = (C >= (Csorted[:, -1] - 0.05)[:, None]).sum(1)
    n_within_002 = (C >= (Csorted[:, -1] - 0.02)[:, None]).sum(1)
    rows.append({
        "frac_best_exact": float((chV == best).mean()),
        "mean_regret": float(regret.mean()),
        "median_regret": float(np.median(regret)),
        "p90_regret": float(np.percentile(regret, 90)),
        "frac_regret_le_002": float((regret <= 0.02).mean()),
        "frac_regret_le_005": float((regret <= 0.05).mean()),
        "mean_n_tools_within_005_of_best": float(n_within_005.mean()),
        "mean_n_tools_within_002_of_best": float(n_within_002.mean()),
        "mean_bestC": float(Csorted[:, -1].mean()),
        "mean_2ndC": float(Csorted[:, -2].mean()),
    })
    print(skey, json.dumps(rows[-1]))

agg = {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}
print("AGG:", json.dumps(agg, indent=1))
json.dump({"per_seed": rows, "aggregate": agg},
          open(os.path.join(REPO, "audits", "x3_scripts", "x3_ceiling.json"), "w"), indent=1)
print("saved x3_ceiling.json")
