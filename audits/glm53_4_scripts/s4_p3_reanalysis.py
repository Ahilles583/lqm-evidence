"""G53-4 S4: independent re-analysis of P3 from raw g8_preds.json.

1. Recompute pooled Pearson r of V_learn vs correctness from raw preds (own verifier-free path:
   we cannot retrain their MLP; instead we bound the family-prior share directly).
2. Compute family-prior predictor (train-mean correctness per fam x tool) and its greedy
   argmax corr on eval; compare with V_learn greedy corr from diagnostic_within_task.json.
3. Decompose the greedy-corr gap: how much of V_learn's eval corr is achievable by a
   family-prior constant + task-feature-free policy.
4. Robustness of the verdict to delta: for which thresholds would the verdict change?
5. Effect of weak verifiers: simulate 'verifier = family-prior' policy vs cost-only.
"""
import json, math, random
import statistics as st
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
seeds = preds["seeds"]
tools = preds["tools"]

def collect(split):
    """Return list of rows: (fam, task_idx, {tool: correctness}, cost of chosen etc.)"""
    rows = []
    for sname, sdata in seeds.items():
        for t_idx, task in enumerate(sdata[split]):
            rows.append((sname, task["fam"], t_idx, {t: task["corr"][t] for t in tools}))
    return rows

train_rows = collect("train")
eval_rows = collect("eval")
print(f"train rows: {len(train_rows)}, eval rows: {len(eval_rows)}")

# 1) family-prior predictor: train-mean correctness per (seed, fam, tool)
from collections import defaultdict
acc = defaultdict(list)
for sname, fam, ti, c in train_rows:
    for t in tools:
        acc[(sname, fam, t)].append(c[t])
prior = {k: sum(v) / len(v) for k, v in acc.items()}

# 2) greedy policies on eval
def corr_of_choices(choices):
    """choices: list of (task, tool). corr between correctness of chosen tool and best-possible."""
    xs = [c for (_, _, _, c, _) in choices]
    # each entry: (sname, fam, ti, cvec, chosen)
    got = [c[t] for (s, f, ti, c, t) in choices]
    best = [max(c.values()) for (s, f, ti, c, t) in choices]
    # pearson
    n = len(got)
    mx, my = sum(got) / n, sum(best) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(got, best))
    vx = sum((a - mx) ** 2 for a in got)
    vy = sum((b - my) ** 2 for b in best)
    return cov / math.sqrt(vx * vy) if vx > 0 and vy > 0 else float("nan")

def greedy_prior():
    ch = []
    for sname, fam, ti, c in eval_rows:
        t_star = max(tools, key=lambda t: prior[(sname, fam, t)])
        ch.append((sname, fam, ti, c, t_star))
    return ch

def greedy_cost_only():
    costs = preds["costs"]
    # cost-only policy trained by them is an MLP; approximate by per-(fam) argmax of train mean(C - w4*cost)
    w4 = 0.05
    tr = defaultdict(lambda: defaultdict(list))
    for sname, fam, ti, c in train_rows:
        for t in tools:
            tr[(sname, fam)][t].append(c[t] - w4 * costs[t])
    pick = {}
    for k, d in tr.items():
        pick[k] = max(d, key=lambda t: sum(d[t]) / len(d[t]))
    ch = []
    for sname, fam, ti, c in eval_rows:
        ch.append((sname, fam, ti, c, pick[(sname, fam)]))
    return ch

def greedy_best_tool():
    ch = [(s, f, ti, c, max(c, key=c.get)) for (s, f, ti, c) in eval_rows]
    return ch

r_prior = corr_of_choices(greedy_prior())
r_cost = corr_of_choices(greedy_cost_only())
r_best = corr_of_choices(greedy_best_tool())
# V_learn greedy corr from authors' diagnostic (mean of 3 seeds)
diag = json.load(open(f"{BASE}/results/p3/diagnostic_within_task.json"))
r_vlearn = diag["aggregate"]["greedy_argmaxV_corr"]
print(f"\nGreedy argmax corr on eval (own recompute):")
print(f"  family-prior (train-mean C per fam x tool): {r_prior:.4f}")
print(f"  cost-only proxy (train argmax C - w4*cost):  {r_cost:.4f}")
print(f"  oracle (best tool per task):                 {r_best:.4f}")
print(f"  V_learn greedy (authors' diag):              {r_vlearn:.4f}")
print(f"  instance-component of V_learn over prior:    {r_vlearn - r_prior:+.4f}")

# 3) verifier-vs-prior: what if the verifier WERE the family prior (r_within 0.802)?
#    Its routing value would be identical to prior-greedy => the +0.021 instance gap is the only
#    possible source of utility. Compare with the actual measured wv=0.1 delta (+0.0004).
p3 = json.load(open(f"{BASE}/results/p3/p3_results.json"))
pooled = p3["aggregate"]["pooled"]
print(f"\nP3 measured: wv=0 corr {pooled['arms']['0.0']['mean_corr']:.4f}, wv=0.1 corr {pooled['arms']['0.1']['mean_corr']:.4f}, delta {pooled['deltas']['wv=0.1']['mean_delta']:+.6f}")
print(f"Upper bound of verifier-routing value if V = family-prior exactly: {r_prior - r_cost:+.4f} (vs cost-only proxy)")

# 4) verdict robustness to delta threshold
fam_oracle = {f: p3["aggregate"][f]["deltas"]["oracle"]["mean_delta"] for f in ["AR","GP","NL","ODE","SCM","SW"]}
fam_delta = {f: p3["aggregate"][f]["deltas"]["wv=0.1"]["mean_delta"] for f in ["AR","GP","NL","ODE","SCM","SW"]}
pooled_delta = p3["aggregate"]["pooled"]["deltas"]["wv=0.1"]["mean_delta"]
maxfam = max(fam_delta.values())
minorc = min(fam_oracle.values())
print(f"\nDelta-threshold robustness: max family delta = {maxfam:.4f}; min family oracle delta = {minorc:.4f}")
for thr in [0.005, 0.01, 0.02, 0.03, 0.04]:
    confirmed = pooled_delta < thr and any(fam_delta[f] >= thr and p3['aggregate'][f]['r_resid_mean'] >= 0.1 and fam_oracle[f] >= thr for f in fam_delta)
    universal = pooled_delta < thr and all(fam_delta[f] < thr for f in fam_delta) and all(fam_oracle[f] < thr for f in fam_oracle)
    verdict = "P3-CRITERION-CONFIRMED" if confirmed else ("P3-REDUNDANCY-UNIVERSAL" if universal else "P3-INCONCLUSIVE")
    print(f"  delta_thr={thr:.3f}: verdict={verdict}")

# 5) Weak-verifier hypothetical: verifier with only family-prior knowledge
#    -> routing delta would equal (prior-greedy - cost-only) in corr terms
print(f"\nHypothetical 'verifier = family-prior': routing value = {r_prior - r_cost:+.4f} in corr; measured V_learn delta = {pooled_delta:+.6f}")
print("=> V_learn instance component (+{:.4f} greedy corr) delivers ~{:.4f} of routing corr; the rest is absorbed by the policy collapsing to prior".format(r_vlearn - r_prior, pooled_delta))
