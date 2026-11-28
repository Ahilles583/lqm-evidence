#!/usr/bin/env python3
"""X3 audit: policy learning diagnostics.

Key question: does the TRAINED policy actually differ between wv=0 and wv=0.1,
and would a V-informed policy do better? Trains policies exactly as
p3_run_p3.train_policy (same arch/seeds/lr/epochs) and additionally:
  - choice overlap wv=0 vs wv=0.1 (trained),
  - a "verifier-router" baseline: policy = argmax over V only (per task),
    which is what you would deploy if you trusted the verifier,
  - cost-corrected verifier router: argmax(V - w4*cost) with the same w4,
  - per-family breakdown.

Run: python x3_policy_diag.py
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
import torch, torch.nn as nn

d = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
costs = np.array([COSTS[t] for t in TOOLS], dtype=np.float32)
DEV = "mps" if torch.backends.mps.is_available() else "cpu"


def train_policy(Xtr, Ctr, Vtr, w4, wv, seed, epochs=300):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xn = (Xtr - mu) / sd
    torch.manual_seed(seed)
    pol = nn.Sequential(nn.Linear(Xn.shape[1], 64), nn.ReLU(),
                        nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, len(TOOLS))).to(DEV)
    opt = torch.optim.Adam(pol.parameters(), lr=1e-3)
    Xt = torch.tensor(Xn, device=DEV)
    Ct = torch.tensor(Ctr, dtype=torch.float32, device=DEV)
    Vt = torch.tensor(Vtr, dtype=torch.float32, device=DEV)
    ct = torch.tensor(costs, device=DEV)
    for ep in range(epochs):
        opt.zero_grad()
        probs = torch.softmax(pol(Xt), dim=1)
        reward = Ct - w4 * ct[None, :] + wv * Vt
        loss = -(probs * reward).sum(1).mean()
        loss.backward(); opt.step()
    return pol, mu, sd


def eval_choices(pol, mu, sd, Xev):
    Xn = (Xev - mu) / sd
    with torch.no_grad():
        pe = torch.softmax(pol(torch.tensor(Xn, device=DEV)), dim=1).cpu().numpy()
    return pe.argmax(1)


out = {}
for skey in ["seed0", "seed1", "seed2"]:
    seed = int(skey[-1])
    tr, ev = d["seeds"][skey]["train"], d["seeds"][skey]["eval"]
    Xtr, *_ , Ctr, ftr, _ = build_verifier_dataset(tr)
    Xev, *_ , Cev, fev, _ = build_verifier_dataset(ev)
    nt = len(TOOLS)
    Ctr = np.asarray(Ctr, dtype=np.float32).reshape(len(tr), nt)
    Cev = np.asarray(Cev, dtype=np.float32).reshape(len(ev), nt)
    # task-level features for the POLICY (9-dim, as in p3_run_p3.task_level)
    Xtrm = np.array([r["feats"] for r in tr], dtype=np.float32)
    Xevm = np.array([r["feats"] for r in ev], dtype=np.float32)
    vtr = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xtr, seed=seed).reshape(len(tr), len(TOOLS))
    vev = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xev, seed=seed).reshape(len(ev), len(TOOLS))
    C = np.asarray(Cev, dtype=np.float32).reshape(len(ev), len(TOOLS))
    n = len(ev)
    ar = np.arange(n)

    # trained policies (exact p3_run_p3 replication, pooled)
    ch0 = eval_choices(*train_policy(Xtrm, Ctr, vtr, 0.05, 0.0, seed), Xevm)
    ch1 = eval_choices(*train_policy(Xtrm, Ctr, vtr, 0.05, 0.1, seed + 100), Xevm)
    ch2 = eval_choices(*train_policy(Xtrm, Ctr, vtr, 0.05, 0.2, seed + 200), Xevm)

    # V-router (no training): argmax V per task; and cost-corrected
    chV = vev.argmax(1)
    chVc = (vev - 0.05 * costs[None, :]).argmax(1)

    res = {
        "trained": {
            "wv0": {"corr": float(C[ar, ch0].mean()), "cost": float(costs[ch0].mean())},
            "wv0.1": {"corr": float(C[ar, ch1].mean()), "cost": float(costs[ch1].mean())},
            "wv0.2": {"corr": float(C[ar, ch2].mean()), "cost": float(costs[ch2].mean())},
        },
        "overlap_trained_wv0_wv01": float(np.mean(ch0 == ch1)),
        "overlap_trained_wv0_wv02": float(np.mean(ch0 == ch2)),
        "V_router": {"corr": float(C[ar, chV].mean()), "cost": float(costs[chV].mean())},
        "V_router_costcorr": {"corr": float(C[ar, chVc].mean()), "cost": float(costs[chVc].mean())},
        "oracle": {"corr": float(C.max(1).mean()), "cost": float(costs[C.argmax(1)].mean())},
    }
    # per-family trained deltas
    fam_task = np.array([r["fam"] for r in ev])
    perf = {}
    for fam in sorted(set(fam_task)):
        m = fam_task == fam
        perf[fam] = {
            "d_trained_wv01": float(C[m][np.arange(m.sum()), ch1[m]].mean() - C[m][np.arange(m.sum()), ch0[m]].mean()),
            "d_Vrouter_vs_trained_wv0": float(C[m][np.arange(m.sum()), chV[m]].mean() - C[m][np.arange(m.sum()), ch0[m]].mean()),
            "overlap": float(np.mean(ch0[m] == ch1[m])),
        }
    res["per_family"] = perf
    out[skey] = res
    print(skey, json.dumps({k: v for k, v in res.items() if k != "per_family"}), flush=True)
    print("  per-fam d(Vrouter - trained wv0):", {f: round(v["d_Vrouter_vs_trained_wv0"], 4) for f, v in perf.items()}, flush=True)

agg = {}
for k in out["seed0"]:
    if k == "per_family":
        continue
    if isinstance(out["seed0"][k], dict) and isinstance(out["seed0"][k].get(list(out["seed0"][k])[0]), dict):
        agg[k] = {kk: float(np.mean([out[s][k][kk]["corr"] if isinstance(out[s][k][kk], dict) else out[s][k][kk] for s in out]))
                  for kk in out["seed0"][k]}
    elif isinstance(out["seed0"][k], dict):
        agg[k] = {kk: float(np.mean([out[s][k][kk] for s in out])) for kk in out["seed0"][k]}
    else:
        agg[k] = float(np.mean([out[s][k] for s in out]))
print("AGG", json.dumps(agg, indent=1))
json.dump({"per_seed": out, "aggregate": agg},
          open(os.path.join(REPO, "audits", "x3_scripts", "x3_policy_diag.json"), "w"), indent=1)
print("saved x3_policy_diag.json")
