"""G8 step 1: collect REAL tool predictions + support/query + latency for verifier design.
Unlike B2 build_dataset (correctness only), this saves predictions so verifiers can be
computed WITHOUT ground-truth access (no cyclic proxies). Pre-registered: G8-protocol.md.
"""
from __future__ import annotations
import argparse, json, time
import numpy as np
import torch
from b0_model import ICLCore
from b2_tools import execute_tool, COSTS
from train_b2 import make_task, correctness, task_features, FAMS, TOOLS, DEV


def collect(n_per_fam, seed0, icl):
    recs = []
    for fam in FAMS:
        for i in range(n_per_fam):
            seed = seed0 + i
            sx, sy, qx, qy = make_task(fam, seed)
            sx5 = np.zeros((len(sx), 5)); sx5[:, :sx.shape[1]] = sx
            qx5 = np.zeros((len(qx), 5)); qx5[:, :qx.shape[1]] = qx
            core_pred = execute_tool("core_icl", sx5, sy, qx5, icl)
            feats = task_features(sx, sy, qx, core_pred)
            preds, corr, lat = {}, {}, {}
            for tool in TOOLS:
                t0 = time.perf_counter()
                if tool == "core_icl":
                    p = core_pred
                elif tool in ("arima", "ode_solver"):
                    p = execute_tool(tool, sx, sy, qx)
                else:
                    p = execute_tool(tool, sx5, sy, qx5)
                lat[tool] = (time.perf_counter() - t0) * 1000.0
                preds[tool] = p.tolist()
                corr[tool] = correctness(p, qy, sy)
            recs.append({
                "fam": fam, "seed": seed,
                "sx": sx.tolist(), "sy": sy.tolist(),
                "qx": qx.tolist(), "qy": qy.tolist(),
                "feats": feats.tolist(),
                "preds": preds, "corr": corr, "lat_ms": lat,
            })
    return recs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--train-per-fam", type=int, default=100)
    ap.add_argument("--eval-per-fam", type=int, default=50)
    ap.add_argument("--out", default="results/g8_preds.json")
    args = ap.parse_args()
    icl = ICLCore(d_model=128, nlayer=4).to(DEV)
    from train_b0 import batch_tasks, TRAIN_FAMILIES
    opt = torch.optim.AdamW(icl.parameters(), lr=3e-4, weight_decay=0.01)
    t0 = time.time()
    print("Training B0 core inline (200 ep)...", flush=True)
    for ep in range(200):
        sx, sy, qx, qy = batch_tasks(list(TRAIN_FAMILIES), ep * 1000, 256, k=32)
        opt.zero_grad()
        loss = ((icl(sx, sy, qx) - qy) ** 2).mean()
        loss.backward(); torch.nn.utils.clip_grad_norm_(icl.parameters(), 1.0); opt.step()
    icl.eval()
    print(f"[{time.time()-t0:.0f}s] core ready; collecting", flush=True)
    out = {}
    for seed in range(args.seeds):
        tr = collect(args.train_per_fam, seed * 100000, icl)
        ev = collect(args.eval_per_fam, seed * 100000 + 500000, icl)
        out[f"seed{seed}"] = {"train": tr, "eval": ev}
        print(f"[{time.time()-t0:.0f}s] seed{seed}: train={len(tr)} eval={len(ev)}", flush=True)
        with open(args.out, "w") as f:
            json.dump({"config": vars(args), "tools": TOOLS, "costs": COSTS, "seeds": out}, f)
    print(f"Saved {args.out}; total {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()