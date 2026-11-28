#!/usr/bin/env python3
"""X3 audit: V_learn feature leakage test.

The 23 verifier features include sr (V_ref score), sb (V_boot), so (V_old) and
5 pred-vs-support stats, one of which is |pred - ref|.mean().
reference_pred() reuses the SAME predictors as tools: arima_predict for
AR/ODE/SW tasks, ridge_predict for SCM/GP/NL. Hence for the arima tool on
time families and for the ridge tool on tabular families,
|pred - ref| == 0 exactly => a perfect tool-identity flag.

This script:
 1. replicates V_learn with all 23 features (confirm r = +0.908),
 2. rebuilds the SAME MLP with the ref-leak channels removed
    (drop sr [feat idx 18], drop |pred-ref| pstat [feat idx 21] and
    frac-out-of-range stats are kept),
 3. also a "one-hot only" control (tool identity alone),
 4. reports pooled r for each variant per seed.

Run:  python x3_leak_check.py
"""
import json, os, sys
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


REPO = _LQM_ROOT
sys.path.insert(0, os.path.join(REPO, "src"))
from g8_verifiers import build_verifier_dataset, train_learned_verifier, TOOLS
import torch, torch.nn as nn

d = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))

FEATS = 23
# indices in build_verifier_dataset row layout:
# 0..8 task feats (9), 9..14 one-hot (6), 15 sr, 16 sb, 17 so,
# 18..22 pstats: pred.mean, pred.std, |pred-ref|, frac>max, frac<min
IDX_SR = 15
IDX_PSTAT_ABSREF = 20  # 0-based: pstats[2]


def train_mlp(Xtr, Ctr, Xev, epochs=400, seed=0):
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xtr_n, Xev_n = (Xtr - mu) / sd, (Xev - mu) / sd
    torch.manual_seed(seed)
    head = nn.Sequential(nn.Linear(Xtr_n.shape[1], 64), nn.ReLU(),
                         nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1)).to(dev)
    opt = torch.optim.Adam(head.parameters(), lr=1e-3)
    Xt = torch.tensor(Xtr_n, device=dev)
    Ct = torch.tensor(Ctr, dtype=torch.float32, device=dev)
    bce = nn.BCEWithLogitsLoss()
    for ep in range(epochs):
        opt.zero_grad()
        loss = bce(head(Xt).squeeze(-1), Ct)
        loss.backward(); opt.step()
    with torch.no_grad():
        return torch.sigmoid(head(torch.tensor(Xev_n, device=dev))).squeeze(-1).cpu().numpy()


out = {}
for skey in ["seed0", "seed1", "seed2"]:
    seed = int(skey[-1])
    tr, ev = d["seeds"][skey]["train"], d["seeds"][skey]["eval"]
    Xtr, *_ , Ctr, _, _ = build_verifier_dataset(tr)
    Xev, *_ , Cev, fev, _ = build_verifier_dataset(ev)

    # variant A: all 23 (replication)
    vA = train_mlp(Xtr, Ctr, Xev, seed=seed)
    rA = stats.pearsonr(vA, Cev)[0]

    # variant B: drop sr and |pred-ref| (the two ref-leak channels)
    keep = [i for i in range(FEATS) if i not in (IDX_SR, IDX_PSTAT_ABSREF)]
    vB = train_mlp(Xtr[:, keep], Ctr, Xev[:, keep], seed=seed)
    rB = stats.pearsonr(vB, Cev)[0]

    # variant C: drop ALL verifier-signal feats (sr, sb, so) + all pstats -> 9 task feats + one-hot
    keepC = list(range(15))
    vC = train_mlp(Xtr[:, keepC], Ctr, Xev[:, keepC], seed=seed)
    rC = stats.pearsonr(vC, Cev)[0]

    # variant D: one-hot only (tool identity)
    keepD = list(range(9, 15))
    vD = train_mlp(Xtr[:, keepD], Ctr, Xev[:, keepD], seed=seed)
    rD = stats.pearsonr(vD, Cev)[0]

    out[skey] = {"full23": float(rA), "no_ref_leak": float(rB),
                 "tasks+onehot": float(rC), "onehot_only": float(rD)}
    print(skey, json.dumps(out[skey]), flush=True)

agg = {k: float(np.mean([out[s][k] for s in out])) for k in out["seed0"]}
print("AGG", json.dumps(agg, indent=1))
json.dump({"per_seed": out, "aggregate": agg},
          open(os.path.join(REPO, "audits", "x3_scripts", "x3_leak_check.json"), "w"), indent=1)
print("saved x3_leak_check.json")
