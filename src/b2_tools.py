"""B2 tool registry: real numerical tools (numpy/scipy), each with a cost card.
Tools execute on support/query and return predictions. Ground truth known (toy).
core_icl uses the B0 trained model; others are classical numerical methods.
"""
from __future__ import annotations
import numpy as np

# cost cards (conditional units; S03 §3.2 cost-aware)
COSTS = {"core_icl": 1, "knn": 2, "ridge": 2, "gp": 6, "arima": 5, "ode_solver": 8}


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
    Ks = rbf(qx, sx)
    alpha = np.linalg.solve(K, sy)
    return Ks @ alpha


def arima_predict(sx, sy, qx, p=3):
    """AR(p) via lstsq on lag features; sx[:,0] is time index, sy is series."""
    # build lag dataset from support series (ordered by sx[:,0])
    order = np.argsort(sx[:, 0])
    y = sy[order]
    if len(y) <= p:
        return np.full(len(qx), y.mean())
    X = np.array([y[i:i + p] for i in range(len(y) - p)])
    Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    # forecast query points: use last p values, iterate by query time order
    hist = list(y[-p:])
    preds = []
    qorder = np.argsort(qx[:, 0])
    out = np.zeros(len(qx))
    for qi in qorder:
        nxt = float(np.dot(hist[-p:], w))
        out[qi] = nxt
        hist.append(nxt)
    return out


def ode_predict(sx, sy, qx):
    """Fit Lotka-Volterra params to support, integrate to query times.
    sx[:,0]=time, sx[:,1]=prey obs (sy=target prey). Simplified: fit linear growth+decay."""
    from scipy.integrate import solve_ivp
    order = np.argsort(sx[:, 0])
    t = sx[order, 0]; y = sy[order]
    # fit dy/dt ~ a*y - b*y^2 (logistic) via finite differences
    dt = np.diff(t); dy = np.diff(y)
    mid = 0.5 * (y[1:] + y[:-1])
    rate = dy / (dt + 1e-6)
    A = np.stack([mid, -mid ** 2], axis=1)
    coef = np.linalg.lstsq(A, rate, rcond=None)[0]
    a, b = coef[0], coef[1]
    def f(tt, yy):
        return [a * yy[0] - b * yy[0] ** 2]
    t_eval = qx[:, 0]
    t_lo = min(t[0], t_eval.min()) - 1e-3
    t_hi = max(t[-1], t_eval.max()) + 1e-3
    sol = solve_ivp(f, [t_lo, t_hi], [y[0]],
                    t_eval=np.sort(t_eval), max_step=0.1)
    out = np.zeros(len(qx))
    if sol.success and len(sol.y[0]) == len(t_eval):
        sorder = np.argsort(t_eval)
        out[sorder] = sol.y[0]
    else:
        out[:] = y.mean()
    return out


def execute_tool(name, sx, sy, qx, icl_model=None):
    if name == "knn":
        return knn_predict(sx, sy, qx)
    if name == "ridge":
        return ridge_predict(sx, sy, qx)
    if name == "gp":
        return gp_predict(sx, sy, qx)
    if name == "arima":
        return arima_predict(sx, sy, qx)
    if name == "ode_solver":
        return ode_predict(sx, sy, qx)
    if name == "core_icl":
        import torch
        from b0_model import ICLCore
        dev = "mps" if torch.backends.mps.is_available() else "cpu"
        m = icl_model
        with torch.no_grad():
            st = torch.tensor(sx, dtype=torch.float32, device=dev)[None]
            syt = torch.tensor(sy, dtype=torch.float32, device=dev)[None]
            qt = torch.tensor(qx, dtype=torch.float32, device=dev)[None]
            pred = m(st, syt, qt)[0].cpu().numpy()
        return pred
    raise ValueError(name)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    sx = rng.normal(0, 1, (20, 5)); sy = sx @ rng.normal(0, 1, 5)
    qx = rng.normal(0, 1, (10, 5))
    for name in ["knn", "ridge", "gp"]:
        p = execute_tool(name, sx, sy, qx)
        print(f"{name}: pred {p.shape} cost {COSTS[name]}")