#!/usr/bin/env python
"""G53-5 §3b: INDEPENDENT recompute of headline claims from raw preds
(my own implementation, no author code import).

- C2/C3/C6: D1/D2 clipped 1-MASE r (V_old_real vs corr) from
  results/p1/preds_real.json, per seed + mean/std.
- C4 (V_learn): needs trained model; only cross-checked vs replication.json.
- C5: V_phys_I per-seed r from raw preds (my own integral implementation).
- C9: X7 clipped/unclipped r per dataset from results/x7/preds.json.

V_old_real per protocol (src/p1_run_replication.py lines 20-27):
  v1 = all(pred in [sy.min()-3*std, sy.max()+3*std]) and all(|pred|<1e3)
  agree = mean over other tools of (mean|pred - pred_other| < 0.5)
  V = 0.5*v1 + 0.5*agree
corr = clipped 1-MASE (from collector; 0 = perfect/floor).
"""
import json, math, os
import numpy as np
from scipy import stats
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


REPO = _LQM_ROOT

def v_old_real_my(rec, tool, tools):
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    sy = np.array(rec["sy"], dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = 1.0 if (np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3)) else 0.0
    others = [t for t in tools if t != tool]
    agree = sum(1 for o in others if np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5)
    return 0.5 * v1 + 0.5 * agree / len(others)

def v_phys_i_my(rec, tool, C=0.8, D=0.4):
    """TRUE integral I = D*x - C*ln(x) + b*y - a*ln(y); drift along
    (prey_pred_raw, pred_true); normalization std(I on true support)+1e-6."""
    m = rec["meta"]; a, b = m["a"], m["b"]
    pred_std = np.array(rec["preds"][tool], dtype=np.float64)
    prey_pred = np.maximum(pred_std * rec["ys"] + rec["ym"], 1e-6)
    K = len(rec["sy"])
    pred_true = np.maximum(np.array(m["pred_true"], dtype=np.float64)[K:], 1e-6)
    I = D * prey_pred - C * np.log(prey_pred) + b * pred_true - a * np.log(pred_true)
    prey_s = np.maximum(np.array(m["prey_true"], dtype=np.float64)[:K], 1e-6)
    pred_s = np.maximum(np.array(m["pred_true"], dtype=np.float64)[:K], 1e-6)
    I_s = D * prey_s - C * np.log(prey_s) + b * pred_s - a * np.log(pred_s)
    scale = float(np.std(I_s)) + 1e-6
    return float(-np.mean(np.abs(I - I_s.mean())) / scale)

def pearson(a, b):
    return float(stats.pearsonr(a, b)[0])

preds = json.load(open(f"{REPO}/results/p1/preds_real.json"))
rep = json.load(open(f"{REPO}/results/p1/replication.json"))
led = json.load(open(f"{REPO}/results/p1/claim_ledger.json"))
lc = {c["id"]: c for c in led["claims"]}

print("=== C2/C3/C6: V_old_real vs clipped corr (my implementation) ===")
out = {}
for dom in ("D1", "D2"):
    rs = []
    for skey, sdata in preds["seeds"].items():
        ev = [r for r in sdata["eval"] if r["domain"] == dom]
        tools = sorted(ev[0]["preds"].keys())
        S, C = [], []
        for rec in ev:
            for t in tools:
                S.append(v_old_real_my(rec, t, tools))
                C.append(rec["corr"][t])
        S, C = np.array(S), np.array(C)
        r = pearson(S, C)
        fail = C < 0.5
        rf = pearson(S[fail], C[fail]) if fail.sum() > 3 else 0.0
        rp = pearson(S[~fail], C[~fail]) if (~fail).sum() > 3 else 0.0
        rs.append((r, rf, rp))
    mr = np.mean([x[0] for x in rs]); sd = np.std([x[0] for x in rs])
    mrf = np.mean([x[1] for x in rs]); mrp = np.mean([x[2] for x in rs])
    out[dom] = (mr, sd, mrf, mrp)
    print(f"{dom}: mean_r={mr:+.6f} std={sd:.6f} r_fail={mrf:+.4f} r_pass={mrp:+.4f} (n_seeds=5, n_rows/seed={len(ev)*len(tools)})")

# vs ledger independent_recheck (C2/C3)
for cid, dom in (("C2", "D1"), ("C3", "D2")):
    rk = lc[cid]["independent_recheck"]["recomputed"]
    d = abs(out[dom][0] - rk["mean_r"])
    print(f"{cid}: my mean_r vs ledger recomputed: |delta|={d:.3e}")
    # CI from replication.json
    agg = rep["results"][dom]["aggregate"]["V_old_real"]
    print(f"   replication CI [{agg['ci_lo_mean']:.4f}, {agg['ci_hi_mean']:.4f}] (my CI: not recomputed - bootstrap)")

print("\n=== C6: mechanism |r_fail|>|r_pass| ===")
print(f"D1: r_fail={out['D1'][2]:+.4f} r_pass={out['D1'][3]:+.4f} -> |fail|>|pass|: {abs(out['D1'][2])>abs(out['D1'][3])}")
print(f"D2: r_fail={out['D2'][2]:+.4f} r_pass={out['D2'][3]:+.4f} -> |fail|>|pass|: {abs(out['D2'][2])>abs(out['D2'][3])}")

print("\n=== C5: V_phys_I per-seed (my integral implementation) ===")
mine = []
for skey in sorted(preds["seeds"]):
    ev = [r for r in preds["seeds"][skey]["eval"] if r["domain"] == "D2"]
    tools = sorted(ev[0]["preds"].keys())
    S, C = [], []
    for rec in ev:
        for t in tools:
            S.append(v_phys_i_my(rec, t))
            C.append(rec["corr"][t])
    mine.append(pearson(np.array(S), np.array(C)))
ref = [rep["results"]["D2"]["per_seed"][f"seed{i}"]["V_phys_I"]["r"] for i in range(5)]
for i, (m, rr) in enumerate(zip(mine, ref)):
    print(f"seed{i}: mine={m:+.6f} shipped={rr:+.6f} |delta|={abs(m-rr):.3e}")
print(f"mean: mine={np.mean(mine):+.6f} ledger={lc['C5']['independent_recheck']['V_phys_I_mean_r']:+.6f}")
print(f"negative seeds mine: {sum(1 for m in mine if m<0)}/5")

# C4 V_learn cross-check vs replication only
print("\n=== C4: V_learn (cross-check vs replication.json only) ===")
print(f"D1 V_learn mean_r={rep['results']['D1']['aggregate']['V_learn']['mean_r']:+.4f} (claim +0.589)")
print(f"D2 V_learn mean_r={rep['results']['D2']['aggregate']['V_learn']['mean_r']:+.4f} (claim +0.943)")
print("(V_learn требует обучения MLP на torch/MPS — не пересчитано своей реализацией; помечено verified-at-aggregate-level)")
