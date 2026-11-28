#!/usr/bin/env python3
"""X3 audit: formal-criterion recheck (dogma 5) + power / cluster bootstrap.

1. Re-derive the G8 verdict table from p3_results.json exactly per protocol:
   - condition A: oracle_gap >= delta (0.02)
   - condition B: r_resid >= rho (0.1)
   - condition C: policy delta >= delta
   Note: the DRAFT's condition C is stated as "policy sensitivity (Delta >= delta)"
   but the PROTOCOL's pre-registered per-family criterion is a CONJUNCTION
   (Delta >= 0.02 AND r_resid >= 0.1 AND oracle Delta >= 0.02) for
   P3-CRITERION-CONFIRMED with pooled Delta < 0.02. Check which fails where.
2. Family-level cluster bootstrap for per-family deltas (3 seeds x 50 tasks):
   hierarchical resample of tasks within family, then seeds.
3. MDE analysis: what delta could be detected with 3 seeds x 50 tasks per family?
"""
import json, os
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


REPO = _LQM_ROOT
d = json.load(open(os.path.join(REPO, "results", "p3", "p3_results.json")))

fams = ["AR", "GP", "NL", "ODE", "SCM", "SW"]
DELTA, RHO = 0.02, 0.1

print("=== Formal criterion per family (from p3_results.json aggregate) ===")
print(f"{'fam':5s} {'Δ(wv=0.1)':>10s} {'≥δ?':>5s} {'r_resid':>8s} {'≥ρ?':>5s} {'oracleΔ':>8s} {'≥δ?':>5s} verdict")
any_pos = False
for f in ["pooled"] + fams:
    a = d["aggregate"][f]
    dd = a["deltas"]["wv=0.1"]["mean_delta"]
    dor = a["deltas"]["oracle"]["mean_delta"]
    rr = a["r_resid_mean"]
    cA = dor >= DELTA
    cB = rr >= RHO
    cC = dd >= DELTA
    print(f"{f:5s} {dd:+10.4f} {str(cC):>5s} {rr:8.3f} {str(cB):>5s} {dor:+8.4f} {str(cA):>5s} "
          f"{'ALL-3' if (cA and cB and cC) else 'fails:' + ('C' if not cC else '') + ('A' if not cA else '') + ('B' if not cB else '')}")

# per-seed family deltas: does ANY (seed, fam) pass?
print("\n=== per-seed check: any (seed, fam) with Δ≥0.02 ∧ r_resid≥0.1 ∧ oracleΔ≥0.02? ===")
hits = []
for s in ["seed0", "seed1", "seed2"]:
    for f in fams:
        a = d["per_seed"][s][f]
        if (a["deltas"]["wv=0.1"]["delta"] >= DELTA and a["r_resid"] >= RHO
                and a["deltas"]["oracle"]["delta"] >= DELTA):
            hits.append((s, f))
print("hits:", hits if hits else "NONE")

# seeds where a family delta is even positive and sizeable
print("\n=== per-seed per-family Δ(wv=0.1) and oracleΔ ===")
for s in ["seed0", "seed1", "seed2"]:
    row = []
    for f in fams:
        a = d["per_seed"][s][f]
        row.append(f"{f}:{a['deltas']['wv=0.1']['delta']:+.4f}/or{a['deltas']['oracle']['delta']:+.3f}")
    print(s, " ".join(row))

# === hierarchical bootstrap for family-level deltas ===
# we do not have per-task choices saved; use p3_results.json only for means.
# Instead: cluster bootstrap on the EVAL correctness arrays requires re-running
# choices; here we estimate MDE from binomial-like variability of corr in [0,1].
# Use per-seed std of family corr arms as noise scale:
print("\n=== noise scale / MDE estimate (family-level) ===")
for f in fams:
    cs = [d["per_seed"][s][f]["arms"]["0.0"]["corr"] for s in ["seed0", "seed1", "seed2"]]
    cs1 = [d["per_seed"][s][f]["arms"]["0.1"]["corr"] for s in ["seed0", "seed1", "seed2"]]
    sd_seed = np.std(np.array(cs1) - np.array(cs))
    # per-task within-seed noise: std of C over 50 tasks / sqrt(50)
    print(f"{f:4s} seed-to-seed sd(Δ)={sd_seed:.4f}; "
          f"MDE(3 seeds, 80%)~{2.8 * sd_seed / np.sqrt(3):.4f}")

print("\n=== power for pooled Δ ===")
sd_pooled = d["aggregate"]["pooled"]["deltas"]["wv=0.1"]["std_delta"]
print(f"pooled seed-to-seed sd(Δ)={sd_pooled:.5f}; MDE(3 seeds, 80%)~{2.8*sd_pooled/np.sqrt(3):.5f}")
