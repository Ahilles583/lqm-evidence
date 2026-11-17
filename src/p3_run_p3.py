#!/usr/bin/env python3
"""P3 routing-utility criterion (pre-registered protocol.md). Run ONCE.
Uses existing g8_preds.json (no new data). Pooled replication + per-family + oracle + residual predictiveness.
"""
import json, os, sys
import numpy as np
from scipy import stats

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
import torch, torch.nn as nn
from g8_verifiers import build_verifier_dataset, train_learned_verifier, TOOLS
from b2_tools import COSTS

HERE = os.path.join(REPO, "results", "p3")
R = REPO
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
costs = np.array([COSTS[t] for t in TOOLS], dtype=np.float32)
N_BOOT = 2000
BOOT_SEED = 20261117
DELTA_THR = 0.02
RESID_THR = 0.1

def task_level(recs, scores):
    n = len(recs); nt = len(TOOLS)
    X = np.array([r["feats"] for r in recs], dtype=np.float32)
    C = np.array([[r["corr"][t] for t in TOOLS] for r in recs], dtype=np.float32)
    V = scores.reshape(n, nt)
    return X, C, V

def train_policy(Xtr, Ctr, Vtr, w4, wv, seed, epochs=300):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xn = (Xtr - mu) / sd
    torch.manual_seed(seed)
    pol = nn.Sequential(nn.Linear(Xn.shape[1], 64), nn.ReLU(),
                        nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, len(TOOLS))).to(DEV)
    opt = torch.optim.Adam(pol.parameters(), lr=1e-3)
    Xt = torch.tensor(Xn, device=DEV)
    Ct = torch.tensor(Ctr, device=DEV)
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

def resid_corr(V, C, X):
    """partial corr of V and C given X (OLS residuals), pooled over rows."""
    nt = V.shape[1]
    Xd = np.repeat(np.column_stack([np.ones(len(X)), X]), nt, axis=0)
    def resid(y):
        beta = np.linalg.lstsq(Xd, y, rcond=None)[0]
        return y - Xd @ beta
    rv, rc = resid(V.ravel()), resid(C.ravel())
    if np.std(rv) < 1e-9 or np.std(rc) < 1e-9:
        return 0.0
    return float(stats.pearsonr(rv, rc)[0])

def boot_delta(c_with, c_without, seed=BOOT_SEED):
    rng = np.random.default_rng(seed)
    n = len(c_with)
    ds = []
    for _ in range(N_BOOT):
        idx = rng.choice(n, size=n, replace=True)
        ds.append(float(c_with[idx].mean() - c_without[idx].mean()))
    ds.sort()
    return float(np.mean(c_with) - np.mean(c_without)), ds[int(0.025 * N_BOOT)], ds[int(0.975 * N_BOOT) - 1]

def run_subset(tr_recs, ev_recs, vtr_all, vev_all, tr_idx, ev_idx, seed, label, wv_list):
    """vtr_all/vev_all: verifier scores for ALL rows; subset via indices."""
    Xtr, Ctr, Vtr_full = task_level(tr_recs, vtr_all)
    Xev, Cev, Vev_full = task_level(ev_recs, vev_all)
    Xtr_s, Ctr_s, Vtr_s = Xtr[tr_idx], Ctr[tr_idx], Vtr_full[tr_idx]
    Xev_s, Cev_s, Vev_s = Xev[ev_idx], Cev[ev_idx], Vev_full[ev_idx]
    res = {}
    choices = {}
    for wv in wv_list:
        pol, mu, sd = train_policy(Xtr_s, Ctr_s, Vtr_s, w4=0.05, wv=wv, seed=seed + int(wv * 1000))
        ch = eval_choices(pol, mu, sd, Xev_s)
        choices[wv] = ch
        corr = Cev_s[np.arange(len(Cev_s)), ch]
        cost = costs[ch]
        res[wv] = {"corr": float(corr.mean()), "cost": float(cost.mean())}
    # oracle: best tool per task by correctness (upper bound)
    ch_or = Cev_s.argmax(1)
    res["oracle"] = {"corr": float(Cev_s[np.arange(len(Cev_s)), ch_or].mean()),
                     "cost": float(costs[ch_or].mean())}
    # deltas with CI
    base_ch = choices[0.0]
    base_corr = Cev_s[np.arange(len(Cev_s)), base_ch]
    deltas = {}
    for wv in wv_list:
        if wv == 0.0: continue
        ch = choices[wv]
        cc = Cev_s[np.arange(len(Cev_s)), ch]
        d, lo, hi = boot_delta(cc, base_corr)
        deltas[f"wv={wv}"] = {"delta": d, "ci95": [lo, hi]}
    d_or, lo_or, hi_or = boot_delta(Cev_s[np.arange(len(Cev_s)), ch_or], base_corr)
    deltas["oracle"] = {"delta": d_or, "ci95": [lo_or, hi_or]}
    r_resid = resid_corr(Vev_s, Cev_s, Xev_s)
    # pooled verifier corr (no control)
    r_pool = float(stats.pearsonr(Vev_s.ravel(), Cev_s.ravel())[0]) if np.std(Vev_s) > 1e-9 else 0.0
    return {"label": label, "n_eval": len(ev_idx), "arms": res, "deltas": deltas,
            "r_resid": r_resid, "r_pooled_verifier": r_pool}

def main():
    import time
    t0 = time.time()
    d = json.load(open(os.path.join(R, "results", "gates", "g8_preds.json")))
    fams = sorted({r["fam"] for r in d["seeds"]["seed0"]["train"]})
    out = {"config": {"n_boot": N_BOOT, "boot_seed": BOOT_SEED, "delta_thr": DELTA_THR,
                      "resid_thr": RESID_THR, "tools": TOOLS}, "per_seed": {}}
    for skey, s in d["seeds"].items():
        seed = int(skey[-1])
        tr, ev = s["train"], s["eval"]
        Xtr, sr, sb, so, Ctr, ftr, ttr = build_verifier_dataset(tr)
        Xev, sre, sbe, soe, Cev, fev, tev = build_verifier_dataset(ev)
        vtr = train_learned_verifier(Xtr, Ctr, Xtr, seed=seed)
        vev = train_learned_verifier(Xtr, Ctr, Xev, seed=seed)
        rep = {}
        # pooled
        rep["pooled"] = run_subset(tr, ev, vtr, vev, np.arange(len(tr)), np.arange(len(ev)),
                                   seed, "pooled", [0.0, 0.05, 0.1, 0.2])
        # per-family
        for fam in fams:
            tri = np.array([i for i, r in enumerate(tr) if r["fam"] == fam])
            evi = np.array([i for i, r in enumerate(ev) if r["fam"] == fam])
            rep[fam] = run_subset(tr, ev, vtr, vev, tri, evi, seed + 100, fam, [0.0, 0.1])
        out["per_seed"][skey] = rep
        line = f"pooled d0.1={rep['pooled']['deltas']['wv=0.1']['delta']:+.4f}"
        for fam in fams:
            line += f" {fam}:{rep[fam]['deltas']['wv=0.1']['delta']:+.4f}(or{rep[fam]['deltas']['oracle']['delta']:+.3f})"
        print(f"[{time.time()-t0:.0f}s] {skey} {line}", flush=True)
        with open(os.path.join(HERE, "p3_results.json"), "w") as f:
            json.dump(out, f, indent=1)
    # aggregate
    agg = {}
    keys = ["pooled"] + fams
    for k in keys:
        arms_agg = {}
        for arm in out["per_seed"]["seed0"][k]["arms"]:
            cs = [out["per_seed"][s][k]["arms"][arm]["corr"] for s in out["per_seed"]]
            ks = [out["per_seed"][s][k]["arms"][arm]["cost"] for s in out["per_seed"]]
            arms_agg[arm] = {"mean_corr": float(np.mean(cs)), "mean_cost": float(np.mean(ks))}
        deltas_agg = {}
        for dk in out["per_seed"]["seed0"][k]["deltas"]:
            ds = [out["per_seed"][s][k]["deltas"][dk]["delta"] for s in out["per_seed"]]
            los = [out["per_seed"][s][k]["deltas"][dk]["ci95"][0] for s in out["per_seed"]]
            his = [out["per_seed"][s][k]["deltas"][dk]["ci95"][1] for s in out["per_seed"]]
            deltas_agg[dk] = {"mean_delta": float(np.mean(ds)), "std_delta": float(np.std(ds)),
                              "ci_lo_mean": float(np.mean(los)), "ci_hi_mean": float(np.mean(his))}
        rr = [out["per_seed"][s][k]["r_resid"] for s in out["per_seed"]]
        rp = [out["per_seed"][s][k]["r_pooled_verifier"] for s in out["per_seed"]]
        agg[k] = {"arms": arms_agg, "deltas": deltas_agg,
                  "r_resid_mean": float(np.mean(rr)), "r_pooled_mean": float(np.mean(rp))}
    # verdict
    pooled_d = agg["pooled"]["deltas"]["wv=0.1"]["mean_delta"]
    pos_fams = [f for f in fams
                if agg[f]["deltas"]["wv=0.1"]["mean_delta"] >= DELTA_THR
                and agg[f]["r_resid_mean"] >= RESID_THR
                and agg[f]["deltas"]["oracle"]["mean_delta"] >= DELTA_THR]
    all_neg = all(agg[f]["deltas"]["wv=0.1"]["mean_delta"] < DELTA_THR for f in fams)
    oracle_neg = all(agg[f]["deltas"]["oracle"]["mean_delta"] < DELTA_THR for f in fams)
    if pooled_d < DELTA_THR and pos_fams:
        verdict = "P3-CRITERION-CONFIRMED"
    elif pooled_d < DELTA_THR and all_neg and oracle_neg:
        verdict = "P3-REDUNDANCY-UNIVERSAL"
    else:
        verdict = "P3-INCONCLUSIVE"
    out["aggregate"] = agg
    out["verdict"] = {"final": verdict, "pooled_delta_wv0.1": pooled_d,
                      "positive_families": pos_fams,
                      "criterion": "delta>=0.02 & r_resid>=0.1 & oracle_delta>=0.02"}
    with open(os.path.join(HERE, "p3_results.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\n=== AGG ===", flush=True)
    for k in keys:
        a = agg[k]
        d1 = a["deltas"]["wv=0.1"]["mean_delta"]
        dor = a["deltas"]["oracle"]["mean_delta"]
        print(f"{k:8s} d0.1={d1:+.4f} oracle={dor:+.4f} r_resid={a['r_resid_mean']:+.3f} r_pool={a['r_pooled_mean']:+.3f}", flush=True)
    print(json.dumps(out["verdict"], indent=1), flush=True)
    print(f"Saved p3_results.json; total {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()