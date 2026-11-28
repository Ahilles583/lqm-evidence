#!/usr/bin/env python3
"""W3-stat P3/D4: independent recompute of prior_share and greedy difference.

Own reimplementation of the feature/score pipeline (read from src/g8_verifiers.py
and src/b2_tools.py, NOT imported) + own torch MLP trainer matching
train_learned_verifier hyperparams (64-64 ReLU, Adam 1e-3, BCE 400 epochs,
seed=int(skey[-1]), CPU device forced). Guards:
- recomputed greedy argmax V corr vs audits/x3_scripts/x3_probes.json v_router.corr
- recomputed within-task r vs audits/x3_scripts/x3_family_prior.json r_within_V
- family_prior baseline corr vs x3_probes.json aggregate.baselines.family_prior
Then: prior_share = r_within(Vprior)/r_within(V); greedy_V - greedy_Vprior;
greedy_V - trained policy (p3_results.json aggregate pooled wv=0 arm);
paired seed-level t-CI (df=2) on greedy difference (NOT tested in the paper).
Run: python p3_prior_share.py
"""
import json, os
import numpy as np
import torch
import torch.nn as nn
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
OUT = os.path.join(REPO, "audits/w3_scripts/stat/p3_prior_share_out.json")
FAMS = ["SCM", "GP", "NL", "SW", "ODE", "AR"]
TOOLS = ["core_icl", "knn", "ridge", "gp", "arima", "ode_solver"]
TIME_FAMS = {"AR", "ODE", "SW"}
COSTS = {"core_icl": 1, "knn": 2, "ridge": 2, "gp": 6, "arima": 5, "ode_solver": 8}


def knn_predict(sx, sy, qx, k=5):
    d = ((qx[:, None, :] - sx[None, :, :]) ** 2).sum(-1)
    idx = np.argsort(d, axis=1)[:, :min(k, len(sx))]
    return sy[idx].mean(1)


def ridge_predict(sx, sy, qx, lam=1.0):
    d = sx.shape[1]
    w = np.linalg.solve(sx.T @ sx + lam * np.eye(d), sx.T @ sy)
    return qx @ w


def arima_predict(sx, sy, qx, p=3):
    order = np.argsort(sx[:, 0])
    y = sy[order]
    if len(y) <= p:
        return np.full(len(qx), y.mean())
    X = np.array([y[i:i + p] for i in range(len(y) - p)])
    Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    hist = list(y[-p:])
    out = np.zeros(len(qx))
    for qi in np.argsort(qx[:, 0]):
        nxt = float(np.dot(hist[-p:], w))
        out[qi] = nxt
        hist.append(nxt)
    return out


def reference_pred(rec):
    sx, sy, qx = (np.array(rec[k], dtype=np.float64) for k in ("sx", "sy", "qx"))
    if rec["fam"] in TIME_FAMS and sx.shape[1] >= 1:
        try:
            return arima_predict(sx, sy, qx, p=3)
        except Exception:
            pass
    sx5 = np.zeros((len(sx), 5)); sx5[:, :sx.shape[1]] = sx
    qx5 = np.zeros((len(qx), 5)); qx5[:, :qx.shape[1]] = qx
    return ridge_predict(sx5, sy, qx5)


def v_ref_score(rec, tool, ref):
    pred = np.array(rec["preds"][tool])
    scale = np.std(np.array(rec["sy"], dtype=np.float64)) + 1e-6
    return float(-np.abs(pred - ref).mean() / scale)


def v_boot_score(rec, tool, B=8, seed=0):
    sx, sy, qx = (np.array(rec[k], dtype=np.float64) for k in ("sx", "sy", "qx"))
    sx5 = np.zeros((len(sx), 5)); sx5[:, :sx.shape[1]] = sx
    qx5 = np.zeros((len(qx), 5)); qx5[:, :qx.shape[1]] = qx
    rng = np.random.default_rng(seed)
    n = len(sy)
    preds = []
    for _ in range(B):
        idx = rng.choice(n, size=n, replace=True)
        try:
            preds.append(knn_predict(sx5[idx], sy[idx], qx5) if tool in ("knn", "core_icl")
                         else ridge_predict(sx5[idx], sy[idx], qx5))
        except Exception:
            continue
    if len(preds) < 2:
        return 0.0
    return float(-np.std(np.stack(preds), axis=0).mean() / (np.std(sy) + 1e-6))


def v_old(rec, tool):
    pred = np.array(rec["preds"][tool])
    sy = np.array(rec["sy"], dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5)
                for o in TOOLS if o != tool)
    return 0.5 * v1 + 0.5 * agree / (len(TOOLS) - 1)


def build(recs):
    rows, C, fams = [], [], []
    for ti, rec in enumerate(recs):
        ref = reference_pred(rec)
        sy = np.array(rec["sy"], dtype=np.float64)
        for tj, tool in enumerate(TOOLS):
            pred = np.array(rec["preds"][tool])
            oh = [0.0] * len(TOOLS); oh[tj] = 1.0
            pstats = [float(pred.mean()), float(pred.std()),
                      float(np.abs(pred - ref).mean()),
                      float((pred > sy.max()).mean()), float((pred < sy.min()).mean())]
            rows.append(list(rec["feats"]) + oh +
                        [v_ref_score(rec, tool, ref), v_boot_score(rec, tool, seed=ti), v_old(rec, tool)] +
                        pstats)
            C.append(rec["corr"][tool]); fams.append(rec["fam"])
    return (np.array(rows, dtype=np.float32), np.array(C, dtype=np.float64), np.array(fams))


def train_verifier(Xtr, Ctr, Xev, epochs=400, seed=0):
    dev = "cpu"  # forced for determinism; original may use mps
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xtr_n, Xev_n = (Xtr - mu) / sd, (Xev - mu) / sd
    torch.manual_seed(seed)
    head = nn.Sequential(nn.Linear(Xtr_n.shape[1], 64), nn.ReLU(),
                         nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1)).to(dev)
    opt = torch.optim.Adam(head.parameters(), lr=1e-3)
    Xt = torch.tensor(Xtr_n, device=dev)
    Ct = torch.tensor(Ctr, dtype=torch.float32, device=dev)
    bce = nn.BCEWithLogitsLoss()
    for _ in range(epochs):
        opt.zero_grad()
        loss = bce(head(Xt).squeeze(-1), Ct)
        loss.backward(); opt.step()
    with torch.no_grad():
        return torch.sigmoid(head(torch.tensor(Xev_n, device=dev))).squeeze(-1).cpu().numpy()


def within_r(P, C):
    Pc = P - P.mean(1, keepdims=True)
    Cc = C - C.mean(1, keepdims=True)
    return float(np.corrcoef(Pc.ravel(), Cc.ravel())[0, 1])


def main():
    d8 = json.load(open(os.path.join(REPO, "results/gates/g8_preds.json")))
    probes = json.load(open(os.path.join(REPO, "audits/x3_scripts/x3_probes.json")))
    famp = json.load(open(os.path.join(REPO, "audits/x3_scripts/x3_family_prior.json")))
    p3 = json.load(open(os.path.join(REPO, "results/p3/p3_results.json")))
    NT = len(TOOLS)
    out = {}
    for skey in ["seed0", "seed1", "seed2"]:
        tr, ev = d8["seeds"][skey]["train"], d8["seeds"][skey]["eval"]
        Xtr, Ctr, ftr = build(tr)
        Xev, Cev, fev = build(ev)
        n = len(ev)
        C = Cev.reshape(n, NT)
        Ctrm = Ctr.reshape(len(tr), NT)
        ftr_t = ftr.reshape(len(tr), NT)[:, 0]
        fev = fev.reshape(n, NT)[:, 0]
        V = train_verifier(Xtr, Ctr, Xev, seed=int(skey[-1])).reshape(n, NT).astype(np.float64)
        fams = sorted(set(ftr))
        Vp = np.zeros((n, NT))
        prior_choice = {}
        for f in fams:
            prof = Ctrm[ftr_t == f].mean(0)
            Vp[fev == f] = prof[None, :]
            prior_choice[f] = int(prof.argmax())
        ar = np.arange(n)
        gV = float(C[ar, V.argmax(1)].mean())
        gVp = float(C[ar, Vp.argmax(1)].mean())
        ch_prior = np.array([prior_choice[f] for f in fev])
        fp_corr = float(C[ar, ch_prior].mean())
        fp_cost = float(np.mean([COSTS[TOOLS[i]] for i in ch_prior]))
        rwV, rwVp = within_r(V, C), within_r(Vp, C)
        ref_probe = probes["per_seed"][skey]["v_router"]["corr"]
        ref_fp = probes["per_seed"][skey]["baselines"]["family_prior"]["corr"]
        out[skey] = {
            "r_within_V": rwV, "r_within_Vprior": rwVp, "prior_share": rwVp / rwV,
            "greedy_V": gV, "greedy_Vprior": gVp, "greedy_diff_V_minus_Vprior": gV - gVp,
            "family_prior_baseline_corr": fp_corr, "family_prior_cost": fp_cost,
            "guard_greedyV_vs_x3_probes": abs(gV - ref_probe),
            "guard_fp_vs_x3_probes": abs(fp_corr - ref_fp),
            "guard_rwithinV_vs_family_prior_json": abs(rwV - famp["per_seed"][skey]["r_within_V"]),
            "guard_rwithinVp_vs_family_prior_json": abs(rwVp - famp["per_seed"][skey]["r_within_Vprior"]),
        }
        o = out[skey]
        print(f"{skey}: r_within V={rwV:.6f} Vp={rwVp:.6f} share={o['prior_share']:.4f} | "
              f"greedy V={gV:.6f} Vp={gVp:.6f} diff={o['greedy_diff_V_minus_Vprior']:+.6f}")
        print(f"   guards: greedyV dr={o['guard_greedyV_vs_x3_probes']:.2e} "
              f"fp dr={o['guard_fp_vs_x3_probes']:.2e} "
              f"rwV dr={o['guard_rwithinV_vs_family_prior_json']:.2e} "
              f"rwVp dr={o['guard_rwithinVp_vs_family_prior_json']:.2e}")
    # aggregate + policy comparison + paired t-CI on the +0.021 component
    agg = {k: float(np.mean([out[s][k] for s in out])) for k in
           ["r_within_V", "r_within_Vprior", "prior_share", "greedy_V", "greedy_Vprior",
            "greedy_diff_V_minus_Vprior", "family_prior_baseline_corr"]}
    policy_corr = p3["aggregate"]["pooled"]["arms"]["0.0"]["mean_corr"]
    agg["trained_policy_corr_shipped"] = policy_corr
    agg["greedyV_minus_policy"] = agg["greedy_V"] - policy_corr
    # per-seed greedy minus per-seed shipped policy arm (paired by seed)
    diffs = np.array([out[s]["greedy_V"] - p3["per_seed"][s]["pooled"]["arms"]["0.0"]["corr"]
                      for s in ["seed0", "seed1", "seed2"]])
    tci = stats.t.interval(0.95, df=2, loc=diffs.mean(), scale=stats.sem(diffs, ddof=1))
    agg["greedyV_minus_policy_per_seed"] = [float(x) for x in diffs]
    agg["greedyV_minus_policy_t_ci_df2"] = [float(tci[0]), float(tci[1])]
    # paired greedy V vs greedy Vprior per seed
    d2 = np.array([out[s]["greedy_diff_V_minus_Vprior"] for s in ["seed0", "seed1", "seed2"]])
    tci2 = stats.t.interval(0.95, df=2, loc=d2.mean(), scale=stats.sem(d2, ddof=1))
    agg["greedy_diff_t_ci_df2"] = [float(tci2[0]), float(tci2[1])]
    out["aggregate"] = agg
    print("\nAGG:", json.dumps(agg, indent=1))
    json.dump(out, open(OUT, "w"), indent=1)
    print("saved", OUT)


if __name__ == "__main__":
    main()
