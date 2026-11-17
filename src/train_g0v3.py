"""G0v3 held-out transfer gate (artifact-fixed, pre-registered G0v3-protocol.md).

Fixes vs G0v2: (1) support = k individual tokens; (2) trained UNK family-embedding
via random family-dropout during training; eval on held-out uses UNK.
Arms: specialist_C, joint_eq, joint_big, joint_eq_cf, joint_eq_fewshot, naive.
"""
from __future__ import annotations
import json, time, argparse
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from data_v2 import make_family_data, FAMILIES, MODALITIES
from model_v3 import ToyLQMv3, FAM_IDX
from model_v2 import count_params, capacity_variants

DEV = "mps" if torch.backends.mps.is_available() else "cpu"
SPLITS = [("AR", "NL", "SW"), ("AR", "SW", "NL"), ("NL", "SW", "AR")]
FAM_DROPOUT = 0.25  # fraction of training steps using UNK family token


def tensors(d, m):
    x = torch.from_numpy(d[m]["x"]); y = torch.from_numpy(d[m]["y"])
    dt = d[m]["dt"]
    return (x, y, torch.from_numpy(dt)) if dt is not None else (x, y, None)


def eval_mase(model, d, m, family, conditioned, support=None):
    model.eval()
    x, y, dt = tensors(d, m)
    x, y = x.to(DEV), y.to(DEV)
    dt = dt.to(DEV) if dt is not None else None
    sup = None
    if support is not None:
        sx, sy, sdt = support
        sup = (sx.to(DEV), sy.to(DEV), sdt.to(DEV) if sdt is not None else None)
    with torch.no_grad():
        preds = []
        for i in range(0, len(x), 256):
            xb = x[i:i+256]; db = dt[i:i+256] if dt is not None else None
            preds.append(model(xb, m, family, db, support=sup))
        pred = torch.cat(preds)
        mse = nn.functional.mse_loss(pred, y).item()
        naive = y.mean() if m == "tabular" else x[:, -1]
        naive_mse = nn.functional.mse_loss(naive.expand_as(y), y).item()
    return mse / (naive_mse + 1e-8)


def make_support(d, m, k=16, seed=0):
    rng = np.random.default_rng(seed)
    idx = rng.choice(len(d[m]["x"]), size=k, replace=False)
    x = torch.from_numpy(d[m]["x"][idx]); y = torch.from_numpy(d[m]["y"][idx])
    dt = torch.from_numpy(d[m]["dt"][idx]) if d[m]["dt"] is not None else None
    return (x, y, dt)


def train_model(dims, train_fams, data, epochs, lr=3e-4, conditioned=True, seed=0):
    torch.manual_seed(seed); np.random.seed(seed)
    model = ToyLQMv3(d_model=dims, conditioned=conditioned).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf = nn.MSELoss()
    loaders = {}
    for fam in train_fams:
        for m in MODALITIES:
            x, y, dt = tensors(data[fam], m)
            ds = TensorDataset(x, y, dt) if dt is not None else TensorDataset(x, y)
            loaders[(fam, m)] = DataLoader(ds, batch_size=64, shuffle=True)
    keys = list(loaders)
    steps = max(len(loaders[k]) for k in keys)
    rng = np.random.default_rng(seed + 999)
    model.train()
    for ep in range(epochs):
        iters = {k: iter(loaders[k]) for k in keys}
        for _ in range(steps):
            opt.zero_grad(); total = 0.0
            # family-dropout: with prob p use UNK for ALL keys this step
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
                total = total + lossf(model(xb, m, fam_tok, db), yb)
            (total / len(keys)).backward()
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
        sched.step()
    return model


def run_split(split, seed, data, epochs, dims):
    A, B, C = split
    out = {}
    sp = train_model(dims["specialist"], [C], data, epochs, seed=seed)
    jeq = train_model(dims["joint_eq"], [A, B], data, epochs, conditioned=True, seed=seed)
    jbig = train_model(dims["joint_big"], [A, B], data, epochs, conditioned=True, seed=seed)
    jcf = train_model(dims["joint_eq"], [A, B], data, epochs, conditioned=False, seed=seed)
    sup = {m: make_support(data[C], m, k=16, seed=seed) for m in MODALITIES}
    for m in MODALITIES:
        # held-out eval uses UNK family token (honest conditioned transfer)
        out[m] = {
            "naive": 1.0,
            "specialist_C": eval_mase(sp, data[C], m, C, True),
            "joint_eq": eval_mase(jeq, data[C], m, "UNK", True),
            "joint_big": eval_mase(jbig, data[C], m, "UNK", True),
            "joint_eq_cf": eval_mase(jcf, data[C], m, "UNK", False),
            "joint_eq_fewshot": eval_mase(jeq, data[C], m, "UNK", True, support=sup[m]),
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--split", type=int, default=-1)
    ap.add_argument("--out", default="results/g0v3.json")
    args = ap.parse_args()
    dims = capacity_variants()
    splits = SPLITS if args.split < 0 else [SPLITS[args.split]]
    results = {}
    t0 = time.time()
    for si, split in enumerate(splits):
        gidx = si if args.split < 0 else args.split
        for seed in range(args.seeds):
            data = {fam: make_family_data(fam, seed*100+gidx, n=args.n) for fam in FAMILIES}
            key = f"split{gidx}_{'-'.join(split)}_s{seed}"
            res = run_split(split, seed, data, args.epochs, dims)
            results[key] = res
            line = " ".join(f"{m[:3]}:eq={res[m]['joint_eq']:.2f}/fs={res[m]['joint_eq_fewshot']:.2f}/sp={res[m]['specialist_C']:.2f}" for m in MODALITIES)
            print(f"[{time.time()-t0:6.1f}s] {key:24s} {line}", flush=True)
            with open(args.out, "w") as f:
                json.dump({"results": results, "dims": dims,
                           "params_M": {k: count_params(ToyLQMv3(d_model=v))/1e6 for k, v in dims.items()},
                           "config": vars(args), "device": DEV, "fam_dropout": FAM_DROPOUT}, f, indent=2)
    print(f"\nSaved {args.out}; total {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()