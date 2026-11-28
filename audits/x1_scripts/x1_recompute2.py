#!/usr/bin/env python3
"""X1 audit part 2: V_learn circularity tests + V_phys robustness + D2 dependence checks.
From preds_real.json only. Own implementations."""
import json, os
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
PREDS = os.path.join(REPO, "results/p1/preds_real.json")
OUT = os.path.join(REPO, "audits/x1_scripts/x1_recompute2_out.json")

def arima_ref(sx, sy, qx, p=3):
    order = np.argsort(sx[:, 0]); y = sy[order]
    if len(y) <= p: return np.full(len(qx), y.mean())
    X = np.array([y[i:i+p] for i in range(len(y)-p)]); Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    hist = list(y[-p:]); out = np.zeros(len(qx))
    for qi in np.argsort(qx[:, 0]):
        nxt = float(np.dot(hist[-p:], w)); out[qi] = nxt; hist.append(nxt)
    return out

def v_old_parts(rec, tool):
    sy = np.array(rec["sy"], dtype=np.float64)
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    lo, hi = sy.min() - 3*sy.std(), sy.max() + 3*sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in rec["preds"] if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o], dtype=np.float64)).mean() < 0.5) for o in others)
    return 0.5*v1 + 0.5*agree/len(others), v1, agree/len(others)

def knn_p(sx, sy, qx, k=5):
    d = ((qx[:, None, :] - sx[None, :, :])**2).sum(-1)
    idx = np.argsort(d, axis=1)[:, :min(k, len(sx))]
    return sy[idx].mean(1)

def ridge_p(sx, sy, qx, lam=1.0):
    d = sx.shape[1]
    w = np.linalg.solve(sx.T @ sx + lam*np.eye(d), sx.T @ sy)
    return qx @ w

def v_boot(rec, tool, B=8, seed=0):
    sx, sy, qx = (np.array(rec[k], dtype=np.float64) for k in ("sx","sy","qx"))
    sx5 = np.zeros((len(sx),5)); sx5[:, :sx.shape[1]] = sx
    qx5 = np.zeros((len(qx),5)); qx5[:, :qx.shape[1]] = qx
    rng = np.random.default_rng(seed); n=len(sy); preds=[]
    for b in range(B):
        idx = rng.choice(n, size=n, replace=True)
        try:
            preds.append(knn_p(sx5[idx], sy[idx], qx5) if tool=="knn" else ridge_p(sx5[idx], sy[idx], qx5))
        except Exception:
            continue
    if len(preds) < 2: return 0.0
    return float(-np.std(np.stack(preds), axis=0).mean() / (np.std(sy)+1e-6))

def v_phys(rec, tool, scale_mode="protocol"):
    m = rec["meta"]; a, b = m["a"], m["b"]
    pred_std = np.array(rec["preds"][tool], dtype=np.float64)
    prey_pred = np.maximum(pred_std * rec["ys"] + rec["ym"], 1e-6)
    sy = np.array(rec["sy"], dtype=np.float64)
    pred_true = np.maximum(np.array(m["pred_true"])[len(sy):], 1e-6)
    H = b*prey_pred - np.log(prey_pred) + a*pred_true - np.log(pred_true)
    H0 = m["H_support_mean"]
    if scale_mode == "protocol":
        prey_s = np.maximum(np.array(m["prey_true"])[:len(sy)], 1e-6)
        pred_s = np.maximum(np.array(m["pred_true"])[:len(sy)], 1e-6)
        H_s = m["b"]*prey_s - np.log(prey_s) + m["a"]*pred_s - np.log(pred_s)
        scale = float(np.std(H_s)) + 1e-6
    elif scale_mode == "no_norm":
        scale = 1.0
    return float(-np.mean(np.abs(H - H0)) / scale)

def main():
    data = json.load(open(PREDS))
    out = {"V_learn": {}, "V_phys": {}, "D2_depend": {}}
    for dom in ["D1", "D2"]:
        per_seed = {}
        for skey, sdata in data["seeds"].items():
            tr = [r for r in sdata["train"] if r["domain"]==dom]
            ev = [r for r in sdata["eval"] if r["domain"]==dom]
            tools = sorted(ev[0]["preds"].keys())
            # --- D2: V_learn trained on seed s, evaluated on seed s (paper) ---
            # build feature rows EXACTLY like p1_run_replication.build_rows
            def build(recs, with_meta=False):
                rows, C, tidx, task = [], [], [], []
                for ti, rec in enumerate(recs):
                    sx, sy, qx = (np.array(rec[k], dtype=np.float64) for k in ("sx","sy","qx"))
                    ref = arima_ref(sx, sy, qx)
                    for tj, tool in enumerate(tools):
                        sr = float(-np.abs(np.array(rec["preds"][tool]) - ref).mean() / (np.std(sy)+1e-6))
                        sb = v_boot(rec, tool, seed=ti)
                        so, _, _ = v_old_parts(rec, tool)
                        base = list(rec["feats"])
                        oh = [0.0]*len(tools); oh[tj] = 1.0
                        pred = np.array(rec["preds"][tool], dtype=np.float64)
                        pstats = [float(pred.mean()), float(pred.std()),
                                  float(np.abs(pred - ref).mean()),
                                  float((pred > sy.max()).mean()), float((pred < sy.min()).mean())]
                        rows.append(base + oh + [sr, sb, so] + pstats)
                        C.append(rec["corr"][tool]); tidx.append(tj); task.append(ti)
                return np.array(rows, dtype=np.float64), np.array(C), np.array(tidx), np.array(task)
            Xtr, Ctr, _, _ = build(tr)
            Xev, Cev, ttev, tev = build(ev)
            # own MLP (numpy, since torch MLP reproduces only with torch; use torch for fidelity)
            import torch, torch.nn as nn
            mu, sd = Xtr.mean(0), Xtr.std(0)+1e-6
            Xtr_n, Xev_n = (Xtr-mu)/sd, (Xev-mu)/sd
            torch.manual_seed(int(skey[-1]))
            head = nn.Sequential(nn.Linear(Xtr_n.shape[1],64), nn.ReLU(),
                                 nn.Linear(64,64), nn.ReLU(), nn.Linear(64,1))
            opt = torch.optim.Adam(head.parameters(), lr=1e-3)
            Xt = torch.tensor(Xtr_n, dtype=torch.float32); Ct = torch.tensor(Ctr, dtype=torch.float32)
            bce = nn.BCEWithLogitsLoss()
            for _ in range(400):
                opt.zero_grad(); loss = bce(head(Xt).squeeze(-1), Ct); loss.backward(); opt.step()
            with torch.no_grad():
                sc = torch.sigmoid(head(torch.tensor(Xev_n, dtype=torch.float32))).squeeze(-1).numpy().astype(np.float64)
            r_own = float(stats.pearsonr(sc, Cev)[0])
            # ablation A: drop V_ref/V_boot/V_old signal features (indices: len(feats)+n_tools .. +3)
            nf = len(tr[0]["feats"]); ntool = len(tools)
            sig_lo = nf + ntool
            keep = list(range(sig_lo))  # drop signals AND pstats (everything after)
            Xtr_a = Xtr[:, keep]; Xev_a = Xev[:, keep]
            mu2, sd2 = Xtr_a.mean(0), Xtr_a.std(0)+1e-6
            torch.manual_seed(int(skey[-1]))
            head2 = nn.Sequential(nn.Linear(Xtr_a.shape[1],64), nn.ReLU(),
                                  nn.Linear(64,64), nn.ReLU(), nn.Linear(64,1))
            opt2 = torch.optim.Adam(head2.parameters(), lr=1e-3)
            Xt2 = torch.tensor((Xtr_a-mu2)/sd2, dtype=torch.float32)
            Ct2 = torch.tensor(Ctr, dtype=torch.float32)
            for _ in range(400):
                opt2.zero_grad(); loss = bce(head2(Xt2).squeeze(-1), Ct2); loss.backward(); opt2.step()
            with torch.no_grad():
                sc2 = torch.sigmoid(head2(torch.tensor((Xev_a-mu2)/sd2, dtype=torch.float32))).squeeze(-1).numpy().astype(np.float64)
            r_nosig = float(stats.pearsonr(sc2, Cev)[0])
            per_seed[skey] = {"r_own_reimpl": r_own, "r_no_signals": r_nosig}
        out["V_learn"][dom] = per_seed
        print(dom, json.dumps(per_seed, indent=1))
    # V_learn transfer across seeds (D1): train seed0 -> eval seed1..4
    print("transfer...")
    dom = "D1"
    tr0 = [r for r in data["seeds"]["seed0"]["train"] if r["domain"]==dom]
    tools = sorted(tr0[0]["preds"].keys())
    def build(recs):
        rows, C = [], []
        for rec in recs:
            sx, sy, qx = (np.array(rec[k], dtype=np.float64) for k in ("sx","sy","qx"))
            ref = arima_ref(sx, sy, qx)
            for tj, tool in enumerate(tools):
                sr = float(-np.abs(np.array(rec["preds"][tool]) - ref).mean() / (np.std(sy)+1e-6))
                sb = v_boot(rec, tool, seed=0)
                so, _, _ = v_old_parts(rec, tool)
                base = list(rec["feats"]); oh=[0.0]*len(tools); oh[tj]=1.0
                pred = np.array(rec["preds"][tool], dtype=np.float64)
                pstats = [float(pred.mean()), float(pred.std()),
                          float(np.abs(pred - ref).mean()),
                          float((pred > sy.max()).mean()), float((pred < sy.min()).mean())]
                rows.append(base+oh+[sr,sb,so]+pstats); C.append(rec["corr"][tool])
        return np.array(rows, dtype=np.float64), np.array(C)
    Xtr, Ctr = build(tr0)
    import torch, torch.nn as nn
    mu, sd = Xtr.mean(0), Xtr.std(0)+1e-6
    torch.manual_seed(0)
    head = nn.Sequential(nn.Linear(Xtr.shape[1],64), nn.ReLU(),
                         nn.Linear(64,64), nn.ReLU(), nn.Linear(64,1))
    opt = torch.optim.Adam(head.parameters(), lr=1e-3)
    Xt = torch.tensor((Xtr-mu)/sd, dtype=torch.float32); Ct = torch.tensor(Ctr, dtype=torch.float32)
    bce = nn.BCEWithLogitsLoss()
    for _ in range(400):
        opt.zero_grad(); loss = bce(head(Xt).squeeze(-1), Ct); loss.backward(); opt.step()
    transf = {}
    for skey in ["seed1","seed2","seed3","seed4"]:
        ev = [r for r in data["seeds"][skey]["eval"] if r["domain"]==dom]
        Xev, Cev = build(ev)
        with torch.no_grad():
            sc = torch.sigmoid(head(torch.tensor((Xev-mu)/sd, dtype=torch.float32))).squeeze(-1).numpy().astype(np.float64)
        transf[skey] = float(stats.pearsonr(sc, Cev)[0])
    out["V_learn"]["D1_transfer_from_seed0"] = transf
    print("D1 transfer seed0->:", transf)
    json.dump(out, open(OUT, "w"), indent=1)

if __name__ == "__main__":
    main()
