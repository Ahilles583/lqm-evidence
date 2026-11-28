#!/usr/bin/env python3
"""G53-2 §3: verify V_phys_I formula against the mathematical first integral of LV.
1) symbolic check of dI/dt == 0 via sympy-free finite differences (and analytic by hand in report);
2) numeric drift of I and legacy H along TRUE trajectories from preds_real.json meta;
3) independent recompute of V_phys_I per-seed r (clipped corr) from preds_real.json;
4) compare to shipped replication.json values."""
import json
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


R = _LQM_ROOT
C, D = 0.8, 0.4

d = json.load(open(R + "/results/p1/preds_real.json"))
rep = json.load(open(R + "/results/p1/replication.json"))

def i_val(x, y, a, b): return D * x - C * np.log(x) + b * y - a * np.log(y)
def h_val(x, y, a, b): return b * x - np.log(x) + a * y - np.log(y)

# --- 1) numeric dI/dt along true ODE field (finite differences on the vector field) ---
# x' = a x - b x y ; y' = -c y + d x y. dI/dt = Ix*x' + Iy*y'
def dIdt(x, y, a, b):
    Ix = D - C / x
    Iy = b - a / y
    return Ix * (a * x - b * x * y) + Iy * (-C * y + D * x * y)

def dHdt(x, y, a, b):
    Hx = b - 1.0 / x
    Hy = a - 1.0 / y
    return Hx * (a * x - b * x * y) + Hy * (-C * y + D * x * y)

rng = np.random.default_rng(0)
max_dI, max_dH = 0.0, 0.0
for _ in range(10000):
    a = rng.uniform(0.5, 1.5); b = rng.uniform(0.1, 0.5)
    x = rng.uniform(0.5, 2.0); y = rng.uniform(0.5, 2.0)
    max_dI = max(max_dI, abs(dIdt(x, y, a, b)))
    max_dH = max(max_dH, abs(dHdt(x, y, a, b)))
print(f"[1] vector-field check: max|dI/dt| = {max_dI:.3e} (true invariant -> ~0); max|dH/dt| = {max_dH:.3e} (legacy H -> NOT 0)")

# --- 2) drift along TRUE meta trajectories ---
driftI, driftH = [], []
for si in range(5):
    recs = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == "D2"]
    for rec in recs:
        m = rec["meta"]; a, b = m["a"], m["b"]
        x = np.maximum(np.array(m["prey_true"]), 1e-6)
        y = np.maximum(np.array(m["pred_true"]), 1e-6)
        K = len(rec["sy"])
        Is = i_val(x[:K], y[:K], a, b); Hs = h_val(x[:K], y[:K], a, b)
        driftI.append(float(np.abs(i_val(x, y, a, b) - Is.mean()).mean() / (Is.std() + 1e-6)))
        driftH.append(float(np.abs(h_val(x, y, a, b) - m["H_support_mean"]).mean() / (Hs.std() + 1e-6)))
print(f"[2] true-trajectory drift (support-std units): I = {np.mean(driftI):.6f} +- {np.std(driftI):.2e};  H = {np.mean(driftH):.4f}")

# --- 3) independent V_phys_I recompute (mirror of v2 formula, own code) ---
def v_phys_i(rec, tool):
    m = rec["meta"]; a, b = m["a"], m["b"]
    pred_std = np.array(rec["preds"][tool])
    prey_pred = np.maximum(pred_std * rec["ys"] + rec["ym"], 1e-6)
    K = len(rec["sy"])
    pred_true = np.maximum(np.array(m["pred_true"])[K:], 1e-6)
    I = D * prey_pred - C * np.log(prey_pred) + b * pred_true - a * np.log(pred_true)
    prey_s = np.maximum(np.array(m["prey_true"])[:K], 1e-6)
    pred_s = np.maximum(np.array(m["pred_true"])[:K], 1e-6)
    I_s = D * prey_s - C * np.log(prey_s) + b * pred_s - a * np.log(pred_s)
    scale = float(np.std(I_s)) + 1e-6
    return float(-np.mean(np.abs(I - I_s.mean())) / scale)

per_seed = []
for si in range(5):
    recs = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == "D2"]
    S, Cc = [], []
    for rec in recs:
        for tool in sorted(rec["preds"]):
            S.append(v_phys_i(rec, tool)); Cc.append(rec["corr"][tool])
    r = float(np.corrcoef(np.array(S), np.array(Cc))[0, 1])
    per_seed.append(r)
    print(f"[3] seed{si}: r(V_phys_I, corr) = {r:+.4f}  (n={len(S)})")
print(f"[3] mean r = {np.mean(per_seed):+.4f} +- {np.std(per_seed):.4f}; negative seeds {sum(1 for x in per_seed if x<0)}/5")

# --- 4) shipped values ---
shipped_ps = [rep["results"]["D2"]["per_seed"][s]["V_phys_I"]["r"] for s in sorted(rep["results"]["D2"]["per_seed"])]
shipped_agg = rep["results"]["D2"]["aggregate"]["V_phys_I"]
print(f"[4] shipped per-seed: {[round(x,4) for x in shipped_ps]}")
print(f"[4] shipped agg: mean_r={shipped_agg['mean_r']:+.4f} std_r={shipped_agg['std_r']:.4f} CI[{shipped_agg['ci_lo_mean']:+.3f},{shipped_agg['ci_hi_mean']:+.3f}]")
print(f"[4] max |mine - shipped| per-seed = {max(abs(a-b) for a,b in zip(per_seed, shipped_ps)):.2e}")
print(f"[4] guard field: {rep.get('legacy_arm_guard')}")
