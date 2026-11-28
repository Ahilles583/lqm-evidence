"""G53-4 S1: statistics of the scoped GO claim (P2 ts).

From results/gates/g0v3.json per-seed ratios:
- mean-of-ratios with t-CI (n=3 seeds, df=2)
- paired t vs GO threshold 1.2 and vs 1.0 (parity with specialist)
- power analysis: what effect sizes are detectable with n=3 seeds
- NL NO-GO: per-seed spread (70.1/41.7/7.8 ts)
- comparison of joint_eq vs naive=1 (seasonal-naive-like baseline)
"""
import json, math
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
g = json.load(open(f"{BASE}/results/gates/g0v3.json"))["results"]

TCRIT = 4.303  # df=2, two-sided 0.05

def stats(vals):
    v = np.array(vals)
    n = len(v)
    m = v.mean()
    se = v.std(ddof=1) / math.sqrt(n)
    return m, se, m - TCRIT * se, m + TCRIT * se

out = {}
print("=== per-seed eq/sp ratios, ts/irr ===")
rows = {}
for mod in ["timeseries", "irregular"]:
    for split in ["split0_AR-NL-SW", "split1_AR-SW-NL", "split2_NL-SW-AR"]:
        ratios = [g[f"{split}_s{s}"][mod]["joint_eq"] / g[f"{split}_s{s}"][mod]["specialist_C"] for s in range(3)]
        rows[(mod, split)] = ratios
        m, se, lo, hi = stats(ratios)
        print(f"{mod:11s} {split}: ratios={['%.3f' % r for r in ratios]} mean={m:.4f} 95%CI[{lo:.4f},{hi:.4f}]")
        out[f"{mod}_{split}"] = {"ratios": ratios, "mean": m, "ci": [lo, hi]}

print("\n=== paired t: ratio vs 1.2 threshold (GO boundary) ===")
for mod in ["timeseries", "irregular"]:
    for split in ["split0_AR-NL-SW", "split2_NL-SW-AR"]:
        d = [r - 1.2 for r in rows[(mod, split)]]
        m, se, lo, hi = stats(d)
        t = m / se if se > 0 else float("inf")
        print(f"{mod} {split}: mean(r-1.2)={m:+.4f} t={t:.2f} CI[{lo:+.4f},{hi:+.4f}] -> {'BELOW 1.2 (GO)' if hi < 0 else 'NOT separated from 1.2'}")

print("\n=== paired t: ratio vs 1.0 (parity with specialist) ===")
for mod in ["timeseries", "irregular"]:
    for split in ["split0_AR-NL-SW", "split2_NL-SW-AR"]:
        d = [r - 1.0 for r in rows[(mod, split)]]
        m, se, lo, hi = stats(d)
        print(f"{mod} {split}: mean(r-1.0)={m:+.4f} CI[{lo:+.4f},{hi:+.4f}] -> {'joint WORSE than sp' if lo > 0 else 'parity not excluded'}")

print("\n=== eq MASE vs naive=1.0 ===")
for mod in ["timeseries", "irregular"]:
    for split, lab in [("split0_AR-NL-SW", "SW"), ("split2_NL-SW-AR", "AR")]:
        eq = [g[f"{split}_s{s}"][mod]["joint_eq"] for s in range(3)]
        m, se, lo, hi = stats(eq)
        print(f"{mod} {lab}: eq={m:.4f} CI[{lo:.4f},{hi:.4f}] -> vs naive: improvement {1-m:+.4f} ({(1-m)*100:.1f}% better), CI excludes 1: {hi < 1}")

print("\n=== power: minimal detectable effect (MDE) with n=3, alpha=0.05, power=0.8 ===")
# MDE = (t_{a/2,df} + t_{power,df}) * sd / sqrt(n); approximate with normal z 1.96+0.84
for mod in ["timeseries", "irregular"]:
    for split in ["split0_AR-NL-SW", "split2_NL-SW-AR"]:
        ratios = rows[(mod, split)]
        sd = np.std(ratios, ddof=1)
        mde = (1.96 + 0.842) * sd / math.sqrt(3)
        print(f"{mod} {split}: sd={sd:.4f} -> MDE≈{mde:.4f} in ratio units (GO margin is 1.2-1.0=0.2)")

print("\n=== NL NO-GO spread ===")
for mod in ["timeseries", "irregular"]:
    ratios = rows[(mod, "split1_AR-SW-NL")]
    print(f"{mod} NL: per-seed ratios={['%.1f' % r for r in ratios]}; max/min = {max(ratios)/min(ratios):.1f}x; geometric mean={math.exp(sum(math.log(r) for r in ratios)/3):.1f}")

json.dump(out, open(f"{BASE}/audits/glm53_4_scripts/s1_ts_stats.json", "w"), indent=1)
print("\nsaved -> audits/glm53_4_scripts/s1_ts_stats.json")
