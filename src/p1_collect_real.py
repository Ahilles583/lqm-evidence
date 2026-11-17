#!/usr/bin/env python3
"""P1-replication step 1: collect REAL-domain tasks + tool predictions (protocol.md).
D1: real daily candles (60 assets). D2: high-precision Lotka-Volterra trajectories.
Saves raw preds + correctness; NO verifier metrics here (separate script).
Stdlib + numpy + scipy only (no torch needed for collection).
"""
import json, os, glob, sys
import numpy as np
from scipy.integrate import solve_ivp

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "results", "p1")
os.makedirs(OUT, exist_ok=True)
CANDLES = os.path.join(os.environ.get("SCREENER_DATA", "/Users/sergeiklishin/hermes/crypto-screener/data"), "candles")
DAY = 86400
K, M = 32, 16
N_SEEDS = 5
D1_TRAIN_PER_ASSET, D1_EVAL_PER_ASSET = 2, 1   # windows per asset per seed
D2_TRAIN, D2_EVAL = 300, 150                    # tasks per seed

# ---------- tools (numpy/scipy, mirror b2_tools semantics) ----------
def knn_predict(sx, sy, qx, k=5):
    d = ((qx[:, None, :] - sx[None, :, :]) ** 2).sum(-1)
    idx = np.argsort(d, axis=1)[:, :min(k, len(sx))]
    return sy[idx].mean(1)

def ridge_predict(sx, sy, qx, lam=1.0):
    d = sx.shape[1]
    w = np.linalg.solve(sx.T @ sx + lam * np.eye(d), sx.T @ sy)
    return qx @ w

def gp_predict(sx, sy, qx, ls=1.0):
    def rbf(a, b):
        d2 = ((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)
        return np.exp(-d2 / (2 * ls ** 2))
    K = rbf(sx, sx) + 1e-2 * np.eye(len(sx))
    alpha = np.linalg.solve(K, sy)
    return rbf(qx, sx) @ alpha

def arima_predict(sx, sy, qx, p=3):
    order = np.argsort(sx[:, 0]); y = sy[order]
    if len(y) <= p:
        return np.full(len(qx), y.mean())
    X = np.array([y[i:i + p] for i in range(len(y) - p)]); Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    hist = list(y[-p:]); out = np.zeros(len(qx))
    for qi in np.argsort(qx[:, 0]):
        nxt = float(np.dot(hist[-p:], w)); out[qi] = nxt; hist.append(nxt)
    return out

def ode_predict(sx, sy, qx):
    """logistic fit dy/dt ~ a*y - b*y^2 (as b2_tools)."""
    order = np.argsort(sx[:, 0]); t = sx[order, 0]; y = sy[order]
    dt = np.diff(t); dy = np.diff(y); mid = 0.5 * (y[1:] + y[:-1])
    rate = dy / (dt + 1e-6)
    A = np.stack([mid, -mid ** 2], axis=1)
    coef = np.linalg.lstsq(A, rate, rcond=None)[0]
    a, b = coef
    def f(tt, yy): return [a * yy[0] - b * yy[0] ** 2]
    t_eval = qx[:, 0]
    t_lo = min(t[0], t_eval.min()) - 1e-3; t_hi = max(t[-1], t_eval.max()) + 1e-3
    sol = solve_ivp(f, [t_lo, t_hi], [y[0]], t_eval=np.sort(t_eval), max_step=0.1)
    out = np.zeros(len(qx))
    if sol.success and len(sol.y[0]) == len(t_eval):
        out[np.argsort(t_eval)] = sol.y[0]
    else:
        out[:] = y.mean()
    return out

def lv_fit_predict(sx_full, sy_raw, qx_full, ym, ys):
    """D2-only 6th tool: fit LV a,b from support prey finite-differences, integrate 2-species.
    sx_full: (n,2) [t, prey_raw]; sy_raw: prey raw; returns standardized prey pred."""
    order = np.argsort(sx_full[:, 0]); t = sx_full[order, 0]; y = sy_raw[order]
    dt = np.diff(t); dy = np.diff(y); mid = 0.5 * (y[1:] + y[:-1])
    rate = dy / (dt + 1e-6)
    # prey eq: dy/dt = a*y - b*y*pred ; pred unknown -> approximate pred~const c from support mean
    # fit a*y - b*y^2 surrogate then refine: use logistic coefficients as LV init (documented simplification)
    A = np.stack([mid, -mid ** 2], axis=1)
    coef = np.linalg.lstsq(A, rate, rcond=None)[0]
    a, b = float(coef[0]), float(coef[1])
    c, d = 0.8, 0.4  # fixed predator dynamics (protocol: tool has no access to predator obs)
    def f(tt, yy):
        prey, pred = yy
        return [a * prey - b * prey * pred, -c * pred + d * prey * pred]
    t_eval = qx_full[:, 0]
    t_lo = min(t[0], t_eval.min()) - 1e-6; t_hi = max(t[-1], t_eval.max()) + 1e-6
    sol = solve_ivp(f, [t_lo, t_hi], [y[0], 1.0], t_eval=np.sort(t_eval),
                    rtol=1e-6, atol=1e-9, max_step=0.05)
    out = np.zeros(len(qx_full))
    if sol.success and len(sol.y[0]) == len(t_eval):
        out[np.argsort(t_eval)] = sol.y[0]
    else:
        out[:] = y.mean()
    return (out - ym) / ys

def correctness(pred, qy, sy):
    base = np.abs(qy - sy.mean()).mean() + 1e-6
    mase = np.abs(pred - qy).mean() / base
    return float(np.clip(1.0 - mase, 0.0, 1.0))

def task_features(sx, sy, qx, ref_pred):
    f = [sy.mean(), sy.std(), float(((sy - sy.mean()) ** 3).mean() / (sy.std() ** 3 + 1e-6))]
    if sx.shape[1] >= 1:
        o = np.argsort(sx[:, 0]); ys = sy[o]
        ac = np.corrcoef(ys[:-1], ys[1:])[0, 1] if len(ys) > 2 else 0.0
        f.append(0.0 if np.isnan(ac) else ac)
    else:
        f.append(0.0)
    d = sx.shape[1]
    try:
        w = np.linalg.solve(sx.T @ sx + np.eye(d), sx.T @ sy)
        resid = float(np.std(sy - sx @ w))
    except Exception:
        resid = 1.0
    f.append(resid)
    f += [float(ref_pred.mean()), float(ref_pred.std())]
    f += [float(sx.shape[1]), float(len(sy))]
    return np.array(f, dtype=np.float64)

# ---------- D1: real candles ----------
def load_d1_assets():
    prio = {"binance": 0, "bybit": 1, "okx": 2}
    best = {}
    for f in glob.glob(CANDLES + "/*/*_1d.json"):
        ex = f.split("/")[-2]
        sym = os.path.basename(f).replace("_1d.json", "")
        base = sym.replace("-USDT-SWAP", "").replace("USDT", "")
        if base not in best or prio.get(ex, 9) < prio.get(best[base][0], 9):
            best[base] = (ex, f)
    assets = {}
    for base, (ex, f) in sorted(best.items()):
        d = json.load(open(f))
        bars = d if isinstance(d, list) else d.get("bars", d.get("candles", []))
        closes = {}
        for b in bars:
            if isinstance(b, dict):
                ts = b.get("ts", b.get("open_time", b.get("t"))); c = b.get("close", b.get("c"))
            else:
                ts, c = b[0], b[4]
            ts = int(ts); ts = ts // 1000 if ts > 10**12 else ts
            closes[ts // DAY] = float(c)
        days = sorted(closes)
        # contiguous runs
        runs, cur = [], [days[0]]
        for a, b in zip(days, days[1:]):
            if b == a + 1: cur.append(b)
            else: runs.append(cur); cur = [b]
        runs.append(cur)
        long_runs = [r for r in runs if len(r) >= K + M + 10]
        if long_runs:
            assets[base] = {"exchange": ex, "runs": [[closes[d] for d in r] for r in long_runs],
                            "run_days": long_runs}
    return assets

def make_d1_task(series, start, seed_jitter):
    """window: support series[start:start+K], query next M. standardize by support."""
    y = np.array(series[start:start + K + M], dtype=np.float64)
    sy_raw, qy_raw = y[:K], y[K:]
    ym, ys = sy_raw.mean(), sy_raw.std() + 1e-6
    sy, qy = (sy_raw - ym) / ys, (qy_raw - ym) / ys
    t = np.arange(K + M, dtype=np.float64)
    sx = np.stack([t[:K], sy], axis=1)      # time + standardized value (like G8 ODE fam)
    qx = np.stack([t[K:], np.zeros(M)], axis=1)
    return sx, sy, qx, qy, ym, ys

def run_tools_d1(sx, sy, qx, ym, ys):
    sx5 = np.zeros((len(sx), 5)); sx5[:, :sx.shape[1]] = sx
    qx5 = np.zeros((len(qx), 5)); qx5[:, :qx.shape[1]] = qx
    preds = {}
    preds["knn"] = knn_predict(sx5, sy, qx5)
    preds["ridge"] = ridge_predict(sx5, sy, qx5)
    preds["gp"] = gp_predict(sx5, sy, qx5)
    preds["arima"] = arima_predict(sx, sy, qx)
    # ode_solver in raw space then re-standardize (protocol rule)
    sx_raw = np.stack([sx[:, 0], sy * ys + ym], axis=1)
    preds["ode_solver"] = (ode_predict(sx_raw, sy * ys + ym, qx) - ym) / ys
    return preds

# ---------- D2: real LV trajectories ----------
def lv_H(prey, pred, a, b):
    return b * prey - np.log(prey) + a * pred - np.log(pred)

def make_d2_task(seed):
    rng = np.random.default_rng(seed)
    a, b = rng.uniform(0.5, 1.5), rng.uniform(0.1, 0.5)
    prey0, pred0 = rng.uniform(0.5, 2.0), rng.uniform(0.5, 2.0)
    c, d = 0.8, 0.4
    def f(tt, yy):
        prey, pred = yy
        return [a * prey - b * prey * pred, -c * pred + d * prey * pred]
    t_all = np.linspace(0, 4, K + M)
    sol = solve_ivp(f, [0, 4], [prey0, pred0], t_eval=t_all, rtol=1e-9, atol=1e-12)
    if not sol.success or sol.y.shape[1] != K + M:
        return None
    prey, pred = sol.y
    prey_obs = prey + rng.normal(0, 0.02, K + M)
    prey_obs = np.maximum(prey_obs, 1e-3)
    sy_raw, qy_raw = prey_obs[:K], prey_obs[K:]   # query truth = noisy obs (realistic)
    qy_true = prey[K:]                            # noiseless truth for diagnostics only
    ym, ys = sy_raw.mean(), sy_raw.std() + 1e-6
    sy, qy = (sy_raw - ym) / ys, (qy_raw - ym) / ys
    sx = np.stack([t_all[:K], sy], axis=1)
    qx = np.stack([t_all[K:], np.zeros(M)], axis=1)
    meta = {"a": float(a), "b": float(b), "prey0": float(prey0), "pred0": float(pred0),
            "t_all": t_all.tolist(), "prey_true": prey.tolist(), "pred_true": pred.tolist(),
            "H_support_mean": float(np.mean(lv_H(prey[:K], pred[:K], a, b)))}
    return sx, sy, qx, qy, ym, ys, sx[:K].copy(), sy_raw, qx, meta

def run_tools_d2(sx, sy, qx, ym, ys, sx_raw_full, sy_raw):
    preds = run_tools_d1(sx, sy, qx, ym, ys)  # same 5 tools
    preds["lv_solver"] = lv_fit_predict(sx_raw_full, sy_raw, qx, ym, ys)
    return preds

def collect_split(assets, n_d1_per_asset, n_d2, seed, split):
    recs = []
    rng = np.random.default_rng(seed * 7919 + (0 if split == "train" else 104729))
    # D1
    for base, info in assets.items():
        for run_i, series in enumerate(info["runs"]):
            max_start = len(series) - (K + M)
            if max_start < 1: continue
            starts = rng.choice(max_start + 1, size=min(n_d1_per_asset, max_start + 1), replace=False)
            for st in starts:
                sx, sy, qx, qy, ym, ys = make_d1_task(series, int(st), 0)
                preds = run_tools_d1(sx, sy, qx, ym, ys)
                ref = arima_predict(sx, sy, qx)
                rec = {"domain": "D1", "asset": base, "split": split, "seed": seed,
                       "sx": sx.tolist(), "sy": sy.tolist(), "qx": qx.tolist(), "qy": qy.tolist(),
                       "ym": ym, "ys": ys,
                       "feats": task_features(sx, sy, qx, ref).tolist(),
                       "preds": {t: p.tolist() for t, p in preds.items()},
                       "corr": {t: correctness(p, qy, sy) for t, p in preds.items()}}
                recs.append(rec)
    # D2
    made = 0
    s = seed * 1000000 + (0 if split == "train" else 500000)
    while made < n_d2:
        t = make_d2_task(s + made)
        if t is None:
            s += 1; continue
        sx, sy, qx, qy, ym, ys, sx_raw_full, sy_raw, qx_full, meta = t
        preds = run_tools_d2(sx, sy, qx, ym, ys, sx_raw_full, sy_raw)
        ref = arima_predict(sx, sy, qx)
        rec = {"domain": "D2", "task_id": s + made, "split": split, "seed": seed,
               "sx": sx.tolist(), "sy": sy.tolist(), "qx": qx.tolist(), "qy": qy.tolist(),
               "ym": ym, "ys": ys, "meta": meta,
               "feats": task_features(sx, sy, qx, ref).tolist(),
               "preds": {t: p.tolist() for t, p in preds.items()},
               "corr": {t: correctness(p, qy, sy) for t, p in preds.items()}}
        recs.append(rec); made += 1
    return recs

def main():
    import time
    t0 = time.time()
    assets = load_d1_assets()
    print(f"D1 assets with long runs: {len(assets)}", flush=True)
    out = {"config": {"K": K, "M": M, "n_seeds": N_SEEDS,
                      "d1_train_per_asset": D1_TRAIN_PER_ASSET, "d1_eval_per_asset": D1_EVAL_PER_ASSET,
                      "d2_train": D2_TRAIN, "d2_eval": D2_EVAL},
           "assets": list(assets), "seeds": {}}
    for seed in range(N_SEEDS):
        tr = collect_split(assets, D1_TRAIN_PER_ASSET, D2_TRAIN, seed, "train")
        ev = collect_split(assets, D1_EVAL_PER_ASSET, D2_EVAL, seed, "eval")
        out["seeds"][f"seed{seed}"] = {"train": tr, "eval": ev}
        n1tr = sum(r["domain"] == "D1" for r in tr); n1ev = sum(r["domain"] == "D1" for r in ev)
        print(f"[{time.time()-t0:.0f}s] seed{seed}: D1 train={n1tr} eval={n1ev}; D2 train={len(tr)-n1tr} eval={len(ev)-n1ev}", flush=True)
        with open(os.path.join(OUT, "preds_real.json"), "w") as f:
            json.dump(out, f)
    print(f"Saved preds_real.json; total {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    main()