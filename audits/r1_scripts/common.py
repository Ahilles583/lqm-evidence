"""R1 shared runtime: task building, tools, V features, heads, estimand.
Protocol: protocols/R1-protocol.md sha256
5718ffd3b431bccff8cac2776aad01bd50d50c03e74103bbbb56e7ce176bde5c
NO eval outcomes opened here; run_r1.py controls the OPEN-EVAL step.
"""
from __future__ import annotations
import json, sys, time, hashlib
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
OUT = Path(__file__).resolve().parent
from b2_tools import arima_predict, ridge_predict, knn_predict, gp_predict
from train_b2 import task_features, correctness

TOOLS = ["naive", "snaive", "ar3", "ridge_lags", "knn_lags", "gp_lags"]
COSTS = {"naive": 1, "snaive": 1, "ar3": 5, "ridge_lags": 2,
         "knn_lags": 2, "gp_lags": 6}
SPEND = sum(COSTS.values())  # 17
P_LAG = 6
N_BOOT = 10000
ALPHA = 0.05
DELTA_MIN = 0.010
SEEDS = [0, 1, 2]
STRATA = ["S1", "S2", "S3", "S4"]
DEV_LOG = OUT / "deviations.log"


def log_dev(exp, seed, stage, expected, observed, reason, eval_access, action):
    line = " | ".join([
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), exp, str(seed),
        stage, str(expected), str(observed), str(reason),
        "eval-outcomes:" + eval_access, action, "rev:68c0728",
        "parent-assistant"])
    with open(DEV_LOG, "a") as f:
        f.write(line + "\n")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lag_matrix(y, p=P_LAG):
    X = np.array([y[i:i + p] for i in range(len(y) - p)])
    Y = y[p:]
    return X, Y


def recursive(fit_predict, hist, H):
    h = list(hist[-P_LAG:])
    out = []
    for _ in range(H):
        x = np.array(h[-P_LAG:])[None, :]
        nxt = float(fit_predict(x)[0])
        out.append(nxt)
        h.append(nxt)
    return np.array(out)


def tool_preds(support, H, season):
    """support: 1-D z-space array. Returns dict tool -> H predictions."""
    L = len(support)
    sx = np.arange(L, dtype=float)[:, None]
    qx = np.arange(L, L + H, dtype=float)[:, None]
    preds = {}
    preds["naive"] = np.full(H, support[-1])
    if L >= season:
        preds["snaive"] = np.array([support[-season + (h % season)]
                                    for h in range(H)])
    else:
        preds["snaive"] = np.full(H, support.mean())
    try:
        preds["ar3"] = arima_predict(sx, support, qx, p=3)
    except Exception:
        preds["ar3"] = np.full(H, support.mean())
    if L > P_LAG:
        X, Y = lag_matrix(support)
        try:
            w = np.linalg.solve(X.T @ X + np.eye(P_LAG), X.T @ Y)
            preds["ridge_lags"] = recursive(lambda x: x @ w, support, H)
        except Exception:
            preds["ridge_lags"] = np.full(H, support.mean())
        try:
            preds["knn_lags"] = recursive(
                lambda x: knn_predict(X, Y, x, k=5), support, H)
        except Exception:
            preds["knn_lags"] = np.full(H, support.mean())
        try:
            preds["gp_lags"] = recursive(
                lambda x: gp_predict(X, Y, x, ls=1.0), support, H)
        except Exception:
            preds["gp_lags"] = np.full(H, support.mean())
    else:
        for t in ("ridge_lags", "knn_lags", "gp_lags"):
            preds[t] = np.full(H, support.mean())
    for t in TOOLS:
        p = preds[t]
        if not np.all(np.isfinite(p)):
            preds[t] = np.full(H, support.mean())
    return preds


def ref_pred(support, H):
    L = len(support)
    sx = np.arange(L, dtype=float)[:, None]
    qx = np.arange(L, L + H, dtype=float)[:, None]
    try:
        return arima_predict(sx, support, qx, p=3)
    except Exception:
        return np.full(H, support.mean())


def v_signals(support, preds, ref, task_idx):
    scale = np.std(support) + 1e-6
    out = {}
    # sb: bootstrap knn_lags uncertainty (B=8, seed=task_idx)
    rng = np.random.default_rng(task_idx)
    n = len(support)
    bp = []
    if n > P_LAG:
        X, Y = lag_matrix(support)
        for b in range(8):
            idx = rng.choice(len(X), size=len(X), replace=True)
            try:
                bp.append(recursive(
                    lambda x: knn_predict(X[idx], Y[idx], x, k=5), support,
                    len(ref)))
            except Exception:
                continue
    sb = float(-np.std(np.stack(bp), axis=0).mean() / scale) if len(bp) > 1 else 0.0
    lo, hi = support.min() - 3 * np.std(support), support.max() + 3 * np.std(support)
    for t in TOOLS:
        p = preds[t]
        sr = float(-np.abs(p - ref).mean() / scale)
        v1 = float(np.all((p >= lo) & (p <= hi)) and np.all(np.abs(p) < 1e3))
        agree = sum(int(np.abs(p - preds[o]).mean() < 0.5)
                    for o in TOOLS if o != t)
        so = 0.5 * v1 + 0.5 * agree / (len(TOOLS) - 1)
        out[t] = (sr, sb, so)
    return out


def build_feature_rows(tasks):
    """tasks: list of dicts {support, H, season, preds, idx, ...}.
    Returns X (n_tasks*6, 23) task-major, TOOLS order. No outcomes."""
    rows = []
    for ti, tk in enumerate(tasks):
        sup = tk["support"]
        sx = np.arange(len(sup), dtype=float)[:, None]
        qx = np.arange(len(sup), len(sup) + tk["H"], dtype=float)[:, None]
        core = tk["preds"]["snaive"]
        base = list(task_features(sx, sup, qx, core))
        ref = ref_pred(sup, tk["H"])
        sig = v_signals(sup, tk["preds"], ref, ti)
        for tj, t in enumerate(TOOLS):
            p = tk["preds"][t]
            oh = [0.0] * len(TOOLS); oh[tj] = 1.0
            pstats = [float(p.mean()), float(p.std()),
                      float(np.abs(p - ref).mean()),
                      float((p > sup.max()).mean()),
                      float((p < sup.min()).mean())]
            rows.append(base + oh + list(sig[t]) + pstats)
    return np.asarray(rows, dtype=np.float64)


def ridge_fit(M, y, lam=1.0):
    mu = M.mean(0); sd = M.std(0); sd = np.where(sd == 0.0, 1.0, sd)
    Mn = (M - mu) / sd
    ybar = y.mean()
    A = Mn.T @ Mn + lam * np.eye(Mn.shape[1])
    w = np.linalg.solve(A, Mn.T @ (y - ybar))
    return mu, sd, w, ybar


def ridge_pred(model, M):
    mu, sd, w, b = model
    return ((M - mu) / sd) @ w + b


def month_of_task(tk):
    return tk["cluster"][:7]


def temporal_folds(tasks):
    """fold = calendar month index of TARGET cluster mod 5 (train only)."""
    months = sorted({month_of_task(t) for t in tasks})
    midx = {m: i for i, m in enumerate(months)}
    return np.array([midx[month_of_task(t)] % 5 for t in tasks]), months


def cluster_of(ts_ms, freq):
    d = datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc)
    if freq == "week":
        y, w, _ = d.isocalendar()
        return f"{y}-W{w:02d}"
    return d.strftime("%Y-%m")


def strat_delta_cluster(d_by_cluster):
    """equal-weight mean over cluster means (protocol §7 estimand)."""
    return float(np.mean([np.mean(v) for v in d_by_cluster.values()]))


def boot_ci_clusters(strata, m, n_boot=N_BOOT):
    """strata: list of (stratum, cluster, np.array d_i per control).
    Resample clusters within stratum; equal stratum weights; same idx both
    controls. Percentile one-sided Bonferroni alpha/m."""
    rng = np.random.Generator(np.random.PCG64(7103))
    strata = sorted(strata, key=lambda t: (t[0], t[1]))
    by_s = {}
    for s, c, d in strata:
        by_s.setdefault(s, []).append((c, np.atleast_1d(d)))
    skeys = sorted(by_s)
    n_ctrl = by_s[skeys[0]][0][1].shape[-1] if by_s[skeys[0]][0][1].ndim > 1 \
        else 1
    reps = np.empty((n_boot, n_ctrl))
    # clusters have unequal task counts (padded seeds); keep per-cluster
    # means with a validity mask so resampling preserves equal-cluster weight
    means, masks, ns = {}, {}, {}
    for s in skeys:
        arrs = [d for _, d in by_s[s]]
        nmax = max(len(a) for a in arrs)
        M = np.zeros((len(arrs), nmax, n_ctrl))
        K = np.zeros((len(arrs), nmax))
        for i, a in enumerate(arrs):
            M[i, :len(a)] = a.reshape(len(a), n_ctrl)
            K[i, :len(a)] = 1.0
        means[s], masks[s], ns[s] = M, K, len(arrs)
    for b in range(n_boot):
        sm = []
        for s in skeys:
            idx = rng.integers(0, ns[s], size=ns[s])
            Mb, Kb = means[s][idx], masks[s][idx]
            cl_mean = (Mb * Kb[:, :, None]).sum(axis=1) / Kb.sum(axis=1)[:, None]
            sm.append(cl_mean.mean(axis=0))
        reps[b] = np.mean(sm, axis=0)
    L = np.percentile(reps, 100 * ALPHA / m, axis=0, method="linear")
    U = np.percentile(reps, 100 * (1 - ALPHA / m), axis=0, method="linear")
    return L, U