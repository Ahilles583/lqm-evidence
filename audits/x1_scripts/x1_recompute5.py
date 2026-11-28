#!/usr/env python3
#!/usr/bin/env python3
"""X1 audit part 5: V_learn tool-prior baseline (circularity), pooled asset-cluster CI,
unclipped correctness sensitivity, zero-share of correctness, V_learn cross-domain transfer."""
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
OUT = os.path.join(REPO, "audits/x1_scripts/x1_recompute5_out.json")

def v_old(rec, tool):
    sy = np.array(rec["sy"], dtype=np.float64)
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in rec["preds"] if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o], dtype=np.float64)).mean() < 0.5) for o in others)
    return 0.5 * v1 + 0.5 * agree / len(others)

def mase_unclipped(rec, tool):
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    qy = np.array(rec["qy"], dtype=np.float64)
    sy = np.array(rec["sy"], dtype=np.float64)
    base = np.abs(qy - sy.mean()).mean() + 1e-6
    return float(1.0 - np.abs(pred - qy).mean() / base)

def main():
    data = json.load(open(PREDS))
    out = {}

    # ===== 1. Tool-prior baseline: score = mean train correctness of the tool (per seed, per domain)
    print("== 1. Tool-prior baseline vs V_learn ==")
    tp = {}
    for dom in ["D1", "D2"]:
        per_seed = {}
        for skey, sdata in data["seeds"].items():
            tr = [r for r in sdata["train"] if r["domain"] == dom]
            ev = [r for r in sdata["eval"] if r["domain"] == dom]
            tools = sorted(ev[0]["preds"].keys())
            prior = {t: float(np.mean([r["corr"][t] for r in tr])) for t in tools}
            S, C = [], []
            for rec in ev:
                for t in tools:
                    S.append(prior[t]); C.append(rec["corr"][t])
            per_seed[skey] = {"r_tool_prior": float(stats.pearsonr(np.array(S), np.array(C))[0]),
                              "prior": {t: round(v, 4) for t, v in prior.items()}}
        rs = [v["r_tool_prior"] for v in per_seed.values()]
        tp[dom] = {"per_seed": per_seed, "mean_r_tool_prior": float(np.mean(rs)),
                   "std": float(np.std(rs))}
        print(dom, "tool-prior mean r:", tp[dom]["mean_r_tool_prior"], "±", tp[dom]["std"])
        print("   priors seed0:", per_seed["seed0"]["prior"])
    out["tool_prior_baseline"] = tp

    # ===== 2. Pooled asset-cluster bootstrap (D1): all 5 seeds together, cluster = asset
    print("== 2. Pooled asset-cluster bootstrap (D1, cluster=asset, all seeds) ==")
    S, C, asset, seedv = [], [], [], []
    for skey, sdata in data["seeds"].items():
        for rec in [r for r in sdata["eval"] if r["domain"] == "D1"]:
            for t in sorted(rec["preds"]):
                S.append(v_old(rec, t)); C.append(rec["corr"][t])
                asset.append(rec["asset"]); seedv.append(skey)
    S, C, asset = np.array(S), np.array(C), np.array(asset)
    r_pooled = float(stats.pearsonr(S, C)[0])
    rng = np.random.default_rng(20261117)
    ua = np.unique(asset)
    by = {a: np.where(asset == a)[0] for a in ua}
    boots = []
    for _ in range(2000):
        pick = rng.choice(ua, size=len(ua), replace=True)
        idx = np.concatenate([by[a] for a in pick])
        ss, cc = S[idx], C[idx]
        if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    boots.sort()
    ci = [boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]]
    out["D1_pooled_asset_cluster"] = {"r": r_pooled, "ci95": ci, "n_assets": len(ua), "n_rows": len(S)}
    print(f"D1 pooled r={r_pooled:.4f}, asset-cluster CI [{ci[0]:.4f},{ci[1]:.4f}], {len(ua)} assets, {len(S)} rows")

    # same for D2 (cluster = task_id? tasks differ per seed; use seed-pooled task cluster)
    S2, C2, task2 = [], [], []
    for skey, sdata in data["seeds"].items():
        for ti, rec in enumerate([r for r in sdata["eval"] if r["domain"] == "D2"]):
            for t in sorted(rec["preds"]):
                S2.append(v_old(rec, t)); C2.append(rec["corr"][t])
                task2.append((skey, rec.get("task_id", ti)))
    S2, C2 = np.array(S2), np.array(C2)
    task2 = np.array([hash(t) for t in task2])  # unique per (seed,task)
    r2 = float(stats.pearsonr(S2, C2)[0])
    ut = np.unique(task2)
    byt = {t: np.where(task2 == t)[0] for t in ut}
    rng = np.random.default_rng(20261117)
    boots2 = []
    for _ in range(2000):
        pick = rng.choice(ut, size=len(ut), replace=True)
        idx = np.concatenate([byt[t] for t in pick])
        ss, cc = S2[idx], C2[idx]
        if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
            boots2.append(float(stats.pearsonr(ss, cc)[0]))
    boots2.sort()
    ci2 = [boots2[int(0.025 * len(boots2))], boots2[int(0.975 * len(boots2)) - 1]]
    out["D2_pooled_task_cluster"] = {"r": r2, "ci95": ci2, "n_tasks": len(ut), "n_rows": len(S2)}
    print(f"D2 pooled r={r2:.4f}, task-cluster CI [{ci2[0]:.4f},{ci2[1]:.4f}], {len(ut)} tasks, {len(S2)} rows")

    # ===== 3. Unclipped correctness (1-MASE, no clip) + zero share
    print("== 3. Clipping sensitivity ==")
    clip = {}
    for dom in ["D1", "D2"]:
        rs_clip, rs_unclip, zero_share = [], [], []
        for skey, sdata in data["seeds"].items():
            ev = [r for r in sdata["eval"] if r["domain"] == dom]
            Sc, Su, Ccl, Cun = [], [], [], []
            for rec in ev:
                for t in rec["preds"]:
                    Sc.append(v_old(rec, t)); Ccl.append(rec["corr"][t])
                    Su.append(v_old(rec, t)); Cun.append(mase_unclipped(rec, t))
            rs_clip.append(float(stats.pearsonr(np.array(Sc), np.array(Ccl))[0]))
            rs_unclip.append(float(stats.pearsonr(np.array(Su), np.array(Cun))[0]))
            zero_share.append(float(np.mean([c == 0.0 for c in Ccl])))
        clip[dom] = {"mean_r_clipped": float(np.mean(rs_clip)),
                     "mean_r_unclipped": float(np.mean(rs_unclip)),
                     "mean_zero_share": float(np.mean(zero_share))}
        print(dom, json.dumps(clip[dom]))
    out["clipping"] = clip

    # ===== 4. V_learn cross-domain transfer (D1-trained -> D2 eval, and reverse)
    # features: feats(8) + onehot(5/6) + signals(3) + pstats(5). D1 has 5 tools, D2 6 -> one-hot mismatch.
    # Use tool-name-aligned features: drop one-hot, keep the rest.
    print("== 4. V_learn cross-domain transfer (no one-hot) ==")
    import torch, torch.nn as nn
    def build_noh(recs, tools):
        rows, C = [], []
        for rec in recs:
            sx, sy, qx = (np.array(rec[k], dtype=np.float64) for k in ("sx", "sy", "qx"))
            # arima ref
            order = np.argsort(sx[:, 0]); y = sy[order]
            X = np.array([y[i:i + 3] for i in range(len(y) - 3)]); Y = y[3:]
            w = np.linalg.lstsq(X, Y, rcond=None)[0]
            hist = list(y[-3:]); out = np.zeros(len(qx))
            for qi in np.argsort(qx[:, 0]):
                nxt = float(np.dot(hist[-3:], w)); out[qi] = nxt; hist.append(nxt)
            ref = out
            for t in tools:
                so = v_old(rec, t)
                pred = np.array(rec["preds"][t], dtype=np.float64)
                sr = float(-np.abs(pred - ref).mean() / (np.std(sy) + 1e-6))
                pstats = [float(pred.mean()), float(pred.std()), float(np.abs(pred - ref).mean()),
                          float((pred > sy.max()).mean()), float((pred < sy.min()).mean())]
                rows.append(list(rec["feats"]) + [sr, so] + pstats)
                C.append(rec["corr"][t])
        return np.array(rows, dtype=np.float64), np.array(C)
    res = {}
    for train_dom, eval_dom in [("D1", "D2"), ("D2", "D1")]:
        tr = [r for r in data["seeds"]["seed0"]["train"] if r["domain"] == train_dom]
        ev = [r for r in data["seeds"]["seed0"]["eval"] if r["domain"] == eval_dom]
        tools = sorted(tr[0]["preds"].keys())
        Xtr, Ctr = build_noh(tr, tools)
        Xev, Cev = build_noh(ev, sorted(ev[0]["preds"].keys()))
        mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
        torch.manual_seed(0)
        head = nn.Sequential(nn.Linear(Xtr.shape[1], 64), nn.ReLU(), nn.Linear(64, 64), nn.ReLU(), nn.Linear(64, 1))
        opt = torch.optim.Adam(head.parameters(), lr=1e-3)
        Xt = torch.tensor((Xtr - mu) / sd, dtype=torch.float32)
        Ct = torch.tensor(Ctr, dtype=torch.float32)
        bce = nn.BCEWithLogitsLoss()
        for _ in range(400):
            opt.zero_grad(); loss = bce(head(Xt).squeeze(-1), Ct); loss.backward(); opt.step()
        with torch.no_grad():
            sc = torch.sigmoid(head(torch.tensor((Xev - mu) / sd, dtype=torch.float32))).squeeze(-1).numpy().astype(np.float64)
        res[f"{train_dom}_to_{eval_dom}"] = float(stats.pearsonr(sc, Cev)[0])
        print(f"transfer {train_dom} -> {eval_dom}: r = {res[f'{train_dom}_to_{eval_dom}']:+.3f}")
    out["V_learn_cross_domain"] = res

    json.dump(out, open(OUT, "w"), indent=1)
    print("saved", OUT)

if __name__ == "__main__":
    main()
