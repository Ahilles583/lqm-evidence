#!/usr/bin/env python3
"""G53-2 §1.4a: BOOT_SEED sharing across arms. corr_stats() seeds its bootstrap
rng with the same constant 20261117 for every arm/seed/domain -> identical
resample indices. Demonstrate: compute CI95 for two perfectly correlated arms
(V_old_real and itself + tiny noise) — CIs are near-identical by construction.
More useful: quantify how much of the difference in CI bounds between two arms
comes from shared resampling. Simpler check: the CI of V_old_real on D1 seed0
from shipped json vs my recompute with a DIFFERENT bootstrap seed — if the CI
shifts, the seed choice matters little (2000 reps); the real issue is cross-arm
comparisons. We recompute the D1 seed0 V_old_real bootstrap CI with 5 different
boot seeds and report the spread of the bounds."""
import json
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


R = _LQM_ROOT
d = json.load(open(R + "/results/p1/preds_real.json"))
rep = json.load(open(R + "/results/p1/replication.json"))

def v_old(rec, tool):
    sy = np.array(rec["sy"]); pred = np.array(rec["preds"][tool])
    lo, hi = sy.min() - 3*sy.std(), sy.max() + 3*sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in sorted(rec["preds"]) if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others)
    return 0.5*v1 + 0.5*agree/len(others)

ev = [r for r in d["seeds"]["seed0"]["eval"] if r["domain"] == "D1"]
S, C, tid = [], [], []
for ti, rec in enumerate(ev):
    for tool in sorted(rec["preds"]):
        S.append(v_old(rec, tool)); C.append(rec["corr"][tool]); tid.append(ti)
S, C, tid = np.array(S), np.array(C), np.array(tid)

shipped_ci = rep["results"]["D1"]["per_seed"]["seed0"]["V_old_real"]["ci95_task_bootstrap"]
print(f"shipped CI (BOOT_SEED=20261117): [{shipped_ci[0]:+.4f}, {shipped_ci[1]:+.4f}]")

utids = np.unique(tid)
by_task = {t: np.where(tid == t)[0] for t in utids}
for bseed in (20261117, 1, 42, 777, 20261119):
    rng = np.random.default_rng(bseed)
    boots = []
    for _ in range(2000):
        pick = rng.choice(utids, size=len(utids), replace=True)
        idx = np.concatenate([by_task[t] for t in pick])
        ss, cc = S[idx], C[idx]
        if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    boots.sort()
    lo, hi = boots[int(0.025*len(boots))], boots[int(0.975*len(boots))-1]
    print(f"boot_seed={bseed}: CI [{lo:+.4f}, {hi:+.4f}]  (r={stats.pearsonr(S, C)[0]:+.4f})")
