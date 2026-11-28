#!/usr/bin/env python3
"""X2 lr probe: joint_eq (tabular-only) on NL held-out with lr in {3e-4, 1e-3, 3e-3}.
Tests undertraining hypothesis for the tabular NL NO-GO. CPU, 3 trainings, ~2 min."""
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


def train_tab_joint(dims, A, B, data, epochs=40, lr=3e-4, seed=0):
    torch.manual_seed(seed); np.random.seed(seed)
    model = ToyLQMv3(d_model=dims, conditioned=True).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf = nn.MSELoss()
    loaders = {}
    for fam in (A, B):
        x = torch.from_numpy(data[fam]["tabular"]["x"]); y = torch.from_numpy(data[fam]["tabular"]["y"])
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
                total = total + lossf(model(xb, "tabular", fam_tok, None), yb)
            (total / len(keys)).backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        sched.step()
    return model


def eval_mase(model, X, Y, family):
    model.eval()
    x = torch.from_numpy(X).to(DEV); y = torch.from_numpy(Y).to(DEV)
    with torch.no_grad():
        preds = []
        for i in range(0, len(x), 256):
            preds.append(model(x[i:i+256], "tabular", family, None))
        pred = torch.cat(preds)
        mse = nn.functional.mse_loss(pred, y).item()
        naive = y.mean().expand_as(y)
        naive_mse = nn.functional.mse_loss(naive, y).item()
    return mse / (naive_mse + 1e-8)


def main():
    dims = capacity_variants()
    t0 = time.time()
    out = {}
    # split1: A=AR, B=SW, C=NL; seed 1 (G0v3 eq MASE = 1.773)
    gi, (A, B, C), s = 1, ("AR", "SW", "NL"), 1
    dseed = s * 100 + gi
    data = {A: make_family_data(A, dseed, n=400), B: make_family_data(B, dseed, n=400)}
    dC = make_family_data(C, dseed, n=400)
    X, Y = dC["tabular"]["x"], dC["tabular"]["y"]
    for lr in (3e-4, 1e-3, 3e-3):
        m = train_tab_joint(dims["joint_eq"], A, B, data, epochs=40, lr=lr, seed=s)
        mase = eval_mase(m, X, Y, "UNK")
        print(f"lr={lr}: joint_eq NL-tab MASE = {mase:.3f}")
        out[str(lr)] = mase
    # also longer training at default lr
    m = train_tab_joint(dims["joint_eq"], A, B, data, epochs=120, lr=3e-4, seed=s)
    mase = eval_mase(m, X, Y, "UNK")
    print(f"epochs=120 (3x): joint_eq NL-tab MASE = {mase:.3f}")
    out["epochs120"] = mase
    import json
    json.dump(out, open(f"{BASE}/audits/x2_scripts/x2_lr_probe.json", "w"), indent=1)
    print(f"done in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
