"""G53-4 S4b: recompute the P3 corr metric CORRECTLY (mean chosen-tool correctness,
matching src/p3_run_p3.py lines 90-95) for family-prior greedy, cost-only greedy,
V_learn greedy (authors' diag), and oracle. Own implementation from raw preds.
Also: delta-threshold robustness and 'weak verifier' hypothesis quantification.
"""
import json, math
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


BASE = _LQM_ROOT
preds = json.load(open(f"{BASE}/results/gates/g8_preds.json"))
tools = preds["tools"]
costs = np.array([preds["costs"][t] for t in tools], dtype=np.float64)

def collect(split):
    rows = []
    for sname, sdata in preds["seeds"].items():
        for t_idx, task in enumerate(sdata[split]):
            rows.append((sname, task["fam"], t_idx, np.array([task["corr"][t] for t in tools])))
    return rows

train_rows = collect("train")
eval_rows = collect("eval")
print(f"train rows: {len(train_rows)}, eval rows: {len(eval_rows)}")

def eval_policy(pick_fn):
    """pick_fn(sname, fam, Cvec) -> tool index; returns mean chosen correctness."""
    vals = []
    for sname, fam, ti, C in eval_rows:
        t = pick_fn(sname, fam, C)
        vals.append(C[t])
    return float(np.mean(vals)), vals

# family-prior: per (seed, fam) argmax of train-mean correctness
from collections import defaultdict
acc = defaultdict(lambda: np.zeros(len(tools)))
cnt = defaultdict(int)
for sname, fam, ti, C in train_rows:
    acc[(sname, fam)] += C
    cnt[(sname, fam)] += 1
prior_mean = {k: acc[k] / cnt[k] for k in acc}
prior_pick = {k: int(np.argmax(v)) for k, v in prior_mean.items()}

# cost-only policy proxy: per (seed, fam) argmax of train mean (C - w4*cost)
w4 = 0.05
rew = {k: v - w4 * costs for k, v in prior_mean.items()}
cost_pick = {k: int(np.argmax(v)) for k, v in rew.items()}

r_prior, v_prior = eval_policy(lambda s, f, C: prior_pick[(s, f)])
r_cost, v_cost = eval_policy(lambda s, f, C: cost_pick[(s, f)])
r_or, v_or = eval_policy(lambda s, f, C: int(np.argmax(C)))
# trivial family-prior (no seed knowledge): pooled over all seeds
acc2 = defaultdict(lambda: np.zeros(len(tools))); cnt2 = defaultdict(int)
for sname, fam, ti, C in train_rows:
    acc2[fam] += C; cnt2[fam] += 1
prior2 = {f: acc2[f] / cnt2[f] for f in acc2}
pick2 = {f: int(np.argmax(v)) for f, v in prior2.items()}
r_prior_noseed, _ = eval_policy(lambda s, f, C: pick2[f])

diag = json.load(open(f"{BASE}/results/p3/diagnostic_within_task.json"))
r_vlearn = diag["aggregate"]["greedy_argmaxV_corr"]

p3 = json.load(open(f"{BASE}/results/p3/p3_results.json"))
pooled = p3["aggregate"]["pooled"]
w0 = pooled["arms"]["0.0"]["mean_corr"]; w1 = pooled["arms"]["0.1"]["mean_corr"]
orc = pooled["arms"]["oracle"]["mean_corr"]

print("\n=== mean chosen-tool correctness (their corr metric), own recompute ===")
print(f"  family-prior greedy (per seed+fam):      {r_prior:.4f}")
print(f"  family-prior greedy (no seed knowledge): {r_prior_noseed:.4f}")
print(f"  cost-only greedy (per seed+fam):         {r_cost:.4f}")
print(f"  oracle (best per task):                  {r_or:.4f}")
print(f"  authors' trained policy wv=0:            {w0:.4f}")
print(f"  authors' trained policy wv=0.1:          {w1:.4f}")
print(f"  authors' oracle arm:                     {orc:.4f}")
print(f"  V_learn greedy corr (their diag, Pearson of chosen vs best): {r_vlearn:.4f}")

# NOTE: their diagnostic 'greedy_argmaxV_corr' is a Pearson between chosen-tool corr and
# best-tool corr (see diag script), NOT mean chosen corr. We recompute both for prior:
best = [float(np.max(C)) for (_, _, _, C) in eval_rows]
def pearson(a, b):
    a = np.array(a); b = np.array(b)
    return float(np.corrcoef(a, b)[0, 1])
pv = pearson(v_prior, best)
cv = pearson(v_cost, best)
ov = pearson(v_or, best)
print(f"\n=== Pearson(chosen, best) metric (their diag metric) ===")
print(f"  family-prior greedy: {pv:.4f}")
print(f"  cost-only greedy:    {cv:.4f}")
print(f"  oracle:              {ov:.4f}")
print(f"  V_learn (authors):   {r_vlearn:.4f}")
print(f"  instance component of V_learn over family-prior: {r_vlearn - pv:+.4f}")

# their wv=0 policy vs our cost-only greedy proxy
print(f"\n=== routing deltas in mean-corr metric ===")
print(f"  prior-greedy - cost-greedy:        {r_prior - r_cost:+.4f}")
print(f"  authors wv=0.1 - wv=0:             {w1 - w0:+.6f}")
print(f"  authors oracle - wv=0:             {orc - w0:+.4f}")
print(f"  our oracle - cost-greedy:          {r_or - r_cost:+.4f}")
print(f"  family-prior - authors' wv=0:      {r_prior - w0:+.4f}  (policy headroom vs simple prior)")

# delta-threshold robustness of verdict
fam_oracle = {f: p3["aggregate"][f]["deltas"]["oracle"]["mean_delta"] for f in ["AR","GP","NL","ODE","SCM","SW"]}
fam_delta = {f: p3["aggregate"][f]["deltas"]["wv=0.1"]["mean_delta"] for f in ["AR","GP","NL","ODE","SCM","SW"]}
pooled_delta = pooled["deltas"]["wv=0.1"]["mean_delta"]
print(f"\n=== verdict robustness to delta threshold ===")
print(f"  max family delta = {max(fam_delta.values()):.4f}, min family oracle delta = {min(fam_oracle.values()):.4f}")
for thr in [0.001, 0.005, 0.01, 0.02, 0.03, 0.0315, 0.04]:
    confirmed = pooled_delta < thr and any(fam_delta[f] >= thr and p3['aggregate'][f]['r_resid_mean'] >= 0.1 and fam_oracle[f] >= thr for f in fam_delta)
    universal = pooled_delta < thr and all(fam_delta[f] < thr for f in fam_delta) and all(fam_oracle[f] < thr for f in fam_oracle)
    verdict = "P3-CRITERION-CONFIRMED" if confirmed else ("P3-REDUNDANCY-UNIVERSAL" if universal else "P3-INCONCLUSIVE")
    print(f"  delta_thr={thr:.4f}: {verdict}")

# how close is the smallest oracle delta CI lower bound to 0.02?
lo = {f: p3["aggregate"][f]["deltas"]["oracle"]["ci_lo_mean"] for f in fam_oracle}
print(f"\n  oracle delta CI lower bounds: { {k: round(v,4) for k,v in lo.items()} }")

out = {"r_prior": r_prior, "r_prior_noseed": r_prior_noseed, "r_cost": r_cost, "r_or": r_or,
       "w0": w0, "w1": w1, "orc": orc,
       "pearson_prior": pv, "pearson_cost": cv, "pearson_oracle": ov, "r_vlearn": r_vlearn,
       "fam_delta": fam_delta, "fam_oracle": fam_oracle,
       "verdict_robustness": {str(thr): ("P3-CRITERION-CONFIRMED" if (pooled_delta < thr and any(fam_delta[f] >= thr and p3['aggregate'][f]['r_resid_mean'] >= 0.1 and fam_oracle[f] >= thr for f in fam_delta)) else ("P3-REDUNDANCY-UNIVERSAL" if (pooled_delta < thr and all(fam_delta[f] < thr for f in fam_delta) and all(fam_oracle[f] < thr for f in fam_oracle)) else "P3-INCONCLUSIVE")) for thr in [0.001,0.005,0.01,0.02,0.03,0.04]}}
json.dump(out, open(f"{BASE}/audits/glm53_4_scripts/s4_p3_recompute.json", "w"), indent=1)
print("\nsaved -> audits/glm53_4_scripts/s4_p3_recompute.json")
