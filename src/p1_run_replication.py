#!/usr/bin/env python3
"""P1-replication step 2: verifier arms on REAL preds per protocol.md. Run ONCE.
Arms: V_old_real, V_ref, V_boot, V_learn (per-domain), V_phys (D2 only).
Verdict thresholds pre-registered; no post-hoc tuning.
"""
import json, os, math, time
import numpy as np
from scipy import stats

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "results", "p1")
N_BOOT = 2000
BOOT_SEED = 20261117
FAIL_THR = 0.5

def arr(rec, k): return np.array(rec[k], dtype=np.float64)

def tools_of(rec):
    return sorted(rec["preds"].keys())

def v_old_real(rec, tool):
    pred = np.array(rec["preds"][tool]); sy = arr(rec, "sy")
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in tools_of(rec) if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others)
    return 0.5 * v1 + 0.5 * agree / len(others)

def arima_ref(sx, sy, qx, p=3):
    order = np.argsort(sx[:, 0]); y = sy[order]
    if len(y) <= p: return np.full(len(qx), y.mean())
    X = np.array([y[i:i + p] for i in range(len(y) - p)]); Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    hist = list(y[-p:]); out = np.zeros(len(qx))
    for qi in np.argsort(qx[:, 0]):
        nxt = float(np.dot(hist[-p:], w)); out[qi] = nxt; hist.append(nxt)
    return out

def v_ref(rec, tool, ref):
    pred = np.array(rec["preds"][tool]); scale = np.std(arr(rec, "sy")) + 1e-6
    return float(-np.abs(pred - ref).mean() / scale)

def knn_p(sx, sy, qx, k=5):
    d = ((qx[:, None, :] - sx[None, :, :]) ** 2).sum(-1)
    idx = np.argsort(d, axis=1)[:, :min(k, len(sx))]
    return sy[idx].mean(1)

def ridge_p(sx, sy, qx, lam=1.0):
    d = sx.shape[1]
    w = np.linalg.solve(sx.T @ sx + lam * np.eye(d), sx.T @ sy)
    return qx @ w

def v_boot(rec, tool, B=8, seed=0):
    sx, sy, qx = arr(rec, "sx"), arr(rec, "sy"), arr(rec, "qx")
    sx5 = np.zeros((len(sx), 5)); sx5[:, :sx.shape[1]] = sx
    qx5 = np.zeros((len(qx), 5)); qx5[:, :qx.shape[1]] = qx
    rng = np.random.default_rng(seed); n = len(sy); preds = []
    for b in range(B):
        idx = rng.choice(n, size=n, replace=True)
        try:
            if tool in ("knn",): preds.append(knn_p(sx5[idx], sy[idx], qx5))
            else: preds.append(ridge_p(sx5[idx], sy[idx], qx5))
        except Exception: continue
    if len(preds) < 2: return 0.0
    scale = np.std(sy) + 1e-6
    return float(-np.std(np.stack(preds), axis=0).mean() / scale)

def v_phys(rec, tool):
    """D2 only: H-drift along (prey_pred_raw, pred_true) with meta a,b."""
    m = rec["meta"]; a, b = m["a"], m["b"]
    pred_std = np.array(rec["preds"][tool])
    prey_pred = pred_std * rec["ys"] + rec["ym"]
    prey_pred = np.maximum(prey_pred, 1e-6)
    pred_true = np.array(m["pred_true"])[len(arr(rec, "sy")):]
    pred_true = np.maximum(pred_true, 1e-6)
    H = b * prey_pred - np.log(prey_pred) + a * pred_true - np.log(pred_true)
    H0 = m["H_support_mean"]
    # scale per protocol: std(H_support)+1e-6. Support H computed on true support trajectory (meta).
    prey_s = np.array(m["prey_true"])[:len(arr(rec, "sy"))]
    pred_s = np.array(m["pred_true"])[:len(arr(rec, "sy"))]
    H_s = m["b"] * prey_s - np.log(prey_s) + m["a"] * pred_s - np.log(pred_s)
    scale = float(np.std(H_s)) + 1e-6
    return float(-np.mean(np.abs(H - H0)) / scale)

def build_rows(recs, domain):
    rows, s_ref, s_boot, s_old, s_phys, corr, tidx, task_id = [], [], [], [], [], [], [], []
    tools = sorted(recs[0]["preds"].keys())
    for ti, rec in enumerate(recs):
        sx, sy, qx = arr(rec, "sx"), arr(rec, "sy"), arr(rec, "qx")
        ref = arima_ref(sx, sy, qx)
        for tj, tool in enumerate(tools):
            sr = v_ref(rec, tool, ref); sb = v_boot(rec, tool, seed=ti)
            so = v_old_real(rec, tool)
            sp = v_phys(rec, tool) if domain == "D2" else float("nan")
            base = list(rec["feats"])
            oh = [0.0] * len(tools); oh[tj] = 1.0
            pred = np.array(rec["preds"][tool])
            pstats = [float(pred.mean()), float(pred.std()), float(np.abs(pred - ref).mean()),
                      float((pred > sy.max()).mean()), float((pred < sy.min()).mean())]
            rows.append(base + oh + [sr, sb, so] + pstats)
            s_ref.append(sr); s_boot.append(sb); s_old.append(so); s_phys.append(sp)
            corr.append(rec["corr"][tool]); tidx.append(tj); task_id.append(ti)
    return (np.array(rows, dtype=np.float64), np.array(s_ref), np.array(s_boot),
            np.array(s_old), np.array(s_phys), np.array(corr), np.array(tidx),
            np.array(task_id), tools)

def train_learned(Xtr, Ctr, Xev, epochs=400, seed=0):
    import torch, torch.nn as nn
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
    Xtr_n, Xev_n = (Xtr - mu) / sd, (Xev - mu) / sd
    torch.manual_seed(seed)
    head = nn.Sequential(nn.Linear(Xtr_n.shape[1], 64), nn.ReLU(),
                         nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1)).to(dev)
    opt = torch.optim.Adam(head.parameters(), lr=1e-3)
    Xt = torch.tensor(Xtr_n, dtype=torch.float32, device=dev)
    Ct = torch.tensor(Ctr, dtype=torch.float32, device=dev)
    bce = nn.BCEWithLogitsLoss()
    for ep in range(epochs):
        opt.zero_grad(); loss = bce(head(Xt).squeeze(-1), Ct); loss.backward(); opt.step()
    with torch.no_grad():
        return torch.sigmoid(head(torch.tensor(Xev_n, dtype=torch.float32, device=dev))).squeeze(-1).cpu().numpy().astype(np.float64)

def corr_stats(score, corr, task_id, label):
    mask = np.isfinite(score) & np.isfinite(corr)
    s, c, tid = score[mask], corr[mask], task_id[mask]
    if len(s) > 3 and np.std(s) > 1e-9:
        r, p = stats.pearsonr(s, c); rho, _ = stats.spearmanr(s, c)
    else:
        r, p, rho = 0.0, 1.0, 0.0
    fail = c < FAIL_THR; pas = ~fail
    def sub_r(m):
        if m.sum() > 3 and np.std(s[m]) > 1e-9:
            return float(stats.pearsonr(s[m], c[m])[0])
        return 0.0
    r_fail, r_pass = sub_r(fail), sub_r(pas)
    # bootstrap CI over TASKS (cluster), 2000 reps
    rng = np.random.default_rng(BOOT_SEED)
    utids = np.unique(tid)
    by_task = {t: np.where(tid == t)[0] for t in utids}
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(utids, size=len(utids), replace=True)
        idx = np.concatenate([by_task[t] for t in pick])
        ss, cc = s[idx], c[idx]
        if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    boots.sort()
    ci = (boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]) if boots else (float("nan"), float("nan"))
    return {"label": label, "n": int(len(s)), "r": float(r), "p": float(p), "rho": float(rho),
            "ci95_task_bootstrap": [float(ci[0]), float(ci[1])],
            "r_fail": r_fail, "r_pass": r_pass, "n_fail": int(fail.sum()), "n_pass": int(pas.sum())}

def per_tool(score, corr, tidx, tools):
    out = {}
    for tj, t in enumerate(tools):
        m = tidx == tj
        if m.sum() > 3 and np.std(score[m]) > 1e-9:
            r, p = stats.pearsonr(score[m], corr[m])
        else:
            r, p = 0.0, 1.0
        out[t] = {"r": float(r), "p": float(p), "n": int(m.sum())}
    return out

def main():
    t0 = time.time()
    data = json.load(open(os.path.join(OUT, "preds_real.json")))
    results = {}
    for domain in ["D1", "D2"]:
        arms_agg = {}
        per_seed = {}
        for skey, sdata in data["seeds"].items():
            tr = [r for r in sdata["train"] if r["domain"] == domain]
            ev = [r for r in sdata["eval"] if r["domain"] == domain]
            if not ev: continue
            Xtr, sr_tr, sb_tr, so_tr, sp_tr, Ctr, tt_tr, ti_tr, tools = build_rows(tr, domain)
            Xev, sr_ev, sb_ev, so_ev, sp_ev, Cev, tt_ev, ti_ev, _ = build_rows(ev, domain)
            seed_i = int(skey[-1])
            learned = train_learned(Xtr, Ctr, Xev, seed=seed_i)
            arms = {"V_old_real": so_ev, "V_ref": sr_ev, "V_boot": sb_ev, "V_learn": learned}
            if domain == "D2": arms["V_phys"] = sp_ev
            rep = {}
            for name, sc in arms.items():
                st = corr_stats(sc, Cev, ti_ev, name)
                st["per_tool"] = per_tool(sc, Cev, tt_ev, tools)
                rep[name] = st
            per_seed[skey] = rep
            line = " ".join(f"{k}:r={v['r']:+.3f}" for k, v in rep.items())
            print(f"[{time.time()-t0:.0f}s] {domain} {skey} {line}", flush=True)
        # aggregate across seeds
        agg = {}
        for name in per_seed[next(iter(per_seed))]:
            rs = [per_seed[s][name]["r"] for s in per_seed]
            cis = [per_seed[s][name]["ci95_task_bootstrap"] for s in per_seed]
            rf = [per_seed[s][name]["r_fail"] for s in per_seed]
            rp = [per_seed[s][name]["r_pass"] for s in per_seed]
            agg[name] = {"mean_r": float(np.mean(rs)), "std_r": float(np.std(rs)),
                         "mean_r_fail": float(np.mean(rf)), "mean_r_pass": float(np.mean(rp)),
                         "ci_lo_mean": float(np.mean([c[0] for c in cis])),
                         "ci_hi_mean": float(np.mean([c[1] for c in cis]))}
        results[domain] = {"per_seed": per_seed, "aggregate": agg}
        with open(os.path.join(OUT, "replication.json"), "w") as f:
            json.dump({"config": {"n_boot": N_BOOT, "boot_seed": BOOT_SEED, "fail_thr": FAIL_THR},
                       "results": results}, f, indent=1)
    # verdict per protocol
    verdict = {}
    for domain in ["D1", "D2"]:
        if domain not in results: continue
        agg = results[domain]["aggregate"]
        old = agg["V_old_real"]; mr = old["mean_r"]
        mech = abs(old["mean_r_fail"]) > abs(old["mean_r_pass"])
        if mr < -0.1 and mech:
            v = "INVERSION-CONFIRMED"
        elif mr > 0.1:
            v = "INVERSION-REFUTED"
        else:
            v = "INCONCLUSIVE"
        entry = {"verdict": v, "V_old_real_mean_r": mr, "mechanism_fail_gt_pass": mech}
        if domain == "D2" and "V_phys" in agg:
            ph = agg["V_phys"]["mean_r"]
            entry["V_phys_mean_r"] = ph
            entry["boundary_claim"] = bool(ph > 0 and mr < 0)
        learn = agg.get("V_learn", {}).get("mean_r", 0.0)
        entry["V_learn_mean_r"] = learn
        verdict[domain] = entry
    conf = [d for d in verdict if verdict[d]["verdict"] == "INVERSION-CONFIRMED"]
    refu = [d for d in verdict if verdict[d]["verdict"] == "INVERSION-REFUTED"]
    p1_holds = False
    for d in conf:
        e = verdict[d]
        if e.get("V_learn_mean_r", 0) > 0.2 or e.get("boundary_claim", False):
            p1_holds = True
    if len(refu) == 2:
        final = "P1-DOWNGRADE: inversion refuted on both real domains (synthetic-only scoped note)"
    elif p1_holds:
        final = "P1-CLAIM-HOLDS: inversion confirmed on >=1 real domain with learnability/boundary"
    else:
        final = "P1-INCONCLUSIVE: see per-domain verdicts"
    out = {"config": {"n_boot": N_BOOT, "boot_seed": BOOT_SEED, "fail_thr": FAIL_THR},
           "results": results, "verdict": verdict, "final": final}
    with open(os.path.join(OUT, "replication.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\n=== VERDICT ===", flush=True)
    print(json.dumps(verdict, indent=1), flush=True)
    print(final, flush=True)
    print(f"Saved replication.json; total {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()