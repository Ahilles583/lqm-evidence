#!/usr/bin/env python3
"""X2 RevIN-style probe (dogma 2 attack): does per-series normalization fix the NL collapse?

Trains joint_eq (ts only) on AR+SW with per-series standardized targets
((y - mean(x))/std(x)), evaluates on NL with denormalization. If NL MASE
collapses to ~1, the 'fundamental nonlinear extrapolation limit' claim is
confounded by scale/location shift. Baseline arm: raw targets (replicates G0v3).
1 config (split1, seed 1) + raw-control, CPU.
"""
import sys
import time
import numpy as np
import torch
import torch.nn as nn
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


BASE = _LQM_ROOT
sys.path.insert(0, f"{BASE}/src")
from data_v2 import make_family_data
from model_v3 import ToyLQMv3
from model_v2 import capacity_variants

DEV = "cpu"
FAM_DROPOUT = 0.25


def norm_series(X, Y):
    """Per-series standardization: x' = (x - m)/s, y' = (y - m)/s with m, s from the 127 ctx points."""
    m = X.mean(axis=1, keepdims=True)
    s = X.std(axis=1, keepdims=True) + 1e-6
    Xn = (X - m) / s
    Yn = (Y - m[:, 0]) / s[:, 0]
    return Xn.astype(np.float32), Yn.astype(np.float32)


def train_ts_joint(dims, A, B, data, epochs=40, lr=3e-4, seed=0, normalize=False):
    torch.manual_seed(seed); np.random.seed(seed)
    model = ToyLQMv3(d_model=dims, conditioned=True).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf = nn.MSELoss()
    loaders = {}
    for fam in (A, B):
        X, Y = data[fam]["timeseries"]["x"], data[fam]["timeseries"]["y"]
        if normalize:
            X, Y = norm_series(X, Y)
        x = torch.from_numpy(X); y = torch.from_numpy(Y)
        loaders[fam] = torch.utils.data.DataLoader(torch.utils.data.TensorDataset(x, y), batch_size=64, shuffle=True)
    keys = list(loaders)
    steps = max(len(loaders[k]) for k in keys)
    rng = np.random.default_rng(seed + 999)
    model.train()
    for ep in range(epochs):
        iters = {k: iter(loaders[k]) for k in keys}
        for _ in range(steps):
            opt.zero_grad(); total = 0.0
            use_unk = rng.random() < FAM_DROPOUT
            for fam in keys:
                try:
                    b = next(iters[fam])
                except StopIteration:
                    iters[fam] = iter(loaders[fam]); b = next(iters[fam])
                xb, yb = [t.to(DEV) for t in b]
                fam_tok = "UNK" if use_unk else fam
                total = total + lossf(model(xb, "timeseries", fam_tok, None), yb)
            (total / len(keys)).backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        sched.step()
    return model


def eval_mase_norm(model, X, Y, normalize=False):
    model.eval()
    if normalize:
        Xn, Yn = norm_series(X, Y)
        x = torch.from_numpy(Xn).to(DEV); y = torch.from_numpy(Yn).to(DEV)
        with torch.no_grad():
            preds = []
            for i in range(0, len(x), 256):
                preds.append(model(x[i:i+256], "timeseries", "UNK", None))
            pred = torch.cat(preds).cpu().numpy()
        # denormalize: yhat = pred * s + m
        m = X.mean(axis=1); s = X.std(axis=1) + 1e-6
        yhat = pred * s + m
        mse = float(np.mean((yhat - Y) ** 2))
    else:
        x = torch.from_numpy(X).to(DEV); y = torch.from_numpy(Y).to(DEV)
        with torch.no_grad():
            preds = []
            for i in range(0, len(x), 256):
                preds.append(model(x[i:i+256], "timeseries", "UNK", None))
            pred = torch.cat(preds).cpu().numpy()
        mse = float(np.mean((pred - Y) ** 2))
    naive_mse = float(np.mean((X[:, -1] - Y) ** 2))
    return mse / (naive_mse + 1e-8), mse


def main():
    dims = capacity_variants()
    t0 = time.time()
    out = {}
    # split1: A=AR, B=SW, C=NL; seeds 1 (G0v3 ts eq MASE = 43.684)
    gi, (A, B, C), s = 1, ("AR", "SW", "NL"), 1
    dseed = s * 100 + gi
    data = {A: make_family_data(A, dseed, n=400), B: make_family_data(B, dseed, n=400)}
    dC = make_family_data(C, dseed, n=400)
    X, Y = dC["timeseries"]["x"], dC["timeseries"]["y"]

    # raw control (replicates G0v3 setup)
    m_raw = train_ts_joint(dims["joint_eq"], A, B, data, epochs=40, seed=s, normalize=False)
    mase_raw, _ = eval_mase_norm(m_raw, X, Y, normalize=False)
    print(f"raw (G0v3-replica) joint_eq NL-ts MASE = {mase_raw:.2f}  [G0v3 reported: 43.68]")

    # RevIN-style
    m_norm = train_ts_joint(dims["joint_eq"], A, B, data, epochs=40, seed=s, normalize=True)
    mase_norm, _ = eval_mase_norm(m_norm, X, Y, normalize=True)
    print(f"RevIN-style joint_eq NL-ts MASE = {mase_norm:.2f}")
    out.update({"raw_mase": mase_raw, "revin_mase": mase_norm})

    # also seed 0 for the norm arm (G0v3: 70.74)
    s = 0
    dseed = s * 100 + gi
    data0 = {A: make_family_data(A, dseed, n=400), B: make_family_data(B, dseed, n=400)}
    dC0 = make_family_data(C, dseed, n=400)
    m_norm0 = train_ts_joint(dims["joint_eq"], A, B, data0, epochs=40, seed=s, normalize=True)
    mase_norm0, _ = eval_mase_norm(m_norm0, dC0["timeseries"]["x"], dC0["timeseries"]["y"], normalize=True)
    print(f"RevIN-style joint_eq NL-ts MASE (seed 0) = {mase_norm0:.2f}  [G0v3 raw: 70.74]")
    out["revin_mase_s0"] = mase_norm0

    import json
    json.dump(out, open(f"{BASE}/audits/x2_scripts/x2_revin_probe.json", "w"), indent=1)
    print(f"done in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
