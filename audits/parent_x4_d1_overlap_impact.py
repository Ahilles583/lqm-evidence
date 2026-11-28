#!/usr/bin/env python3
"""Parent independent check of X4-01 (D1 train/eval window overlap).
Reconstructs global window starts by replaying p1_collect_real.py selection
logic on live candles, matches shipped eval tasks by sy, then retrains V_learn
(a) on all eval rows and (b) excluding overlapping eval rows.
Reports Pearson r(V_learn, correctness) for D1 under both, per seed.
"""
import glob, os, json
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


R = _LQM_ROOT
CANDLES = os.path.join(os.environ.get("SCREENER_DATA", os.path.expanduser("~/crypto-screener/data")), "candles")
K, M = 32, 16
DAY = 86400

def load_assets():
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
        runs, cur = [], [days[0]]
        for a, b in zip(days, days[1:]):
            if b == a + 1: cur.append(b)
            else: runs.append(cur); cur = [b]
        runs.append(cur)
        lr = [r for r in runs if len(r) >= K + M + 10]
        if lr:
            assets[base] = [[closes[dd] for dd in r] for r in lr]
    return assets

def starts_for(assets, seed, split, n):
    rng = np.random.default_rng(seed * 7919 + (0 if split == "train" else 104729))
    out = []
    for base, runs in assets.items():
        for ri, series in enumerate(runs):
            ms = len(series) - (K + M)
            if ms < 1: continue
            st = rng.choice(ms + 1, size=min(n, ms + 1), replace=False)
            for x in st:
                out.append((base, ri, int(x)))
    return out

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

def arima_ref(sx, sy, qx, p=3):
    order = np.argsort(sx[:, 0]); y = sy[order]
    if len(y) <= p: return np.full(len(qx), y.mean())
    X = np.array([y[i:i + p] for i in range(len(y) - p)]); Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    hist = list(y[-p:]); out = np.zeros(len(qx))
    for qi in np.argsort(qx[:, 0]):
        nxt = float(np.dot(hist[-p:], w)); out[qi] = nxt; hist.append(nxt)
    return out

def knn_p(sx, sy, qx, k=3):
    d = ((qx[:, None, :] - sx[None, :, :]) ** 2).sum(-1)
    idx = np.argsort(d, axis=1)[:, :k]
    return sy[idx].mean(1)

def ridge_p(sx, sy, qx, lam=1.0):
    w = np.linalg.solve(sx.T @ sx + lam * np.eye(sx.shape[1]), sx.T @ sy)
    return qx @ w

def v_boot(rec, tool, B=8, seed=0):
    sx, sy, qx = np.array(rec["sx"]), np.array(rec["sy"]), np.array(rec["qx"])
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

def v_old_real(rec, tool):
    pred = np.array(rec["preds"][tool]); sy = np.array(rec["sy"])
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in rec["preds"].keys() if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others)
    return 0.5 * v1 + 0.5 * agree / len(others)

def build_rows(recs, tools):
    rows, corr = [], []
    for ti, rec in enumerate(recs):
        sx, sy, qx = np.array(rec["sx"]), np.array(rec["sy"]), np.array(rec["qx"])
        ref = arima_ref(sx, sy, qx)
        for tj, tool in enumerate(tools):
            sr = float(-np.abs(np.array(rec["preds"][tool]) - ref).mean() / (np.std(sy) + 1e-6))
            sb = v_boot(rec, tool, seed=ti)
            so = v_old_real(rec, tool)
            oh = [0.0] * len(tools); oh[tj] = 1.0
            pred = np.array(rec["preds"][tool])
            pstats = [float(pred.mean()), float(pred.std()), float(np.abs(pred - ref).mean()),
                      float((pred > sy.max()).mean()), float((pred < sy.min()).mean())]
            rows.append(list(rec["feats"]) + oh + [sr, sb, so] + pstats)
            corr.append(rec["corr"][tool])
    return np.array(rows, dtype=np.float64), np.array(corr)

def main():
    assets_all = load_assets()
    data = json.load(open(R + "/results/p1/preds_real.json"))
    tools = ["knn", "ridge", "gp", "arima", "ode_solver"]
    out = {}
    for seed in range(5):
        skey = f"seed{seed}"
        sdata = data["seeds"][skey]
        shipped_assets = sorted({r["asset"] for r in sdata["eval"] if r["domain"] == "D1"})
        assets = {b: assets_all[b] for b in shipped_assets if b in assets_all}
        tr_starts = starts_for(assets, seed, "train", 2)
        ev_starts = starts_for(assets, seed, "eval", 1)
        # map (base, start) -> train windows for overlap test
        tr_by_asset = {}
        for base, ri, st in tr_starts:
            tr_by_asset.setdefault(base, []).append((st, st + K + M))
        # match shipped eval tasks to reconstructed starts by sy
        d1ev = [r for r in sdata["eval"] if r["domain"] == "D1"]
        overlap_flag = []
        matched = 0
        cand_by_asset = {}
        for base, ri, st in ev_starts:
            series = assets[base][ri]
            y = np.array(series[st:st + K + M])
            sym, sys = y[:K].mean(), y[:K].std() + 1e-6
            sy = (y[:K] - sym) / sys
            cand_by_asset.setdefault(base, []).append((st, sy))
        for rec in d1ev:
            base = rec["asset"]; sy = np.array(rec["sy"])
            hit = None
            for st, csy in cand_by_asset.get(base, []):
                if np.allclose(sy, csy, atol=1e-6):
                    hit = st; break
            if hit is None:
                overlap_flag.append(None)  # unmatched -> cannot determine
            else:
                matched += 1
                q0, q1 = hit + K, hit + K + M
                ov = any(min(q1, t1) > max(q0, t0) for t0, t1 in tr_by_asset.get(base, []))
                overlap_flag.append(ov)
        d1tr = [r for r in sdata["train"] if r["domain"] == "D1"]
        Xtr, Ctr = build_rows(d1tr, tools)
        Xev, Cev = build_rows(d1ev, tools)
        # row-level overlap mask (5 tool rows per task)
        row_ov = np.array([f for f in overlap_flag for _ in tools], dtype=object)
        keep = np.array([f is False for f in row_ov])
        v_all = train_learned(Xtr, Ctr, Xev, seed=seed)
        r_all = stats.pearsonr(v_all, Cev)[0]
        v_clean = train_learned(Xtr, Ctr, Xev[keep], seed=seed)
        r_clean = stats.pearsonr(v_clean, Cev[keep])[0] if keep.sum() > 10 else float("nan")
        n_ov = sum(1 for f in overlap_flag if f is True)
        n_un = sum(1 for f in overlap_flag if f is None)
        out[skey] = {"n_eval_tasks": len(d1ev), "matched": matched,
                     "overlapping": n_ov, "unmatched": n_un,
                     "r_all": float(r_all), "r_nonoverlap": float(r_clean),
                     "n_rows_kept": int(keep.sum())}
        print(skey, json.dumps(out[skey]))
    agg_r_all = float(np.mean([v["r_all"] for v in out.values()]))
    agg_r_clean = float(np.nanmean([v["r_nonoverlap"] for v in out.values()]))
    print("AGG r_all:", round(agg_r_all, 4), "r_nonoverlap:", round(agg_r_clean, 4))
    with open(R + "/audits/parent_x4_d1_overlap_impact.json", "w") as f:
        json.dump({"per_seed": out, "agg_r_all": agg_r_all, "agg_r_nonoverlap": agg_r_clean}, f, indent=1)

if __name__ == "__main__":
    main()