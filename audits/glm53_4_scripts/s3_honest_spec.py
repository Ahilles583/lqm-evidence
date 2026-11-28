"""G53-4 S3b v2: reproduce the EXACT x2_probes honest-specialist protocol
(deterministic first-350/last-50 split, ridge fit ON TEST-50 = ridge-oracle-on-test)
to reconcile 1.885 vs 4.14, plus a TRULY honest ridge (fit on 350, eval on 50).

This mirrors x2_probes.py::main block 1 for split2_s1 (AR, dseed=102) but
WITHOUT torch: we take the shipped specialist mase_test50 from x2_probes.json
and recompute only the ridge denominators.
"""
import json
import numpy as np
import sys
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

xp = json.load(open(f"{BASE}/audits/x2_scripts/x2_probes.json"))

# split2_s1: gi=2, s=1 -> dseed = 1*100 + 2 = 102, C=AR
dseed = 102
dC = make_family_data("AR", dseed, n=400)
X = np.asarray(dC["tabular"]["x"], dtype=np.float64)
Y = np.asarray(dC["tabular"]["y"], dtype=np.float64).ravel()
Xtr, Ytr = X[:350], Y[:350]
Xte, Yte = X[350:], Y[350:]
print(f"AR tabular dseed={dseed}: split first350/last50 (X2 deterministic split)")

# (a) X2's ridge: fit on TEST 50 (oracle on test), intercept unpenalized
Xd = np.column_stack([np.ones(50), Xte])
reg = 1.0 * np.eye(17); reg[0, 0] = 0.0
w = np.linalg.solve(Xd.T @ Xd + reg, Xd.T @ Yte)
ridge_test50 = float(np.mean((Xd @ w - Yte) ** 2))
print(f"ridge fit ON TEST50 (X2 convention): MSE = {ridge_test50:.6f}")

# (b) honest ridge: fit on 350, eval on 50
X1 = np.column_stack([np.ones(350), Xtr])
reg2 = 1.0 * np.eye(17); reg2[0, 0] = 0.0
w2 = np.linalg.solve(X1.T @ X1 + reg2, X1.T @ Ytr)
Xte1 = np.column_stack([np.ones(50), Xte])
ridge_honest = float(np.mean((Xte1 @ w2 - Yte) ** 2))
print(f"ridge fit on 350, eval on 50 (honest): MSE = {ridge_honest:.6f}")

# specialist mse_test50: from shipped mase and naive (eval-mean over test50)
sp_mase = xp["honest_spec_split2_s1"]["mase_test50"]
naive_te = float(np.mean((Yte.mean() - Yte) ** 2))
sp_mse = sp_mase * naive_te
print(f"specialist mase_test50 (shipped) = {sp_mase:.6f}; naive_te MSE = {naive_te:.4f}; sp MSE = {sp_mse:.6f}")

print(f"\nsp/ridge with X2 (ridge on test): {sp_mse/ridge_test50:.4f}  [shipped 1.885]")
print(f"sp/ridge honest (ridge on 350):   {sp_mse/ridge_honest:.4f}")

# also for NL split1_s1 (dseed=101)
dseed_nl = 101
dN = make_family_data("NL", dseed_nl, n=400)
Xn = np.asarray(dN["tabular"]["x"], dtype=np.float64)
Yn = np.asarray(dN["tabular"]["y"], dtype=np.float64).ravel()
Xtrn, Ytrn = Xn[:350], Yn[:350]
Xten, Yten = Xn[350:], Yn[350:]
Xd = np.column_stack([np.ones(50), Xten]); reg = 1.0*np.eye(17); reg[0,0]=0.0
w = np.linalg.solve(Xd.T@Xd+reg, Xd.T@Yten)
r_test = float(np.mean((Xd@w - Yten)**2))
X1 = np.column_stack([np.ones(350), Xtrn]); reg2 = 1.0*np.eye(17); reg2[0,0]=0.0
w2 = np.linalg.solve(X1.T@X1+reg2, X1.T@Ytrn)
r_hon = float(np.mean((np.column_stack([np.ones(50), Xten])@w2 - Yten)**2))
sp_mase_nl = xp["honest_spec_split1_s1"]["mase_test50"]
naive_nl = float(np.mean((Yten.mean() - Yten) ** 2))
sp_mse_nl = sp_mase_nl * naive_nl
print(f"\nNL split1_s1: sp mase_test50={sp_mase_nl:.4f}, sp MSE={sp_mse_nl:.4f}")
print(f"  ridge on test: {r_test:.4f} -> sp/ridge {sp_mse_nl/r_test:.4f}  [shipped 0.180]")
print(f"  ridge on 350:  {r_hon:.4f} -> sp/ridge {sp_mse_nl/r_hon:.4f}")

out = {"AR": {"ridge_on_test": ridge_test50, "ridge_honest": ridge_honest,
              "sp_mse": sp_mse, "sp_over_ridge_test": sp_mse/ridge_test50,
              "sp_over_ridge_honest": sp_mse/ridge_honest},
       "NL": {"ridge_on_test": r_test, "ridge_honest": r_hon,
              "sp_mse": sp_mse_nl, "sp_over_ridge_test": sp_mse_nl/r_test,
              "sp_over_ridge_honest": sp_mse_nl/r_hon}}
json.dump(out, open(f"{BASE}/audits/glm53_4_scripts/s3_honest_spec.json", "w"), indent=1)
print("\nsaved -> audits/glm53_4_scripts/s3_honest_spec.json")
