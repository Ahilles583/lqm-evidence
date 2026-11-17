#!/usr/bin/env python3
"""P2 tabular artifact check (pre-registered protocol.md). Run ONCE.
Reconstructs abs MSE from g0v3.json MASE x regenerated naive_mse; compares to ridge-oracle and train-mean denominator.
"""
import json, os, sys
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(REPO, "results", "p2")
R = REPO
sys.path.insert(0, os.path.join(REPO, "src"))
from data_v2 import make_family_data, FAMILIES

SPLITS = [("AR", "NL", "SW"), ("AR", "SW", "NL"), ("NL", "SW", "AR")]

def ridge_oracle_mse(X, Y, lam=1.0):
    d = X.shape[1]
    Xd = np.column_stack([np.ones(len(X)), X])
    reg = lam * np.eye(d + 1); reg[0, 0] = 0.0
    w = np.linalg.solve(Xd.T @ Xd + reg, Xd.T @ Y)
    pred = Xd @ w
    return float(np.mean((pred - Y) ** 2))

def main():
    g = json.load(open(os.path.join(R, "results", "gates", "g0v3.json")))
    out = {"per_config": {}, "verdict": None}
    nl_rows = []
    for gidx, split in enumerate(SPLITS):
        A, B, C = split
        for seed in range(3):
            key = f"split{gidx}_{'-'.join(split)}_s{seed}"
            data_seed = seed * 100 + gidx
            # regenerate held-out family C tabular (same seed as training run)
            dC = make_family_data(C, data_seed, n=400)
            X, Y = dC["tabular"]["x"], dC["tabular"]["y"]
            eval_mean = float(Y.mean())
            naive_mse = float(np.mean((Y - eval_mean) ** 2))
            zero_mse = float(np.mean(Y ** 2))
            ridge_mse = ridge_oracle_mse(X, Y)
            # train-mean denominator: regenerate family C with train seed? train used families A,B only.
            # train-mean of C is unavailable at train time; use theoretical: regenerate C with seed-1 offset
            # as proxy for 'another sample of same family' (documented proxy, not actual train data)
            dC2 = make_family_data(C, data_seed + 7777, n=400)
            train_mean_proxy = float(dC2["tabular"]["y"].mean())
            naive_mse_trainmean = float(np.mean((Y - train_mean_proxy) ** 2))
            res = g["results"][key]["tabular"]
            arms = {}
            for arm, mase in res.items():
                if arm == "naive": continue
                abs_mse = mase * naive_mse
                arms[arm] = {"mase_evalmean": mase, "abs_mse": abs_mse,
                             "mase_trainmean": abs_mse / (naive_mse_trainmean + 1e-8),
                             "ratio_to_ridge": abs_mse / (ridge_mse + 1e-8)}
            cfg = {"held_out": C, "seed": data_seed, "eval_mean": eval_mean,
                   "train_mean_proxy": train_mean_proxy, "naive_mse_evalmean": naive_mse,
                   "naive_mse_trainmean": naive_mse_trainmean, "zero_mse": zero_mse,
                   "ridge_oracle_mse": ridge_mse, "Y_std": float(Y.std()),
                   "Y_skew": float(((Y - Y.mean()) ** 3).mean() / (Y.std() ** 3 + 1e-9)),
                   "arms": arms}
            out["per_config"][key] = cfg
            if C == "NL":
                je = arms["joint_eq"]
                nl_rows.append({"key": key, "mase_eval": je["mase_evalmean"],
                                "mase_train": je["mase_trainmean"],
                                "ratio_ridge": je["ratio_to_ridge"]})
            print(f"{key} C={C} naive_mse={naive_mse:.3f} ridge={ridge_mse:.3f} "
                  f"eq_abs={arms['joint_eq']['abs_mse']:.3f} eq/r={arms['joint_eq']['ratio_to_ridge']:.2f} "
                  f"sp/r={arms['specialist_C']['ratio_to_ridge']:.2f}", flush=True)
    # verdict on NL (worst MASE family)
    art_conf = sum(1 for r in nl_rows if r["mase_eval"] > 1 and r["mase_train"] < 1 and r["ratio_ridge"] <= 1.2)
    art_ref = sum(1 for r in nl_rows if r["ratio_ridge"] > 2.0)
    if art_conf >= 2:
        verdict = "ARTIFACT-CONFIRMED"
    elif art_ref >= 2:
        verdict = "ARTIFACT-REFUTED"
    else:
        verdict = "INCONCLUSIVE"
    out["verdict"] = {"final": verdict, "nl_rows": nl_rows,
                      "artifact_confirmed_count": art_conf, "artifact_refuted_count": art_ref}
    with open(os.path.join(HERE, "p2_tabular.json"), "w") as f:
        json.dump(out, f, indent=1)
    print("\n=== VERDICT ===", verdict, flush=True)
    print(json.dumps(out["verdict"], indent=1), flush=True)
    print("Saved p2_tabular.json", flush=True)

if __name__ == "__main__":
    main()