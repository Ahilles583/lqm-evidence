#!/usr/bin/env python3
"""X7 step 2+3: window construction (L=48, H=12, stride=H, series-disjoint 70/30
support/eval, seed 20261118) and 6 tools x 5 seeds on every eval window.

Tools (protocol, same six as G8/P1): arima (AR(p<=3, OLS)), ridge (lag features),
knn (lag-window kNN), gp (RBF kernel ridge proxy), ode_solver (logistic-growth fit),
core_icl (nearest-analog from support series). Fit on context window ONLY.
Failures (non-finite, explosion >1e6*context scale) recorded as failures, not dropped.

Output: results/x7/preds.json (per dataset, per seed: eval window records with
preds per tool, y_true, plus support window summary for V_learn).
"""
import json, math, os, sys, time
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(REPO, "data", "monash")
OUT = os.path.join(REPO, "results", "x7")
os.makedirs(OUT, exist_ok=True)

DATASETS = ["tourism_monthly", "hospital", "fred_md", "nn5_daily", "cif_2016", "m3_monthly"]
SEEDS = [20261118, 20261119, 20261120, 20261121, 20261122]
SPLIT_SEED = 20261118
L_DEFAULT, H_DEFAULT = 48, 12
MIN_SERIES = 24
MAX_SERIES = 60
TOOLS = ["arima", "ridge", "knn", "gp", "ode_solver", "core_icl"]


# ---------------- windows ----------------

def load_series(name):
    d = json.load(open(os.path.join(DATA, name, f"{name}.json")))
    sers = []
    for tg in d["series"]:
        s = np.array([np.nan if x is None else float(x) for x in tg], dtype=np.float64)
        sers.append(s)
    return d.get("ids", [str(i) for i in range(len(sers))]), sers


def interpolate_missing(y):
    """Linear interpolation for internal NaNs; leading/trailing NaNs -> trimmed by caller."""
    y = y.copy()
    n = len(y)
    idx = np.arange(n)
    good = np.isfinite(y)
    if good.all():
        return y
    if good.sum() < 2:
        return y
    y = np.interp(idx, idx[good], y[good])
    return y


def make_windows(y, L, H):
    """Non-overlapping eval windows, stride=H. Returns list of (ctx, fut)."""
    out = []
    n = len(y)
    start = L
    while start + H <= n:
        out.append((y[start - L:start], y[start:start + H]))
        start += H
    return out


# ---------------- tools (fit on context only) ----------------

def t_arima(ctx, H, p=3):
    y = np.asarray(ctx, dtype=np.float64)
    p = min(p, max(1, len(y) - 2))
    if len(y) <= p:
        return np.full(H, y.mean())
    X = np.array([y[i:i + p] for i in range(len(y) - p)])
    Y = y[p:]
    try:
        w = np.linalg.lstsq(X, Y, rcond=None)[0]
    except Exception:
        return np.full(H, y.mean())
    hist = list(y[-p:])
    out = np.zeros(H)
    for k in range(H):
        nxt = float(np.dot(hist[-p:], w))
        out[k] = nxt
        hist.append(nxt)
    return out


def lag_design(y, nlag):
    X = np.array([y[i:i + nlag] for i in range(len(y) - nlag)])
    Y = y[nlag:]
    return X, Y


def t_ridge(ctx, H, nlag=6, lam=1.0):
    y = np.asarray(ctx, dtype=np.float64)
    nlag = min(nlag, max(1, len(y) - 2))
    X, Y = lag_design(y, nlag)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xs = (X - mu) / sd
    w = np.linalg.solve(Xs.T @ Xs + lam * np.eye(nlag), Xs.T @ Y)
    hist = list(y[-nlag:])
    out = np.zeros(H)
    for k in range(H):
        v = np.array(hist[-nlag:])
        vs = (v - mu) / sd
        nxt = float(vs @ w)
        out[k] = nxt
        hist.append(nxt)
    return out


def t_knn(ctx, H, k=5, nlag=6):
    y = np.asarray(ctx, dtype=np.float64)
    nlag = min(nlag, max(1, len(y) - 2))
    X, Y = lag_design(y, nlag)
    hist = list(y[-nlag:])
    out = np.zeros(H)
    for _ in range(H):
        v = np.array(hist[-nlag:])
        d = ((X - v) ** 2).sum(1)
        idx = np.argsort(d)[:min(k, len(X))]
        out_k = Y[idx].mean()
        hist.append(float(out_k))
    return out


def t_gp(ctx, H, nlag=6, lam=1.0, sigma=1.0):
    """RBF kernel ridge: alpha = K^-1 y; pred = k(x*, X) alpha (kernel ridge proxy)."""
    y = np.asarray(ctx, dtype=np.float64)
    nlag = min(nlag, max(1, len(y) - 2))
    X, Y = lag_design(y, nlag)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xs = (X - mu) / sd
    s = Y.std() + 1e-9
    K = np.exp(-((Xs[:, None, :] - Xs[None, :, :]) ** 2).sum(-1) / (2 * sigma ** 2 * nlag))
    alpha = np.linalg.solve(K + lam * np.eye(len(Xs)), Y)
    hist = list(y[-nlag:])
    out = np.zeros(H)
    for k_i in range(H):
        v = (np.array(hist[-nlag:]) - mu) / sd
        ks = np.exp(-((Xs - v) ** 2).sum(1) / (2 * sigma ** 2 * nlag))
        nxt = float(ks @ alpha)
        out[k_i] = nxt
        hist.append(nxt)
    return out


def t_ode_solver(ctx, H):
    """Logistic growth fit on context, extrapolated (P1's ode tool analog)."""
    y = np.asarray(ctx, dtype=np.float64)
    t = np.arange(len(y), dtype=np.float64)
    y0 = y[0]
    cap0 = np.nanmax(y) * 1.2 + 1e-9
    r0 = 0.1
    theta = np.array([y0, cap0, r0])

    def pred(th):
        y0_, k_, r_ = th
        return k_ / (1 + ((k_ - y0_) / max(y0_, 1e-9)) * np.exp(-r_ * t))

    try:
        for _ in range(50):
            P = pred(theta)
            J = np.zeros((len(y), 3))
            k_, r_, y0_ = theta[1], theta[2], theta[0]
            denom = 1 + ((k_ - y0_) / max(y0_, 1e-9)) * np.exp(-r_ * t)
            J[:, 0] = 1.0 / denom - (k_ * np.exp(-r_ * t)) / (max(y0_, 1e-9) * denom ** 2)
            J[:, 1] = -k_ * (y0_ / max(y0_, 1e-9)) * t * np.exp(-r_ * t) / denom ** 2
            J[:, 2] = ((k_ - y0_) / max(y0_, 1e-9)) * np.exp(-r_ * t) / denom ** 2
            try:
                delta = np.linalg.lstsq(J, y - P, rcond=None)[0]
            except Exception:
                break
            theta = theta + np.clip(delta, -0.5, 0.5)
        k_, r_ = theta[1], theta[2]
        tf = np.arange(len(y), len(y) + H, dtype=np.float64)
        denom = 1 + ((k_ - theta[0]) / max(theta[0], 1e-9)) * np.exp(-r_ * tf)
        return k_ / denom
    except Exception:
        return np.full(H, np.mean(y))


def t_core_icl(ctx, H, support):
    """Nearest-analog: find the support context most similar (normalized) to ctx,
    return its continuation."""
    v = np.asarray(ctx, dtype=np.float64)
    vm, vs = v.mean(), v.std() + 1e-9
    vn = (v - vm) / vs
    best_d, best_cont = np.inf, None
    for sc, sf in support:
        u = (sc - sc.mean()) / (sc.std() + 1e-9)
        m = min(len(u), len(vn), len(sc), len(sf))
        d = np.sqrt(((vn[:m] - u[:m]) ** 2).mean())
        if d < best_d:
            best_d, best_cont = d, sf
    if best_cont is None:
        return np.full(H, vm)
    cont = np.asarray(best_cont, dtype=np.float64)[:H]
    if len(cont) < H:
        cont = np.concatenate([cont, np.full(H - len(cont), cont[-1] if len(cont) else vm)])
    # de-normalize using the matched support context's own location/scale
    su = support[0][0]
    return cont * vs + vm  # already in raw units (support continuation raw)


def run_tool(fn_name, ctx, H, support):
    try:
        if fn_name == "core_icl":
            out = t_core_icl(ctx, H, support)
        elif fn_name == "arima":
            out = t_arima(ctx, H)
        elif fn_name == "ridge":
            out = t_ridge(ctx, H)
        elif fn_name == "knn":
            out = t_knn(ctx, H)
        elif fn_name == "gp":
            out = t_gp(ctx, H)
        else:
            out = t_ode_solver(ctx, H)
        out = np.asarray(out, dtype=np.float64)
        scale = np.abs(np.asarray(ctx)).max() + 1e-12
        if not np.all(np.isfinite(out)) or np.abs(out).max() > 1e6 * max(scale, 1.0):
            return out, True  # failure recorded, not dropped
        return out, False
    except Exception:
        return np.full(H, np.nan), True


# ---------------- main ----------------

def main():
    t0 = time.time()
    all_preds = {"config": {"L": L_DEFAULT, "H": H_DEFAULT, "stride": H_DEFAULT,
                            "split_seed": SPLIT_SEED, "seeds": SEEDS,
                            "max_series": MAX_SERIES, "tools": TOOLS},
                 "datasets": {}}
    for ds in DATASETS:
        ids, sers = load_series(ds)
        # trim leading/trailing NaNs, interpolate internal
        clean = []
        kept_ids = []
        for sid, y in zip(ids, sers):
            if len(y) < MIN_SERIES:
                continue
            fin = np.where(np.isfinite(y))[0]
            if len(fin) < MIN_SERIES:
                continue
            y2 = y[fin[0]:fin[-1] + 1]
            y2 = interpolate_missing(y2)
            clean.append(y2)
            kept_ids.append(sid)
        clean = clean[:MAX_SERIES]
        kept_ids = kept_ids[:MAX_SERIES]
        n_series_total = len(sers)
        # series-disjoint 70/30 support/eval, seed 20261118
        rng = np.random.default_rng(SPLIT_SEED)
        perm = rng.permutation(len(clean))
        n_sup = int(0.7 * len(clean))
        sup_idx, ev_idx = sorted(perm[:n_sup]), sorted(perm[n_sup:])
        # build support analog pool (context->continuation pairs) once per dataset
        L, H = L_DEFAULT, H_DEFAULT
        support_pool = []
        for i in sup_idx:
            y = clean[i]
            LL = L if len(y) >= L + H else max(12, len(y) // 3)
            if len(y) >= LL + H:
                cut = len(y) - H
                support_pool.append((y[cut - LL:cut], y[cut:cut + H]))
        ds_rec = {"n_series_total": n_series_total, "n_series_kept": len(clean),
                  "n_support_series": len(sup_idx), "n_eval_series": len(ev_idx),
                  "n_support_analogs": len(support_pool),
                  "series_lengths": [int(len(y)) for y in clean],
                  "eval_series_ids": [kept_ids[i] for i in ev_idx],
                  "seeds": {}}
        print(f"[{time.time()-t0:.0f}s] {ds}: total={n_series_total} kept={len(clean)} "
              f"sup={len(sup_idx)} ev={len(ev_idx)} analogs={len(support_pool)}", flush=True)
        for seed in SEEDS:
            # seed affects: knn tie-noise? -> tools are deterministic except none;
            # seed documented: bootstrap uses protocol seed; tool seeds -> arima/ridge/gp/ode deterministic;
            # knn: add tiny deterministic tie-break jitter scaled by seed? Protocol says 5 seeds for tools.
            # Deterministic tools: seed enters via tie-break ordering only (knn argsort stable).
            # To make seeds meaningful without violating "tools fixed": sub-sample the analog pool
            # for core_icl with the seed rng (bootstrap of support analogs).
            srng = np.random.default_rng(seed)
            pool = [support_pool[j] for j in sorted(srng.choice(len(support_pool),
                                                                 size=len(support_pool), replace=True))]
            eval_windows = []
            for i in ev_idx:
                y = clean[i]
                LL = L if len(y) >= L + H else max(12, len(y) // 3)
                if LL < 12:
                    continue
                wins = make_windows(y, LL, H)
                for (ctx, fut) in wins:
                    rec = {"series_idx": int(i), "L": int(LL), "H": int(H),
                           "ctx": [float(x) for x in ctx],
                           "y": [float(x) for x in fut],
                           "preds": {}, "fail": {}}
                    for tl in TOOLS:
                        out, fail = run_tool(tl, ctx, H, pool)
                        rec["preds"][tl] = [float(x) if np.isfinite(x) else None for x in out]
                        rec["fail"][tl] = bool(fail)
                    eval_windows.append(rec)
            ds_rec["seeds"][str(seed)] = {"n_windows": len(eval_windows),
                                          "windows": eval_windows}
            print(f"[{time.time()-t0:.0f}s]   seed {seed}: windows={len(eval_windows)}", flush=True)
        all_preds["datasets"][ds] = ds_rec
        # incremental save
        with open(os.path.join(OUT, "preds.json"), "w") as f:
            json.dump(all_preds, f)
    print(f"done {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
