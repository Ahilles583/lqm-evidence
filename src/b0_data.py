"""B0 prior generator: meta-tasks for prior-fitted ICL.
Train prior: SCM-DAG (random causal graph, small MLP edges) + GP kernel compositions.
Held-out (NOT in prior): NL (nonlinear dynamics), SW (switching), ODE (Lotka-Volterra).
Each meta-task = a function f sampled from a family; support (k pairs) + query (m points).
Deterministic ground truth (no model->data->model recursion). Tabular regression modality.
"""
from __future__ import annotations
import numpy as np

D = 5  # input dimension (tabular)


def _scm_task(rng, n):
    """Random SCM-DAG: x -> y via small MLP edges with nonlinearities."""
    # random DAG over D inputs + 1 output; y = sum of nonlinear transforms of subsets
    x = rng.normal(0, 1, (n, D))
    # pick 2-4 active inputs
    k = rng.integers(2, D + 1)
    idx = rng.choice(D, k, replace=False)
    w1 = rng.normal(0, 1, (k, 8))
    b1 = rng.normal(0, 0.5, 8)
    w2 = rng.normal(0, 1, 8)
    h = np.tanh(x[:, idx] @ w1 + b1)
    y = h @ w2
    # add a linear term + noise
    y = y + 0.5 * x[:, idx[0]] + rng.normal(0, 0.1, n)
    return x, y


def _gp_task(rng, n):
    """GP sample with composed kernel (linear/RBF/ExpSineSquared/RationalQuadratic)."""
    x = rng.normal(0, 1, (n, D))
    # build kernel as sum of 2 random kernels
    def kern(a, b):
        K = np.zeros((len(a), len(b)))
        for _ in range(rng.integers(1, 3)):
            t = rng.integers(0, 4)
            if t == 0:  # linear
                K += (a @ b.T) / D
            elif t == 1:  # RBF
                ls = rng.uniform(0.5, 2.0)
                d2 = ((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)
                K += np.exp(-d2 / (2 * ls ** 2))
            elif t == 2:  # ExpSineSquared
                p = rng.uniform(1.0, 4.0)
                d = np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(-1))
                K += np.exp(-2 * np.sin(np.pi * d / p) ** 2)
            else:  # RationalQuadratic
                ls = rng.uniform(0.5, 2.0); al = rng.uniform(0.5, 2.0)
                d2 = ((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)
                K += (1 + d2 / (2 * al * ls ** 2)) ** (-al)
        return K
    Kxx = kern(x, x) + 1e-2 * np.eye(n)
    # ensure PSD numerically
    ev, V = np.linalg.eigh(Kxx)
    ev = np.clip(ev, 1e-6, None)
    L = V * np.sqrt(ev)
    y = L @ rng.normal(0, 1, n)
    return x, y


def _nl_task(rng, n):
    """Held-out: nonlinear dynamics feature map (shifted + heavy tail, like G0v2 NL)."""
    x = rng.normal(0, 1, (n, D))
    z = x @ rng.normal(0, 1, D)
    y = 1.3 * np.tanh(z) - 0.2 * z ** 2 + rng.normal(0, 0.3, n)
    return x, y


def _sw_task(rng, n):
    """Held-out: switching regime (two linear maps gated by sign of x0)."""
    x = rng.normal(0, 1, (n, D))
    wA = rng.normal(0, 1, D); wB = rng.normal(0, 1, D)
    gate = (x[:, 0] > 0).astype(float)
    y = gate * (x @ wA) + (1 - gate) * (x @ wB) + rng.normal(0, 0.1, n)
    return x, y


def _ode_task(rng, n):
    """Held-out: Lotka-Volterra trajectory snapshot features -> next value."""
    # integrate LV, use window stats as features, target = next prey value
    a, b, c, d = rng.uniform(0.5, 1.5, 4)
    prey, pred = rng.uniform(0.5, 2.0), rng.uniform(0.5, 2.0)
    xs, ys = [], []
    dt = 0.05
    hist = []
    for t in range(n + 20):
        dp = (a * prey - b * prey * pred) * dt
        dq = (c * prey * pred - d * pred) * dt
        prey = max(1e-3, prey + dp + rng.normal(0, 0.01))
        pred = max(1e-3, pred + dq + rng.normal(0, 0.01))
        hist.append((prey, pred))
        if t >= 20:
            h = np.array(hist[t - 5:t])
            feat = [h[-1, 0], h[-1, 1], h[:, 0].mean(), h[:, 1].mean(), h[:, 0].std()]
            xs.append(feat); ys.append(prey)
    x = np.array(xs[:n]); y = np.array(ys[:n])
    return x, y


TRAIN_FAMILIES = {"SCM": _scm_task, "GP": _gp_task}
HELDOUT_FAMILIES = {"NL": _nl_task, "SW": _sw_task, "ODE": _ode_task}


def make_meta_task(family, seed, k=32, m=32):
    rng = np.random.default_rng(seed)
    fn = {**TRAIN_FAMILIES, **HELDOUT_FAMILIES}[family]
    x, y = fn(rng, k + m)
    # standardize y per-task (RevIN-like), keep scale for MASE
    ym, ys = y[:k].mean(), y[:k].std() + 1e-6
    y = (y - ym) / ys
    return (x[:k], y[:k], x[k:], y[k:], ys)


if __name__ == "__main__":
    for fam in list(TRAIN_FAMILIES) + list(HELDOUT_FAMILIES):
        sx, sy, qx, qy, sc = make_meta_task(fam, 0, k=32, m=32)
        print(f"{fam}: support {sx.shape} query {qx.shape} y_std {sc:.3f} qy_mean {qy.mean():.3f}")