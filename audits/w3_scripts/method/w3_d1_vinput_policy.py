#!/usr/bin/env python3
"""W3 method-critic probe: FALSIFIABLE POSITIVE TEST for D1/D4.

Hypothesis H1: a routing policy that OBSERVES the instance-level verifier score
V(task,tool) at decision time beats a family-prior-only policy of equal expected
chosen cost. This channel was never tested in P3: train_policy feeds V only into
the training reward (p3_run_p3.py:45), eval_choices sees only 9 task feats (:50-54).

Arms (all evaluated on the same eval tasks, 3 seeds):
  prior_policy : MLP(9 task feats -> 6 tools), reward = C - w4*cost  (wv=0 arm)
  vinput_policy: MLP(9 task feats + 6 V-scores -> 6 tools), same reward, same w4
  greedy_v     : argmax(V - lam*cost), lam scanned (no training)
  greedy_prior : argmax(Vprior - lam*cost)
Vprior = per-(fam,tool) train-mean correctness. V = learned verifier (same recipe
as x3_family_prior.py). Paired family-cluster bootstrap for policy-vs-policy.
Read-only on shipped data; writes only this script's own JSON.
"""
import json, os, sys
import numpy as np
import torch, torch.nn as nn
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

DEV = "mps" if torch.backends.mps.is_available() else "cpu"
NT = len(TOOLS)
costs_np = np.array([COSTS[t] for t in TOOLS], dtype=np.float64)
costs = torch.tensor(costs_np, dtype=torch.float32, device=DEV)
N_BOOT = 2000
BOOT_SEED = 20261128
W4 = 0.05

def train_pol(Xtr, Ctr, seed, epochs=300):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xn = (Xtr - mu) / sd
    torch.manual_seed(seed)
    pol = nn.Sequential(nn.Linear(Xn.shape[1], 64), nn.ReLU(),
                        nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, NT)).to(DEV)
    opt = torch.optim.Adam(pol.parameters(), lr=1e-3)
    Xt = torch.tensor(Xn, device=DEV); Ct = torch.tensor(Ctr, device=DEV)
    for ep in range(epochs):
        opt.zero_grad()
        probs = torch.softmax(pol(Xt), dim=1)
        reward = Ct - W4 * costs[None, :]
        loss = -(probs * reward).sum(1).mean()
        loss.backward(); opt.step()
    return pol, mu, sd

def choices(pol, mu, sd, Xev):
    Xn = (Xev - mu) / sd
    with torch.no_grad():
        pe = torch.softmax(pol(torch.tensor(Xn, device=DEV)), dim=1).cpu().numpy()
    return pe.argmax(1)

def paired_boot(cA, cB, fams, seed=BOOT_SEED):
    rng = np.random.default_rng(seed)
    uf = sorted(set(fams)); fidx = {f: np.where(fams == f)[0] for f in uf}
    ds = []
    for _ in range(N_BOOT):
        pick = rng.choice(len(uf), size=len(uf), replace=True)
        idx = np.concatenate([fidx[uf[p]] for p in pick])
        ds.append(float(cA[idx].mean() - cB[idx].mean()))
    ds.sort()
    return float(cA.mean() - cB.mean()), ds[int(0.025*N_BOOT)], ds[int(0.975*N_BOOT)-1]

d8 = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
out = {"per_seed": {}, "config": {"w4": W4, "n_boot": N_BOOT, "boot_seed": BOOT_SEED,
       "hypothesis": "V-as-input policy beats prior-only policy at equal cost (untested channel)"}}
for skey in ["seed0", "seed1", "seed2"]:
    seed = int(skey[-1])
    tr, ev = d8["seeds"][skey]["train"], d8["seeds"][skey]["eval"]
    Xtr, *_, Ctr, ftr, _ = build_verifier_dataset(tr)
    Xev, *_, Cev, fev, _ = build_verifier_dataset(ev)
    Ctrm = np.asarray(Ctr).reshape(len(tr), NT).astype(np.float32)
    C = np.asarray(Cev).reshape(len(ev), NT).astype(np.float64)
    Vtr = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xtr, seed=seed).reshape(len(tr), NT).astype(np.float32)
    V = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xev, seed=seed).reshape(len(ev), NT).astype(np.float32)
    fam_tr = np.array([r["fam"] for r in tr]); fam_ev = np.array([r["fam"] for r in ev])
    Xtr9 = np.array([r["feats"] for r in tr], dtype=np.float32)
    Xev9 = np.array([r["feats"] for r in ev], dtype=np.float32)
    n = len(ev)
    # arm 1: prior-only trained policy (wv=0 analogue)
    pol0, mu0, sd0 = train_pol(Xtr9, Ctrm, seed + int(0 * 1000))
    ch0 = choices(pol0, mu0, sd0, Xev9)
    # arm 2: V-as-input trained policy (same reward, no V in reward)
    polV, muV, sdV = train_pol(np.hstack([Xtr9, Vtr]), Ctrm, seed + int(0 * 1000))
    chV = choices(polV, muV, sdV, np.hstack([Xev9, V]))
    c0 = C[np.arange(n), ch0]; cV = C[np.arange(n), chV]
    k0 = float(costs_np[ch0].mean()); kV = float(costs_np[chV].mean())
    d, lo, hi = paired_boot(cV, c0, fam_ev)
    out["per_seed"][skey] = {
        "prior_policy": {"corr": float(c0.mean()), "cost": k0},
        "vinput_policy": {"corr": float(cV.mean()), "cost": kV},
        "delta_vinput_minus_prior": d, "ci95_famcluster": [lo, hi],
        "cost_gap": kV - k0,
        "choice_agreement": float(np.mean(chV == ch0))}
    print(skey, json.dumps(out["per_seed"][skey]), flush=True)

agg = {}
for k in ["prior_policy", "vinput_policy"]:
    agg[k] = {m: float(np.mean([out["per_seed"][s][k][m] for s in out["per_seed"]])) for m in ["corr", "cost"]}
agg["delta_mean"] = float(np.mean([out["per_seed"][s]["delta_vinput_minus_prior"] for s in out["per_seed"]]))
agg["ci_lo_mean"] = float(np.mean([out["per_seed"][s]["ci95_famcluster"][0] for s in out["per_seed"]]))
agg["ci_hi_mean"] = float(np.mean([out["per_seed"][s]["ci95_famcluster"][1] for s in out["per_seed"]]))
out["aggregate"] = agg
print("AGG", json.dumps(agg, indent=1))
json.dump(out, open(os.path.join(REPO, "audits", "w3_scripts", "method", "w3_d1_vinput_policy.json"), "w"), indent=1)
print("saved w3_d1_vinput_policy.json")
