#!/usr/bin/env python3
"""X2 audit script B: training-based probes (torch, MPS/CPU, small).

Probes that require actual model training (NOT re-running G0v3 wholesale):
1. tabular_honest_specialist: train specialist exactly as G0v3 (same train loop,
   C only, conditioned), but EVAL on a held-out test split of family C
   (split 400 -> 350 train / 50 test). Quantifies how much of sp/ridge<1 comes
   from in-sample eval + target scale.
2. tabular_icl_trained: joint_eq-style model (D=272, train on A+B) evaluated
   on C with a fewshot channel whose support_y weights are TRAINED (the G0v3
   protocol never trains the support pathway: no support during training).
   Retrains with support tokens from A/B batches to test the "ICL probe is
   untrained" defect hypothesis. Small: 3 seeds x 2 configs to bound cost.
3. lr_probe: joint_eq on NL-tabular with lr sweep {3e-4, 1e-3} to test
   undertraining hypothesis (dogma 2) on the modality where eq/ridge is
   smallest (1.8x) and undertraining is most plausible.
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
from data_v2 import make_family_data, FAMILIES, MODALITIES
from model_v3 import ToyLQMv3
from model_v2 import capacity_variants

DEV = "mps" if torch.backends.mps.is_available() else "cpu"
SPLITS = [("AR", "NL", "SW"), ("AR", "SW", "NL"), ("NL", "SW", "AR")]
FAM_DROPOUT = 0.25


def train_like_g0v3(dims, train_fams, data, epochs, lr=3e-4, conditioned=True, seed=0,
                    use_support=False):
    """train_g0v3.train_model clone, optionally with support tokens in training."""
    torch.manual_seed(seed); np.random.seed(seed)
    model = ToyLQMv3(d_model=dims, conditioned=conditioned).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf = nn.MSELoss()
    loaders = {}
    for fam in train_fams:
        for m in MODALITIES:
            x = torch.from_numpy(data[fam][m]["x"]); y = torch.from_numpy(data[fam][m]["y"])
            dt = data[fam][m]["dt"]
            dt = torch.from_numpy(dt) if dt is not None else None
            ds = torch.utils.data.TensorDataset(x, y, dt) if dt is not None else torch.utils.data.TensorDataset(x, y)
            loaders[(fam, m)] = torch.utils.data.DataLoader(ds, batch_size=64, shuffle=True)
    keys = list(loaders)
    steps = max(len(loaders[k]) for k in keys)
    rng = np.random.default_rng(seed + 999)
    model.train()
    for ep in range(epochs):
        iters = {k: iter(loaders[k]) for k in keys}
        for _ in range(steps):
            opt.zero_grad(); total = 0.0
            use_unk = conditioned and (rng.random() < FAM_DROPOUT)
            for k in keys:
                fam, m = k
                try:
                    b = next(iters[k])
                except StopIteration:
                    iters[k] = iter(loaders[k]); b = next(iters[k])
                if len(b) == 3:
                    xb, yb, db = [t.to(DEV) for t in b]
                else:
                    xb, yb = [t.to(DEV) for t in b]; db = None
                fam_tok = "UNK" if use_unk else fam
                support = None
                if use_support:
                    # sample 8 support examples from the SAME family+modality batch pool
                    pool = data[fam][m]
                    idx = np.random.choice(len(pool["x"]), size=8, replace=False)
                    sx = torch.from_numpy(pool["x"][idx]).to(DEV)
                    sy = torch.from_numpy(pool["y"][idx]).to(DEV)
                    sdt = pool["dt"]
                    sdt = torch.from_numpy(sdt[idx]).to(DEV) if sdt is not None else None
                    support = (sx, sy, sdt)
                total = total + lossf(model(xb, m, fam_tok, db, support=support), yb)
            (total / len(keys)).backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        sched.step()
    return model


def eval_mase(model, X, Y, modality, family, dt=None, support=None, naive="mean"):
    model.eval()
    x = torch.from_numpy(X).to(DEV); y = torch.from_numpy(Y).to(DEV)
    dt_t = torch.from_numpy(dt).to(DEV) if dt is not None else None
    with torch.no_grad():
        preds = []
        for i in range(0, len(x), 256):
            xb = x[i:i+256]
            preds.append(model(xb, modality, family, None if dt_t is None else dt_t[i:i+256], support=support))
        pred = torch.cat(preds)
        mse = nn.functional.mse_loss(pred, y).item()
        if naive == "mean":
            nv = y.mean().expand_as(y)
        else:
            nv = x[:, -1]
        naive_mse = nn.functional.mse_loss(nv, y).item()
    return mse / (naive_mse + 1e-8), mse


def make_support_np(X, Y, DT, k=16, seed=0):
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(X), size=k, replace=False)
    sx = torch.from_numpy(X[idx]); sy = torch.from_numpy(Y[idx])
    sdt = torch.from_numpy(DT[idx]) if DT is not None else None
    return sx, sy, sdt


def main():
    dims = capacity_variants()
    t0 = time.time()
    OUT = {}

    # --- 1. honest specialist on tabular (train/test split inside C) ---
    print("=== 1. tabular honest specialist (350/50 split inside C) ===")
    res_honest = []
    for gi, sp in enumerate(SPLITS):
        C = sp[2]
        for s in range(3):
            dseed = s * 100 + gi
            dC = make_family_data(C, dseed, n=400)
            X, Y = dC["tabular"]["x"], dC["tabular"]["y"]
            # deterministic 350/50 split
            Xtr, Ytr = X[:350], Y[:350]
            Xte, Yte = X[350:], Y[350:]
            # train on TRAIN part only, C-conditioned (as close to G0v3 as possible)
            data_tr = {C: {"timeseries": dC["timeseries"], "tabular": {"x": Xtr, "y": Ytr, "dt": None},
                           "irregular": dC["irregular"]}}
            # NB: ts/irr parts are full C data; tabular restricted to train part.
            # For tabular eval this is the relevant part.
            model = train_like_g0v3(dims["specialist"], [C], data_tr, epochs=40, seed=s)
            mase_te, mse_te = eval_mase(model, Xte, Yte, "tabular", C, None)
            mase_tr_, _ = eval_mase(model, Xtr, Ytr, "tabular", C, None)
            # oracle ridge on the SAME test 50
            Xd = np.column_stack([np.ones(50), Xte]); reg = 1.0*np.eye(17); reg[0,0]=0.0
            w = np.linalg.solve(Xd.T@Xd+reg, Xd.T@Yte)
            ridge_te = float(np.mean((Xd@w - Yte)**2))
            res_honest.append({"key": f"split{gi}_C{C}_s{s}", "mase_test50": mase_te,
                               "mase_train350": mase_tr_, "ridge_test50": ridge_te,
                               "sp/ridge_test50": mse_te / ridge_te})
            print(f"split{gi} C={C} s{s}: spec mase(test50)={mase_te:.3f} mase(train350)={mase_tr_:.3f} "
                  f"sp/ridge(test50)={mse_te/ridge_te:.2f}")
    OUT["honest_specialist_tabular"] = res_honest

    # --- 3. lr probe on NL tabular (split1) ---
    print("\n=== 3. NL-tabular lr probe (joint_eq, split1) ===")
    res_lr = []
    for s in range(3):
        dseed = s * 100 + 1
        A, B = "AR", "SW"
        dA, dB = make_family_data(A, dseed, n=400), make_family_data(B, dseed, n=400)
        data = {A: dA, B: dB}
        dC = make_family_data("NL", dseed, n=400)
        for lr in (3e-4, 1e-3):
            model = train_like_g0v3(dims["joint_eq"], [A, B], data, epochs=40, lr=lr, seed=s)
            m, abs_ = eval_mase(model, dC["tabular"]["x"], dC["tabular"]["y"], "tabular", "UNK", None)
            res_lr.append({"seed": s, "lr": lr, "mase": m})
            print(f"seed{s} lr={lr}: joint_eq NL-tab MASE={m:.3f}")
    OUT["lr_probe_NL_tabular"] = res_lr

    # --- 2. ICL-trained probe (split1 NL, split2 AR; 2 seeds for cost) ---
    print("\n=== 2. tabular ICL-trained probe (support tokens during training) ===")
    res_icl = []
    for gi, (A, B, C) in [(1, ("AR", "SW", "NL")), (2, ("NL", "SW", "AR"))]:
        for s in range(2):
            dseed = s * 100 + gi
            dA, dB = make_family_data(A, dseed, n=400), make_family_data(B, dseed, n=400)
            data = {A: dA, B: dB}
            dC = make_family_data(C, dseed, n=400)
            X, Y = dC["tabular"]["x"], dC["tabular"]["y"]
            model = train_like_g0v3(dims["joint_eq"], [A, B], data, epochs=40, seed=s, use_support=True)
            sup = make_support_np(X, Y, None, k=16, seed=s)
            sup_dev = (sup[0].to(DEV), sup[1].to(DEV), None)
            m_fs, _ = eval_mase(model, X, Y, "tabular", "UNK", None, support=sup_dev)
            m_zs, _ = eval_mase(model, X, Y, "tabular", "UNK", None)
            res_icl.append({"config": f"split{gi}_C{C}_s{s}", "mase_fewshot": m_fs, "mase_zeroshot": m_zs})
            print(f"split{gi} C={C} s{s}: ICL-trained fs MASE={m_fs:.3f} (zs {m_zs:.3f})")
    OUT["icl_trained_probe"] = res_icl

    import json
    json.dump(OUT, open(f"{BASE}/audits/x2_scripts/x2_probes.json", "w"), indent=1)
    print(f"\nDone in {time.time()-t0:.0f}s; saved x2_probes.json")


if __name__ == "__main__":
    main()
