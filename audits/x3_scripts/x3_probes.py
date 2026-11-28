#!/usr/bin/env python3
"""X3 audit: baselines, honest-cost V-routing, V-trained policy, reward magnitudes,
near-tie structure, and hierarchical bootstrap CI for pooled Delta.

Probes:
 A. Deployable baselines with honest cost: always-<tool>, family-prior
    (per-family best tool by TRAIN mean C), random.
 B. V-router with HONEST cost accounting: computing V for all 6 tools requires
    running all 6 (cost = 24); cheap-3 subset (core_icl+knn+ridge, cost 5).
 C. Policy trained with reward = V - w4*cost (no C): does the verifier replace
    ground truth in training?
 D. wv probes 0.5 / 1.0: does the trained policy move at all?
 E. Within-task magnitudes: spread of C, w4*cost, wv*V.
 F. Near-ties: frac tasks where V-pick within eps of best C.
 G. Hierarchical (cluster) bootstrap for pooled Delta(wv=0.1) and family-level.

Run: python x3_probes.py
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
from b2_tools import COSTS
import torch, torch.nn as nn

d = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
costs = np.array([COSTS[t] for t in TOOLS], dtype=np.float64)
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
NT = len(TOOLS)
BUDGET = 2.2  # G8-usefulness cost cap


def train_policy(Xtr, Ctr, Vtr, w4, wv, seed, epochs=300):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xn = (Xtr - mu) / sd
    torch.manual_seed(seed)
    pol = nn.Sequential(nn.Linear(Xn.shape[1], 64), nn.ReLU(),
                        nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, NT)).to(DEV)
    opt = torch.optim.Adam(pol.parameters(), lr=1e-3)
    Xt = torch.tensor(Xn, device=DEV)
    Ct = torch.tensor(Ctr, dtype=torch.float32, device=DEV)
    Vt = torch.tensor(Vtr, dtype=torch.float32, device=DEV)
    ct = torch.tensor(costs, dtype=torch.float32, device=DEV)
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
    Xtr, *_ , Ctr_flat, _, _ = build_verifier_dataset(tr)
    Xev, *_ , Cev_flat, fev_rows, _ = build_verifier_dataset(ev)
    Ctr = np.asarray(Ctr_flat, dtype=np.float32).reshape(len(tr), NT)
    Cev = np.asarray(Cev_flat, dtype=np.float32).reshape(len(ev), NT)
    Xtrm = np.array([r["feats"] for r in tr], dtype=np.float32)
    Xevm = np.array([r["feats"] for r in ev], dtype=np.float32)
    vtr = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xtr, seed=seed).reshape(len(tr), NT)
    vev = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xev, seed=seed).reshape(len(ev), NT)
    n = len(ev)
    ar = np.arange(n)
    fam_ev = np.array([r["fam"] for r in ev])
    fam_tr = np.array([r["fam"] for r in tr])

    # ---------- A. deployable baselines ----------
    base = {}
    for ti, t in enumerate(TOOLS):
        base[f"always_{t}"] = {"corr": float(Cev[:, ti].mean()), "cost": float(costs[ti])}
    # family-prior: best tool per family by TRAIN mean C
    prior_choice = {}
    for f in sorted(set(fam_tr)):
        m = fam_tr == f
        prior_choice[f] = int(Ctr[m].mean(0).argmax())
    ch_prior = np.array([prior_choice[f] for f in fam_ev])
    base["family_prior"] = {"corr": float(Cev[ar, ch_prior].mean()), "cost": float(costs[ch_prior].mean()),
                            "map": {f: TOOLS[i] for f, i in prior_choice.items()}}
    rng = np.random.default_rng(seed)
    ch_rnd = rng.integers(0, NT, n)
    base["random"] = {"corr": float(Cev[ar, ch_rnd].mean()), "cost": float(costs[ch_rnd].mean())}

    # ---------- B. V-router with honest costs ----------
    chV = vev.argmax(1)
    vr = {"corr": float(Cev[ar, chV].mean()), "cost_honest_all6": float(costs.sum()),
          "cost_chosen_only": float(costs[chV].mean())}
    cheap3 = [0, 1, 2]  # core_icl, knn, ridge
    chV3 = vev[:, cheap3].argmax(1)
    chV3 = np.array(cheap3)[chV3]
    vr["cheap3"] = {"corr": float(Cev[ar, chV3].mean()), "cost_honest": float(costs[cheap3].sum()),
                    "cost_chosen_only": float(costs[chV3].mean())}
    # cost-corrected V-router (free-verification assumption, chosen cost only)
    lams = {}
    for lam in [0.02, 0.05, 0.1, 0.2]:
        ch = (vev - lam * costs[None, :]).argmax(1)
        lams[f"lam={lam}"] = {"corr": float(Cev[ar, ch].mean()), "cost_chosen_only": float(costs[ch].mean())}
    vr["costcorrected_freeverif"] = lams

    # ---------- C. V-trained policy (no C in reward) ----------
    polV, muV, sdV = train_policy(Xtrm, Ctr, vtr, 0.05, 0.0, seed + 500)  # placeholder
    # redo with reward = V - w4*cost (i.e. treat V as C): use train_policy with C:=V trick
    # implement inline:
    def train_policy_vonly(Xtr, Vtr, w4, seed, epochs=300):
        mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
        Xn = (Xtr - mu) / sd
        torch.manual_seed(seed)
        pol = nn.Sequential(nn.Linear(Xn.shape[1], 64), nn.ReLU(),
                            nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, NT)).to(DEV)
        opt = torch.optim.Adam(pol.parameters(), lr=1e-3)
        Xt = torch.tensor(Xn, device=DEV)
        Vt = torch.tensor(Vtr, dtype=torch.float32, device=DEV)
        ct = torch.tensor(costs, dtype=torch.float32, device=DEV)
        for ep in range(epochs):
            opt.zero_grad()
            probs = torch.softmax(pol(Xt), dim=1)
            reward = Vt - w4 * ct[None, :]
            loss = -(probs * reward).sum(1).mean()
            loss.backward(); opt.step()
        return pol, mu, sd
    polV, muV, sdV = train_policy_vonly(Xtrm, vtr, 0.05, seed + 500)
    chVpol = eval_choices(polV, muV, sdV, Xevm)
    vtrain = {"corr": float(Cev[ar, chVpol].mean()), "cost": float(costs[chVpol].mean())}

    # C-trained reference (wv=0, same arch/seed)
    polC, muC, sdC = train_policy(Xtrm, Ctr, vtr, 0.05, 0.0, seed + 500)
    chCpol = eval_choices(polC, muC, sdC, Xevm)
    ctrain = {"corr": float(Cev[ar, chCpol].mean()), "cost": float(costs[chCpol].mean())}

    # ---------- D. wv probes ----------
    wvprobe = {}
    for wv in [0.5, 1.0]:
        pol, mu, sd = train_policy(Xtrm, Ctr, vtr, 0.05, wv, seed + int(wv * 1000))
        ch = eval_choices(pol, mu, sd, Xevm)
        wvprobe[f"wv={wv}"] = {"corr": float(Cev[ar, ch].mean()), "cost": float(costs[ch].mean()),
                               "overlap_with_wv0": float(np.mean(ch == chCpol))}

    # ---------- E. within-task magnitudes ----------
    Csp = (Cev.max(1) - Cev.min(1))
    Vsp = (vev.max(1) - vev.min(1))
    mags = {"C_spread_mean": float(Csp.mean()),
            "w4_cost_spread": float(w4c := 0.05 * (costs.max() - costs.min())),
            "wv01_V_spread_mean": float(0.1 * Vsp.mean()),
            "wv02_V_spread_mean": float(0.2 * Vsp.mean()),
            "V_spread_mean": float(Vsp.mean())}

    # ---------- F. near-ties ----------
    bestC = Cev.max(1)
    pickC = Cev[ar, chV]
    ties = {"frac_best_exact": float(np.mean(chV == Cev.argmax(1))),
            "frac_within_0.02": float(np.mean(bestC - pickC <= 0.02)),
            "frac_within_0.05": float(np.mean(bestC - pickC <= 0.05)),
            "mean_regret": float(np.mean(bestC - pickC))}

    # ---------- G. hierarchical bootstrap for pooled Delta(wv=0.1) ----------
    # retrain the two pooled policies exactly as p3_run_p3 (seed and seed+int(wv*1000))
    ch0 = eval_choices(*train_policy(Xtrm, Ctr, vtr, 0.05, 0.0, seed), Xevm)
    ch1 = eval_choices(*train_policy(Xtrm, Ctr, vtr, 0.05, 0.1, seed + 100), Xevm)
    c0 = Cev[ar, ch0]; c1 = Cev[ar, ch1]
    brng = np.random.default_rng(20261117)
    # cluster = (fam) resample: tasks clustered within family; hierarchical:
    # resample families with replacement, then tasks within family
    fams = sorted(set(fam_ev))
    fam_idx = {f: np.where(fam_ev == f)[0] for f in fams}
    deltas = []
    for _ in range(2000):
        fs = brng.choice(len(fams), size=len(fams), replace=True)
        idx = np.concatenate([brng.choice(fam_idx[fams[fi]], size=len(fam_idx[fams[fi]]), replace=True)
                              for fi in fs])
        deltas.append(c1[idx].mean() - c0[idx].mean())
    deltas = np.sort(np.array(deltas))
    boot = {"delta_point": float(c1.mean() - c0.mean()),
            "ci95_cluster_fam": [float(deltas[int(0.025 * 2000)]), float(deltas[int(0.975 * 2000) - 1])],
            "se": float(np.std(deltas))}
    # simple task-level pooled bootstrap
    deltas2 = []
    for _ in range(2000):
        idx = brng.choice(n, size=n, replace=True)
        deltas2.append(c1[idx].mean() - c0[idx].mean())
    deltas2 = np.sort(np.array(deltas2))
    boot["ci95_task"] = [float(deltas2[int(0.025 * 2000)]), float(deltas2[int(0.975 * 2000) - 1])]
    boot["MDE_80pct"] = float(2.8 * np.std(deltas2))

    out[skey] = {"baselines": base, "v_router": vr, "v_trained_policy": vtrain,
                 "c_trained_policy_ref": ctrain, "wv_probes": wvprobe,
                 "reward_magnitudes": mags, "near_ties": ties, "bootstrap": boot}
    print(skey, json.dumps({"baselines": {k: v for k, v in base.items() if k != "family_prior"},
                            "family_prior": base["family_prior"],
                            "v_router": {k: v for k, v in vr.items() if k != "costcorrected_freeverif"},
                            "v_trained": vtrain, "c_trained_ref": ctrain,
                            "wv_probes": wvprobe, "mags": mags, "ties": ties, "boot": boot}), flush=True)

agg = {}
for k in out["seed0"]:
    if k == "baselines":
        agg[k] = {}
        for bk in out["seed0"][k]:
            if bk in ("map",):
                agg[k][bk] = out["seed0"][k][bk]
                continue
            agg[k][bk] = {kk: float(np.mean([out[s][k][bk][kk] for s in out])) for kk in out["seed0"][k][bk] if kk != "map"}
    elif k == "v_router":
        agg[k] = {}
        for bk in out["seed0"][k]:
            if isinstance(out["seed0"][k][bk], dict):
                if isinstance(next(iter(out["seed0"][k][bk].values()), None), dict):
                    agg[k][bk] = {kk: {kkk: float(np.mean([out[s][k][bk][kk][kkk] for s in out])) for kkk in out["seed0"][k][bk][kk]} for kk in out["seed0"][k][bk]}
                else:
                    agg[k][bk] = {kk: float(np.mean([out[s][k][bk][kk] for s in out])) for kk in out["seed0"][k][bk]}
            else:
                agg[k][bk] = float(np.mean([out[s][k][bk] for s in out]))
    elif isinstance(out["seed0"][k], dict):
        agg[k] = {}
        for kk in out["seed0"][k]:
            if isinstance(out["seed0"][k][kk], dict):
                agg[k][kk] = {kkk: float(np.mean([out[s][k][kk][kkk] for s in out])) for kkk in out["seed0"][k][kk]}
            else:
                agg[k][kk] = float(np.mean([out[s][k][kk] for s in out]))
    else:
        agg[k] = float(np.mean([out[s][k] for s in out]))
print("AGG", json.dumps(agg, indent=1))
json.dump({"per_seed": out, "aggregate": agg},
          open(os.path.join(REPO, "audits", "x3_scripts", "x3_probes.json"), "w"), indent=1)
print("saved x3_probes.json")
