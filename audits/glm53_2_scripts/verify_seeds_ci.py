#!/usr/bin/env python3
"""G53-2 §6: seeds=5 sufficiency.
1) per-seed r for V_old_real D1/D2 from replication.json; t-test vs 0;
2) pooled rows across seeds (own recompute of V_old_real r on all 5x eval rows pooled);
3) proper meta-analysis-style CI: Fisher z of mean r with std over seeds; also
   cluster bootstrap over assets for D1 (conservative, accounts cross-seed correlation)."""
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
rep = json.load(open(R + "/results/p1/replication.json"))
d = json.load(open(R + "/results/p1/preds_real.json"))

def v_old(rec, tool):
    sy = np.array(rec["sy"]); pred = np.array(rec["preds"][tool])
    lo, hi = sy.min() - 3*sy.std(), sy.max() + 3*sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in sorted(rec["preds"]) if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others)
    return 0.5*v1 + 0.5*agree/len(others)

print("=== per-seed r (shipped) ===")
for dom in ("D1", "D2"):
    rs = [rep["results"][dom]["per_seed"][f"seed{i}"]["V_old_real"]["r"] for i in range(5)]
    t, p = stats.ttest_1samp(rs, 0)
    print(f"{dom}: per-seed r = {[round(x,3) for x in rs]}; mean {np.mean(rs):+.4f}; t={t:.2f} p={p:.2e}")

print("\n=== pooled across seeds (own recompute, 265/750 x 5-6 tool rows) ===")
for dom in ("D1", "D2"):
    S, C, A, T = [], [], [], []
    for si in range(5):
        for rec in [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == dom]:
            for tool in sorted(rec["preds"]):
                S.append(v_old(rec, tool)); C.append(rec["corr"][tool])
                A.append(rec.get("asset", f"task{rec.get('task_id')}")); T.append(si)
    S, C = np.array(S), np.array(C)
    r_pool = stats.pearsonr(S, C)
    print(f"{dom}: pooled r = {r_pool[0]:+.4f} (p={r_pool.pvalue:.1e}, n={len(S)} rows)")

    # cluster bootstrap over assets (D1) / tasks (D2), resampling clusters with replacement
    A = np.array(A)
    rng = np.random.default_rng(123)
    ua = np.unique(A)
    boots = []
    by_a = {a: np.where(A == a)[0] for a in ua}
    for _ in range(2000):
        pick = rng.choice(ua, size=len(ua), replace=True)
        idx = np.concatenate([by_a[a] for a in pick])
        if np.std(S[idx]) > 1e-9 and np.std(C[idx]) > 1e-9:
            boots.append(stats.pearsonr(S[idx], C[idx])[0])
    boots.sort()
    lo, hi = boots[int(0.025*len(boots))], boots[int(0.975*len(boots))-1]
    print(f"    asset/task-cluster bootstrap CI95: [{lo:+.4f}, {hi:+.4f}] (clusters={len(ua)})")
    print(f"    shipped headline CI: [{rep['results'][dom]['aggregate']['V_old_real']['ci_lo_mean']:+.4f}, {rep['results'][dom]['aggregate']['V_old_real']['ci_hi_mean']:+.4f}] (mean of per-seed CIs)")
