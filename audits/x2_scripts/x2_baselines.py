#!/usr/bin/env python3
"""X2 audit script A (numpy only): data stats, validity checks, honest linear baselines.

1. Verify p2_tabular naive_mse regeneration (determinism / abs-MSE reconstruction validity).
2. Check X identity across families with same seed (leakage probe).
3. Tabular honest baselines per config (9):
   - ridge_cross: ridge(lam=1) fit on train families A+B (tab), eval on C (honest zero-shot linear)
   - ridge_support16: ridge fit on the 16 few-shot support examples (honest ICL linear baseline)
   - const0 / const_mean MASE
   - w marginalized zero-shot floors (Monte Carlo over W; knowing g_C; and UNK-mix)
4. Timeseries: naive_mse per family/config, implied abs MSE of arms, const0 MASE, y ranges.
"""
import json
import sys
import numpy as np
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
from data_v2 import make_family_data, gen_tabular, FAMILIES

SPLITS = [("AR", "NL", "SW"), ("AR", "SW", "NL"), ("NL", "SW", "AR")]
G = json.load(open(f"{BASE}/results/gates/g0v3.json"))["results"]
P = json.load(open(f"{BASE}/results/p2/p2_tabular.json"))
OUT = {}


def ridge_fit(X, Y, lam=1.0):
    d = X.shape[1]
    Xd = np.column_stack([np.ones(len(X)), X])
    reg = lam * np.eye(d + 1)
    reg[0, 0] = 0.0
    return np.linalg.solve(Xd.T @ Xd + reg, Xd.T @ Y)


def ridge_pred(X, w):
    return np.column_stack([np.ones(len(X)), X]) @ w


def make_support_idx(n, k, seed):
    rng = np.random.default_rng(seed)
    return rng.choice(n, size=k, replace=False)


def g_of(family, z):
    if family == "AR":
        return 0.7 * z + 0.3 * np.tanh(z)
    if family == "NL":
        return np.tanh(1.2 * z) - 0.2 * z ** 2
    if family == "SW":
        gate = (z > 0).astype(float)
        return gate * (0.8 * z) + (1 - gate) * (0.2 * z)
    raise ValueError(family)


def main():
    # --- 1. determinism / reconstruction validity ---
    print("=== 1. naive_mse regeneration check (p2_tabular validity) ===")
    maxdiff = 0.0
    for gi, sp in enumerate(SPLITS):
        C = sp[2]
        for s in range(3):
            key = f"split{gi}_{'-'.join(sp)}_s{s}"
            dseed = s * 100 + gi
            dC = make_family_data(C, dseed, n=400)
            Y = dC["tabular"]["y"]
            nm = float(np.mean((Y - Y.mean()) ** 2))
            ref = P["per_config"][key]["naive_mse_evalmean"]
            maxdiff = max(maxdiff, abs(nm - ref))
    print(f"max |regen - p2_tabular| naive_mse over 9 configs = {maxdiff:.2e}")
    OUT["naive_mse_regen_maxdiff"] = maxdiff

    # --- 2. X identity across families (same seed) ---
    print("\n=== 2. cross-family X identity check (same data seed) ===")
    dAR = make_family_data("AR", 101, n=400)
    dSW = make_family_data("SW", 101, n=400)
    same_x = np.array_equal(dAR["tabular"]["x"], dSW["tabular"]["x"])
    same_ts = np.array_equal(dAR["timeseries"]["x"], dSW["timeseries"]["x"])
    print(f"tabular X identical AR vs SW (seed 101): {same_x}")
    print(f"timeseries X identical AR vs SW (seed 101): {same_ts}")
    OUT["x_identical_cross_family"] = bool(same_x or same_ts)

    # --- 3. tabular honest baselines ---
    print("\n=== 3. tabular honest baselines per config ===")
    print(f"{'key':22s} {'C':3s} | {'eq_mase':>8s} {'ridge_cross':>11s} {'ridge_sup16':>11s} "
          f"{'const0':>7s} {'floor_gC':>8s} {'floor_UNK':>8s}")
    rows = []
    for gi, sp in enumerate(SPLITS):
        A, B, C = sp
        for s in range(3):
            key = f"split{gi}_{'-'.join(sp)}_s{s}"
            dseed = s * 100 + gi
            dA, dB, dC = (make_family_data(f, dseed, n=400) for f in (A, B, C))
            XA, YA = dA["tabular"]["x"], dA["tabular"]["y"]
            XB, YB = dB["tabular"]["x"], dB["tabular"]["y"]
            XC, YC = dC["tabular"]["x"], dC["tabular"]["y"]
            naive_mse = float(np.mean((YC - YC.mean()) ** 2))
            # honest zero-shot linear: fit on A+B, eval on C
            XAB = np.vstack([XA, XB])
            YAB = np.concatenate([YA, YB])
            w_cross = ridge_fit(XAB, YAB)
            mse_cross = float(np.mean((ridge_pred(XC, w_cross) - YC) ** 2))
            # honest ICL linear: fit on the 16 support examples (same idx logic as train_g0v3)
            idx = make_support_idx(400, 16, s)
            w_sup = ridge_fit(XC[idx], YC[idx])
            mse_sup = float(np.mean((ridge_pred(XC, w_sup) - YC) ** 2))
            # constant zero
            mse_c0 = float(np.mean(YC ** 2))
            # W-marginalized zero-shot floor: know g_C, W unknown (MC over W)
            rng = np.random.default_rng(dseed + 4242)
            Ws = rng.normal(0, 1, (256, 16))
            preds = np.stack([g_of(C, XC @ Ws[i]) for i in range(256)]).mean(0)
            mse_floor_gC = float(np.mean((preds - YC) ** 2))
            # UNK floor: family unknown, marginalize over all 3 links
            preds_unk = np.stack([
                np.stack([g_of(f, XC @ Ws[i]) for f in FAMILIES]).mean(0)
                for i in range(256)
            ]).mean(0)
            mse_floor_unk = float(np.mean((preds_unk - YC) ** 2))
            eq_mase = G[key]["tabular"]["joint_eq"]
            fs_mase = G[key]["tabular"]["joint_eq_fewshot"]
            r = {
                "key": key, "C": C,
                "eq_mase": eq_mase, "fs_mase": fs_mase,
                "ridge_cross_mase": mse_cross / naive_mse,
                "ridge_sup16_mase": mse_sup / naive_mse,
                "const0_mase": mse_c0 / naive_mse,
                "floor_gC_mase": mse_floor_gC / naive_mse,
                "floor_UNK_mase": mse_floor_unk / naive_mse,
            }
            rows.append(r)
            print(f"{key:22s} {C:3s} | {r['eq_mase']:8.3f} {r['ridge_cross_mase']:11.3f} "
                  f"{r['ridge_sup16_mase']:11.3f} {r['const0_mase']:7.3f} "
                  f"{r['floor_gC_mase']:8.3f} {r['floor_UNK_mase']:8.3f}")
    OUT["tabular_baselines"] = rows

    # --- 4. timeseries abs magnitudes ---
    print("\n=== 4. timeseries: naive_mse, implied abs MSE, const0, ranges ===")
    ts_rows = []
    for gi, sp in enumerate(SPLITS):
        A, B, C = sp
        for s in range(3):
            key = f"split{gi}_{'-'.join(sp)}_s{s}"
            dseed = s * 100 + gi
            dC = make_family_data(C, dseed, n=400)
            X, Y = dC["timeseries"]["x"], dC["timeseries"]["y"]
            naive = X[:, -1]
            naive_mse = float(np.mean((naive - Y) ** 2))
            r = G[key]["timeseries"]
            eq_abs = r["joint_eq"] * naive_mse
            sp_abs = r["specialist_C"] * naive_mse
            c0 = float(np.mean(Y ** 2))
            row = {
                "key": key, "C": C, "naive_mse": naive_mse,
                "eq_abs": eq_abs, "sp_abs": sp_abs,
                "const0_mase": c0 / naive_mse,
                "y_std": float(Y.std()), "y_min": float(Y.min()), "y_max": float(Y.max()),
                "eq_rmse": float(np.sqrt(eq_abs)),
            }
            ts_rows.append(row)
            print(f"{key} C={C}: naive_mse={naive_mse:.3f} eq_abs={eq_abs:8.2f} "
                  f"(rmse {row['eq_rmse']:6.2f}) sp_abs={sp_abs:6.3f} const0_mase={row['const0_mase']:6.2f} "
                  f"y in [{row['y_min']:.1f},{row['y_max']:.1f}] std={row['y_std']:.2f}")
    OUT["timeseries_abs"] = ts_rows

    # irregular same
    print("\n=== 4b. irregular: naive_mse, implied abs MSE ===")
    irr_rows = []
    for gi, sp in enumerate(SPLITS):
        A, B, C = sp
        for s in range(3):
            key = f"split{gi}_{'-'.join(sp)}_s{s}"
            dseed = s * 100 + gi
            dC = make_family_data(C, dseed, n=400)
            X, Y = dC["irregular"]["x"], dC["irregular"]["y"]
            naive = X[:, -1]
            naive_mse = float(np.mean((naive - Y) ** 2))
            r = G[key]["irregular"]
            irr_rows.append({"key": key, "C": C, "naive_mse": naive_mse,
                             "eq_abs": r["joint_eq"] * naive_mse,
                             "eq_rmse": float(np.sqrt(r["joint_eq"] * naive_mse)),
                             "y_std": float(Y.std())})
            print(f"{key} C={C}: naive_mse={naive_mse:.3f} eq_abs={irr_rows[-1]['eq_abs']:8.2f} "
                  f"(rmse {irr_rows[-1]['eq_rmse']:6.2f}) y_std={irr_rows[-1]['y_std']:.2f}")
    OUT["irregular_abs"] = irr_rows

    json.dump(OUT, open(f"{BASE}/audits/x2_scripts/x2_baselines.json", "w"), indent=1)
    print("\nSaved x2_baselines.json")


if __name__ == "__main__":
    main()
