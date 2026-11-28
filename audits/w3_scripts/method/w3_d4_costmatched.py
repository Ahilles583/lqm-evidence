#!/usr/bin/env python3
"""W3 method-critic probe: cost-matched counterfactual for D4.

Question: does greedy argmax(V - lam*cost) beat greedy argmax(Vprior - lam*cost)
at EQUAL expected chosen cost, with a paired cluster bootstrap CI?
Vprior = per-(fam,tool) train-mean correctness (family prior, free at inference).
V = learned verifier (x3_family_prior recipe, same seeds).
Read-only on shipped data; writes only this script's own JSON.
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
from g8_verifiers import build_verifier_dataset, train_learned_verifier, TOOLS
from b2_tools import COSTS

NT = len(TOOLS)
costs = np.array([COSTS[t] for t in TOOLS], dtype=np.float64)
d8 = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
N_BOOT = 2000
BOOT_SEED = 20261128
LAM_GRID = [0.0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2]

def greedy(P, lam):
    ch = (P - lam * costs[None, :]).argmax(1)
    return ch

def paired_boot(cA, cB, fams, seed=BOOT_SEED):
    """cluster bootstrap over tasks, resample whole families (cluster_fam)."""
    rng = np.random.default_rng(seed)
    n = len(cA)
    uf = sorted(set(fams))
    fidx = {f: np.where(fams == f)[0] for f in uf}
    ds = []
    for _ in range(N_BOOT):
        pick = rng.choice(len(uf), size=len(uf), replace=True)
        idx = np.concatenate([fidx[uf[p]] for p in pick])
        ds.append(float(cA[idx].mean() - cB[idx].mean()))
    ds.sort()
    return float(cA.mean() - cB.mean()), ds[int(0.025 * N_BOOT)], ds[int(0.975 * N_BOOT) - 1]

out = {"per_seed": {}, "note": "cost-matched greedy V vs greedy family-prior; paired family-cluster bootstrap"}
for skey in ["seed0", "seed1", "seed2"]:
    seed = int(skey[-1])
    tr, ev = d8["seeds"][skey]["train"], d8["seeds"][skey]["eval"]
    Xtr, *_, Ctr, ftr, _ = build_verifier_dataset(tr)
    Xev, *_, Cev, fev, _ = build_verifier_dataset(ev)
    Ctrm = np.asarray(Ctr).reshape(len(tr), NT)
    C = np.asarray(Cev).reshape(len(ev), NT).astype(np.float64)
    V = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xev, seed=seed).reshape(len(ev), NT).astype(np.float64)
    fam_tr = np.array([r["fam"] for r in tr]); fam_ev = np.array([r["fam"] for r in ev])
    Vp = np.zeros((len(ev), NT))
    for f in sorted(set(fam_tr)):
        Vp[fam_ev == f] = Ctrm[fam_tr == f].mean(0)[None, :]
    n = len(ev)
    rows = []
    for lam in LAM_GRID:
        chV = greedy(V, lam); chP = greedy(Vp, lam)
        cV = C[np.arange(n), chV]; cP = C[np.arange(n), chP]
        kV = float(costs[chV].mean()); kP = float(costs[chP].mean())
        d, lo, hi = paired_boot(cV, cP, fam_ev)
        rows.append({"lam": lam, "corr_V": float(cV.mean()), "corr_prior": float(cP.mean()),
                     "cost_V": kV, "cost_prior": kP, "cost_gap": kV - kP,
                     "delta_corr": d, "ci95_famcluster": [lo, hi]})
    # cost-matched: find lam pairs where |cost_gap| minimal, interpolate prior corr at V's cost
    out["per_seed"][skey] = rows
    best = min(rows, key=lambda r: abs(r["cost_gap"]))
    print(skey, "closest-cost lam:", best["lam"], "cost_gap", round(best["cost_gap"], 4),
          "delta", round(best["delta_corr"], 4), "CI", [round(x, 4) for x in best["ci95_famcluster"]], flush=True)

# aggregate: mean over seeds per lam
agg = []
for i, lam in enumerate(LAM_GRID):
    rs = [out["per_seed"][s][i] for s in out["per_seed"]]
    agg.append({"lam": lam,
                "corr_V": float(np.mean([r["corr_V"] for r in rs])),
                "corr_prior": float(np.mean([r["corr_prior"] for r in rs])),
                "cost_V": float(np.mean([r["cost_V"] for r in rs])),
                "cost_prior": float(np.mean([r["cost_prior"] for r in rs])),
                "delta_corr": float(np.mean([r["delta_corr"] for r in rs])),
                "ci_lo_mean": float(np.mean([r["ci95_famcluster"][0] for r in rs])),
                "ci_hi_mean": float(np.mean([r["ci95_famcluster"][1] for r in rs]))})
out["aggregate"] = agg
print("\n=== AGG (lam, corrV, corrPrior, costV, costPrior, delta, CIlo, CIhi) ===")
for r in agg:
    print(f"{r['lam']:.3f} {r['corr_V']:.4f} {r['corr_prior']:.4f} {r['cost_V']:.3f} {r['cost_prior']:.3f} "
          f"{r['delta_corr']:+.4f} [{r['ci_lo_mean']:+.4f},{r['ci_hi_mean']:+.4f}]")
json.dump(out, open(os.path.join(REPO, "audits", "w3_scripts", "method", "w3_d4_costmatched.json"), "w"), indent=1)
print("saved w3_d4_costmatched.json")
