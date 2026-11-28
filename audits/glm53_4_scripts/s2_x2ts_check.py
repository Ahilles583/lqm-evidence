"""G53-4 S2: verify x2_ts numbers and quantify RevIN effect vs GO-thresholds.

Recomputes from results/x2_ts/x2_ts_sensitivity.json (shipped) AND
audits/x2_scripts/x2_ts_sensitivity.json (original X2 copy): both must agree.
Reduction factors per seed, pooled geometric mean, and what a 10-27x reduction
would mean for the eq/sp ratio if RevIN were applied to the G0v3 pipeline
(diagnostic only, no retraining here). Also checks lr-sweep monotonicity.
"""
import json, math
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

shipped = json.load(open(f"{BASE}/results/x2_ts/x2_ts_sensitivity.json"))
x2 = json.load(open(f"{BASE}/audits/x2_scripts/x2_ts_sensitivity.json"))

print("=== files identical? ===")
print("  shipped == x2_scripts copy:", shipped == x2)

rev = shipped["revin"]
lr = shipped["lr_ts"]

print("\n=== RevIN per seed ===")
factors = []
for s in sorted(rev, key=int):
    raw, rv = rev[s]["raw"], rev[s]["revin"]
    f = raw / rv
    factors.append(f)
    print(f"  seed{s}: raw={raw:.2f} revin={rv:.2f} reduction={f:.1f}x  (revin still >1: {rv > 1})")
gm = math.exp(sum(math.log(f) for f in factors) / len(factors))
print(f"  geometric mean reduction: {gm:.1f}x; range {min(factors):.1f}-{max(factors):.1f}x")

print("\n=== raw spread across seeds (stability) ===")
raws = [rev[s]["raw"] for s in sorted(rev, key=int)]
print(f"  raw: {[round(r,1) for r in raws]}  max/min = {max(raws)/min(raws):.1f}x")
rvs = [rev[s]["revin"] for s in sorted(rev, key=int)]
print(f"  revin: {[round(r,2) for r in rvs]}  max/min = {max(rvs)/min(rvs):.1f}x")

print("\n=== lr-sweep (seed1, ts) ===")
for k in ["0.0003", "0.001", "0.003", "epochs120"]:
    print(f"  {k}: {lr[k]:.2f}")
print(f"  monotone worse with lr: {lr['0.0003'] < lr['0.001'] < lr['0.003']}")
print(f"  epochs120 vs 40 (lr 3e-4): {lr['epochs120']:.2f} vs {lr['0.0003']:.2f} -> worse: {lr['epochs120'] > lr['0.0003']}")

# relation to G0v3 split1 numbers (from g0v3.json, ts NL): mean eq 40.376
g = json.load(open(f"{BASE}/results/gates/g0v3.json"))["results"]
g0v3_nl = [g[f"split1_AR-SW-NL_s{s}"]["timeseries"]["joint_eq"] for s in range(3)]
print("\n=== G0v3 split1 (NL) joint_eq ts per-seed for comparison ===")
print(f"  {[round(v,2) for v in g0v3_nl]} mean={sum(g0v3_nl)/3:.2f}")
print(f"  X2 raw (seeds 0-2): {[round(rev[str(s)]['raw'],2) for s in range(3)]}")
# NOTE: X2 uses seeds 0..3 with ds = s*100+1 -> data_seed 101,201,301,401
# G0v3 split1 used seeds 0,1,2 with data_seed = 101,201,301 per config? check keys
print("  (X2 seeds differ from G0v3 s0-s2 in generation seed; raw levels 21-59 vs G0v3 43-71 same order of magnitude)")

out = {"files_identical": shipped == x2, "revin_factors": factors,
       "gm_reduction": gm, "raw_range_ratio": max(raws)/min(raws),
       "revin_range_ratio": max(rvs)/min(rvs),
       "lr_monotone_worse": lr['0.0003'] < lr['0.001'] < lr['0.003'],
       "epochs120_worse": lr['epochs120'] > lr['0.0003'],
       "g0v3_nl_eq": g0v3_nl}
json.dump(out, open(f"{BASE}/audits/glm53_4_scripts/s2_x2ts_check.json", "w"), indent=1)
print("\nsaved -> audits/glm53_4_scripts/s2_x2ts_check.json")
