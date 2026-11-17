"""Domain families for G0v2 held-out transfer.

Three generative families with DIFFERENT dynamics, each across 3 modalities.
Transfer = train on 2 families, eval on the held-out 3rd (zero/few-shot).
This tests dogma 7 (conditioned cross-domain transfer), not multi-task interference.
"""
from __future__ import annotations
import numpy as np

FAMILIES = ["AR", "NL", "SW"]
MODALITIES = ["timeseries", "tabular", "irregular"]


def _ar1(n, rng, phi, sigma=1.0):
    x = np.zeros(n); e = rng.normal(0, sigma, n)
    for t in range(1, n):
        x[t] = phi * x[t-1] + e[t]
    return x


def _series(family, rng, length):
    """Generate one latent series of given family, return length+1 points."""
    n = length + 1
    if family == "AR":
        phi = rng.uniform(0.3, 0.9)
        s = _ar1(n, rng, phi)
        t = np.arange(n)
        s = s + 0.5 * np.sin(2*np.pi*t/rng.uniform(8, 24))
    elif family == "NL":
        # nonlinear dynamics: tanh feedback + quadratic
        s = np.zeros(n); s[0] = rng.normal()
        a = rng.uniform(0.5, 1.5); b = rng.uniform(0.1, 0.4)
        for t in range(1, n):
            prev = np.clip(s[t-1], -5, 5)
            s[t] = np.clip(a*np.tanh(prev) - b*prev**2 + rng.normal(0, 0.3), -5, 5)
    elif family == "SW":
        # switching regimes: two phi, markov switch
        s = np.zeros(n); s[0] = rng.normal()
        phi_hi, phi_lo = rng.uniform(0.7, 0.95), rng.uniform(0.1, 0.4)
        state = 0; p_switch = 0.1
        for t in range(1, n):
            if rng.random() < p_switch:
                state = 1 - state
            phi = phi_hi if state == 0 else phi_lo
            s[t] = phi*s[t-1] + rng.normal(0, 0.5)
    return s


def gen_timeseries(family, rng, n=400, length=128):
    X, Y = [], []
    for _ in range(n):
        s = _series(family, rng, length)
        X.append(s[:-1]); Y.append(s[-1])
    return np.array(X, np.float32), np.array(Y, np.float32)


def gen_tabular(family, rng, n=400, n_feat=16):
    """Tabular regression whose target follows family-specific dynamics on a latent."""
    X = rng.normal(0, 1, (n, n_feat)).astype(np.float32)
    W = rng.normal(0, 1, n_feat)
    z = X @ W
    if family == "AR":
        Y = 0.7*z + 0.3*np.tanh(z)
    elif family == "NL":
        Y = np.tanh(1.2*z) - 0.2*z**2
    elif family == "SW":
        gate = (z > 0).astype(float)
        Y = gate*(0.8*z) + (1-gate)*(0.2*z)
    Y = (Y + rng.normal(0, 0.3, n)).astype(np.float32)
    return X, Y


def gen_irregular(family, rng, n=400, length=128):
    X, Y, DT = [], [], []
    for _ in range(n):
        s = _series(family, rng, length)
        idx = np.sort(rng.choice(np.arange(1, length), size=length//2, replace=False))
        idx = np.concatenate([[0], idx])
        dt = np.diff(idx).astype(np.float32)
        ctx = s[idx[:-1]]
        pad = np.zeros(length//2, np.float32); pad[:len(ctx)] = ctx[:length//2]
        dtp = np.zeros(length//2, np.float32); dtp[:len(dt)] = dt[:length//2]
        X.append(pad); DT.append(dtp); Y.append(s[idx[-1]])
    return np.array(X, np.float32), np.array(Y, np.float32), np.array(DT, np.float32)


def make_family_data(family, seed, n=400, length=128, n_feat=16):
    rng = np.random.default_rng(seed)
    ts_x, ts_y = gen_timeseries(family, rng, n, length)
    tab_x, tab_y = gen_tabular(family, rng, n, n_feat)
    irr_x, irr_y, irr_dt = gen_irregular(family, rng, n, length)
    return {
        "timeseries": {"x": ts_x, "y": ts_y, "dt": None},
        "tabular": {"x": tab_x, "y": tab_y, "dt": None},
        "irregular": {"x": irr_x, "y": irr_y, "dt": irr_dt},
    }


if __name__ == "__main__":
    for fam in FAMILIES:
        d = make_family_data(fam, 0)
        print(fam, {m: (v["x"].shape, round(float(v["y"].std()), 3)) for m, v in d.items()})