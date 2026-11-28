#!/usr/bin/env python3
"""X2 audit script C (numpy only): per-series AR(p) baselines for timeseries.

For each family/config, fit AR(p) (OLS, per single series, on its own 128
context points) and predict the next value. No pretraining, no cross-series
transfer, no neural net. This is the 'trivial local adaptation' floor that
joint_eq (a 5.6M param pretrained transformer) is compared against.
Also: theoretical noise floors and persistence-vs-floor diagnostics.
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
from data_v2 import make_family_data

SPLITS = [("AR", "NL", "SW"), ("AR", "SW", "NL"), ("NL", "SW", "AR")]
G = json.load(open(f"{BASE}/results/gates/g0v3.json"))["results"]
OUT = {}


def ar_p_predict(x, p):
    """Fit AR(p) on one series x (length L) via OLS, predict next value."""
    L = len(x)
    if L <= p + 2:
        return x[-1]
    X = np.column_stack([np.ones(L - p)] + [x[p - 1 - j: L - 1 - j] for j in range(p)])
    y = x[p:]
    try:
        w, *_ = np.linalg.lstsq(X, y, rcond=None)
    except np.linalg.LinAlgError:
        return x[-1]
    feat = np.concatenate([[1.0], x[::-1][:p]])
    return float(feat @ w)


def main():
    print("=== timeseries: joint_eq vs per-series AR(p) OLS (no pretraining) ===")
    print(f"{'key':22s} {'C':3s} | {'naive':>6s} {'AR(1)':>6s} {'AR(2)':>6s} {'AR(4)':>6s} | {'eq':>6s} {'sp':>6s}")
    rows = []
    for gi, sp in enumerate(SPLITS):
        A, B, C = sp
        for s in range(3):
            key = f"split{gi}_{'-'.join(sp)}_s{s}"
            dC = make_family_data(C, s * 100 + gi, n=400)
            X, Y = dC["timeseries"]["x"], dC["timeseries"]["y"]
            naive_mse = float(np.mean((X[:, -1] - Y) ** 2))
            res = {}
            for p in (1, 2, 4):
                preds = np.array([ar_p_predict(X[i], p) for i in range(len(X))])
                res[f"AR({p})"] = float(np.mean((preds - Y) ** 2)) / naive_mse
            eq = G[key]["timeseries"]["joint_eq"]
            spp = G[key]["timeseries"]["specialist_C"]
            rows.append({"key": key, "C": C, **res, "eq": eq, "sp": spp})
            print(f"{key:22s} {C:3s} | 1.000 {res['AR(1)']:6.3f} {res['AR(2)']:6.3f} {res['AR(4)']:6.3f} | {eq:6.3f} {spp:6.3f}")
    OUT["ts_ar_baselines"] = rows

    # mean per family
    print("\n=== mean per held-out family ===")
    for fam in ("AR", "NL", "SW"):
        sel = [r for r in rows if r["C"] == fam]
        if sel:
            print(f"{fam}: AR(2)={np.mean([r['AR(2)'] for r in sel]):.3f} "
                  f"AR(4)={np.mean([r['AR(4)'] for r in sel]):.3f} "
                  f"eq={np.mean([r['eq'] for r in sel]):.3f} sp={np.mean([r['sp'] for r in sel]):.3f}")

    print("\n=== irregular: per-series AR(2) on the (padded) observed points ===")
    irr_rows = []
    for gi, sp in enumerate(SPLITS):
        A, B, C = sp
        for s in range(3):
            key = f"split{gi}_{'-'.join(sp)}_s{s}"
            dC = make_family_data(C, s * 100 + gi, n=400)
            X, Y = dC["irregular"]["x"], dC["irregular"]["y"]
            DT = dC["irregular"]["dt"]
            naive_mse = float(np.mean((X[:, -1] - Y) ** 2))
            preds = np.array([ar_p_predict(X[i], 2) for i in range(len(X))])
            ar2 = float(np.mean((preds - Y) ** 2)) / naive_mse
            eq = G[key]["irregular"]["joint_eq"]
            spp = G[key]["irregular"]["specialist_C"]
            irr_rows.append({"key": key, "C": C, "AR(2)": ar2, "eq": eq, "sp": spp})
            print(f"{key:22s} {C:3s} | AR(2)={ar2:6.3f} eq={eq:6.3f} sp={spp:6.3f}")
    OUT["irr_ar_baselines"] = irr_rows

    json.dump(OUT, open(f"{BASE}/audits/x2_scripts/x2_ar_baselines.json", "w"), indent=1)
    print("\nSaved x2_ar_baselines.json")


if __name__ == "__main__":
    main()
