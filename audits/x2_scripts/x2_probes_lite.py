#!/usr/bin/env python3
"""X2 audit script B-lite: reduced training probes (2 trainings, CPU to avoid MPS contention).

1. honest_specialist: specialist trained on 350 C-tabular examples, eval on the held 50.
   Quantifies in-sample advantage of the G0v3 specialist arm.
2. icl_trained: joint_eq trained on A+B WITH support tokens (trains the support_y pathway
   that G0v3 never trains), eval fewshot on C-tabular. Tests the 'ICL probe untrained' defect.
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

DEV = "cpu"  # avoid MPS contention; tabular batches are small
FAM_DROPOUT = 0.25
MODS = ["timeseries", "tabular", "irregular"]


def train_tab_only(dims, fam, Xtr, Ytr, epochs=40, lr=3e-4, seed=0, conditioned=True):
    """Specialist on tabular only (tabular arm is what we probe)."""
    torch.manual_seed(seed); np.random.seed(seed)
    model = ToyLQMv3(d_model=dims, conditioned=conditioned).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf = nn.MSELoss()
    ds = torch.utils.data.TensorDataset(torch.from_numpy(Xtr), torch.from_numpy(Ytr))
    loader = torch.utils.data.DataLoader(ds, batch_size=64, shuffle=True)
    model.train()
    for ep in range(epochs):
        for xb, yb in loader:
            xb, yb = xb.to(DEV), yb.to(DEV)
            opt.zero_grad()
            loss = lossf(model(xb, "tabular", fam, None), yb)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        sched.step()
    return model


def train_joint_with_support(dims, A, B, data, epochs=40, lr=3e-4, seed=0):
    """joint_eq-style, tabular only, WITH support tokens (trains support_y pathway)."""
    torch.manual_seed(seed); np.random.seed(seed)
    model = ToyLQMv3(d_model=dims, conditioned=True).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf = nn.MSELoss()
    loaders = {}
    for fam in (A, B):
        x = torch.from_numpy(data[fam]["tabular"]["x"]); y = torch.from_numpy(data[fam]["tabular"]["y"])
        loaders[fam] = torch.utils.data.DataLoader(torch.utils.data.TensorDataset(x, y),
                                                   batch_size=64, shuffle=True)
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
                # support: 8 examples from the same family pool (tabular)
                pool_x, pool_y = data[fam]["tabular"]["x"], data[fam]["tabular"]["y"]
                idx = np.random.choice(len(pool_x), size=8, replace=False)
                sx = torch.from_numpy(pool_x[idx]).to(DEV)
                sy = torch.from_numpy(pool_y[idx]).to(DEV)
                support = (sx, sy, None)
                total = total + lossf(model(xb, "tabular", fam_tok, None, support=support), yb)
            (total / len(keys)).backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        sched.step()
    return model


def eval_mase(model, X, Y, family, support=None):
    model.eval()
    x = torch.from_numpy(X).to(DEV); y = torch.from_numpy(Y).to(DEV)
    with torch.no_grad():
        preds = []
        for i in range(0, len(x), 256):
            preds.append(model(x[i:i+256], "tabular", family, None, support=support))
        pred = torch.cat(preds)
        mse = nn.functional.mse_loss(pred, y).item()
        naive = y.mean().expand_as(y)
        naive_mse = nn.functional.mse_loss(naive, y).item()
    return mse / (naive_mse + 1e-8), mse


def main():
    dims = capacity_variants()
    t0 = time.time()
    OUT = {}

    # --- 1. honest specialist tabular, one config: split2 (C=AR, seed 1) + split1 (C=NL, seed 1) ---
    print("=== 1. honest specialist (tabular, 350 train / 50 test) ===")
    for gi, (A, B, C), s in [(2, ("NL", "SW", "AR"), 1), (1, ("AR", "SW", "NL"), 1)]:
        dseed = s * 100 + gi
        dC = make_family_data(C, dseed, n=400)
        X, Y = dC["tabular"]["x"], dC["tabular"]["y"]
        Xtr, Ytr = X[:350], Y[:350]
        Xte, Yte = X[350:], Y[350:]
        model = train_tab_only(dims["specialist"], C, Xtr, Ytr, epochs=40, seed=s)
        mase_te, mse_te = eval_mase(model, Xte, Yte, C)
        mase_tr_, _ = eval_mase(model, Xtr, Ytr, C)
        # ridge-oracle on the same test 50
        Xd = np.column_stack([np.ones(50), Xte]); reg = np.eye(17); reg[0, 0] = 0.0
        w = np.linalg.solve(Xd.T @ Xd + reg, Xd.T @ Yte)
        ridge_te = float(np.mean((Xd @ w - Yte) ** 2))
        print(f"split{gi} C={C} s{s}: spec mase(train350)={mase_tr_:.3f} mase(test50)={mase_te:.3f} "
              f"sp/ridge(test50)={mse_te/ridge_te:.2f}")
        OUT[f"honest_spec_split{gi}_s{s}"] = {"mase_train350": mase_tr_, "mase_test50": mase_te,
                                              "sp_over_ridge_test50": mse_te / ridge_te}

    # --- 2. ICL-trained joint (tabular only): split2 C=AR and split1 C=NL, seed 1 ---
    print("\n=== 2. joint WITH trained support pathway (tabular only) ===")
    for gi, (A, B, C), s in [(2, ("NL", "SW", "AR"), 1), (1, ("AR", "SW", "NL"), 1)]:
        dseed = s * 100 + gi
        data = {A: make_family_data(A, dseed, n=400), B: make_family_data(B, dseed, n=400)}
        dC = make_family_data(C, dseed, n=400)
        X, Y = dC["tabular"]["x"], dC["tabular"]["y"]
        model = train_joint_with_support(dims["joint_eq"], A, B, data, epochs=40, seed=s)
        rng = np.random.default_rng(s)
        idx = rng.choice(len(X), size=16, replace=False)
        sup = (torch.from_numpy(X[idx]).to(DEV), torch.from_numpy(Y[idx]).to(DEV), None)
        m_fs, _ = eval_mase(model, X, Y, "UNK", support=sup)
        m_zs, _ = eval_mase(model, X, Y, "UNK")
        print(f"split{gi} C={C} s{s}: ICL-trained fs MASE={m_fs:.3f} (zs {m_zs:.3f}) "
              f"[G0v3: fs=1.217 (split2) / 1.683 (split1), eq=1.348/1.773]")
        OUT[f"icl_trained_split{gi}_s{s}"] = {"mase_fewshot": m_fs, "mase_zeroshot": m_zs}

    import json
    json.dump(OUT, open(f"{BASE}/audits/x2_scripts/x2_probes.json", "w"), indent=1)
    print(f"\nDone in {time.time()-t0:.0f}s; saved x2_probes.json")


if __name__ == "__main__":
    main()
