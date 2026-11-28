#!/usr/bin/env python
"""G53-5 §3: C5 three-way V_phys_I check (ledger vs replication.json vs
parent_x1_vphys_check.json), tolerance 1e-12; plus C4/C2/C3/C6/C9/C10/C11/C12
independent rechecks from raw JSON where feasible read-only."""
import json, math, os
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
ledger = json.load(open(f"{REPO}/results/p1/claim_ledger.json"))
repl = json.load(open(f"{REPO}/results/p1/replication.json"))
vpc = json.load(open(f"{REPO}/audits/parent_x1_vphys_check.json"))
TOL = 1e-12

def close(a, b, tol=TOL):
    return abs(a - b) < tol, abs(a - b)

# --- C5: V_phys_I mean over seeds, three sources ---
led5 = ledger["claims"][4]["independent_recheck"]
agg_I = repl["results"]["D2"]["aggregate"]["V_phys_I"]
par_I = vpc["D2_vphys"]["agg"]["vpI_vs_corr"]

src = {
    "ledger V_phys_I_mean_r": led5["V_phys_I_mean_r"],
    "replication V_phys_I.mean_r": agg_I["mean_r"],
    "parent_x1 vpI_vs_corr.mean": par_I["mean"],
    "verdict.V_phys_I_mean_r": repl["verdict"]["D2"]["V_phys_I_mean_r"],
}
vals = list(src.values())
max_spread = max(vals) - min(vals)
print("C5 V_phys_I sources:")
for k, v in src.items():
    print(f"  {k}: {v!r}")
print(f"  max spread = {max_spread:.3e}  (tol {TOL:.0e}) -> {'MATCH' if max_spread < TOL else 'MISMATCH'}")

# per-seed V_phys_I: replication vs parent
per_repl = [repl["results"]["D2"]["per_seed"][f"seed{i}"]["V_phys_I"]["r"] for i in range(5)]
per_par = [s["vpI_vs_corr"] for s in vpc["D2_vphys"]["per_seed"]]
dmax = max(abs(a - b) for a, b in zip(per_repl, per_par))
print(f"per-seed V_phys_I replication vs parent: max|delta| = {dmax:.3e} -> {'MATCH' if dmax < TOL else 'MISMATCH'}")
print(f"  replication per-seed: {[round(x,6) for x in per_repl]}")
print(f"  parent     per-seed: {[round(x,6) for x in per_par]}")

# legacy guard: bit-in-bit. reproduce.log says max|delta r|=0.0; legacy V_phys arm in
# replication.json is V_phys (coded H). Compare per-seed V_phys vs parent vpH_vs_corr.
per_H = [repl["results"]["D2"]["per_seed"][f"seed{i}"]["V_phys"]["r"] for i in range(5)]
per_pH = [s["vpH_vs_corr"] for s in vpc["D2_vphys"]["per_seed"]]
dH = max(abs(a - b) for a, b in zip(per_H, per_pH))
print(f"legacy V_phys(coded H) replication vs parent vpH_vs_corr: max|delta| = {dH:.3e} (bit-in-bit expected 0.0)")
print(f"  guard in replication.json: {repl['legacy_arm_guard']}")

# negative seeds
neg = sum(1 for x in per_repl if x < 0)
print(f"negative V_phys_I seeds: {neg}/5 (ledger says 3/5)")

# --- C4: V_learn means ---
v4 = ledger["claims"][3]["value"]
print(f"\nC4 V_learn: ledger value string = '{v4}'")
print(f"  replication D1 V_learn mean_r = {repl['results']['D1']['aggregate']['V_learn']['mean_r']:.4f}")
print(f"  replication D2 V_learn mean_r = {repl['results']['D2']['aggregate']['V_learn']['mean_r']:.4f}")

# --- C2/C3: means & CI ---
for dom, cid in (("D1", "C2"), ("D2", "C3")):
    agg = repl["results"][dom]["aggregate"]["V_old_real"]
    rk = ledger["claims"][1 if dom == "D1" else 2]["independent_recheck"]["recomputed"]
    ok_m, dm = close(agg["mean_r"], rk["mean_r"])
    print(f"\n{cid} {dom} V_old_real mean_r replication={agg['mean_r']!r} ledger_recomputed={rk['mean_r']!r} d={dm:.3e}")
    print(f"   std {agg['std_r']:.6f}; CI [{agg['ci_lo_mean']:.4f}, {agg['ci_hi_mean']:.4f}]")

# --- C6 ---
agg1 = repl["results"]["D1"]["aggregate"]["V_old_real"]
agg2 = repl["results"]["D2"]["aggregate"]["V_old_real"]
print(f"\nC6 r_fail/r_pass D1 = {agg1['mean_r_fail']:.3f}/{agg1['mean_r_pass']:.3f}; D2 = {agg2['mean_r_fail']:.3f}/{agg2['mean_r_pass']:.3f}")

# --- C9/C10/C11/C12 verdict fields vs ledger ---
checks = {
    "C9": (json.load(open(f"{REPO}/results/x7/x7_results.json")), "verdict"),
    "C10": (json.load(open(f"{REPO}/results/x10/x10_results.json")), "verdict"),
    "C11": (json.load(open(f"{REPO}/results/x8/x8_results.json")), "verdict"),
    "C12": (json.load(open(f"{REPO}/results/p2a/p2a_results.json")), "verdict"),
}
for cid, (data, vk) in checks.items():
    keys = [k for k in data if "verdict" in k.lower()]
    print(f"\n{cid} results.json verdict-ish keys: {keys}")
    for k in keys[:3]:
        print(f"   {k} = {data[k]}")
