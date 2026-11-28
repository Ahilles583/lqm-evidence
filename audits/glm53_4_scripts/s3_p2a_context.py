"""G53-4 S3c: P2-A LODO design checks — data-scale and power context.

From results/p2a/preds.json: test-set sizes per dataset (15% split), number of
unique ridge values (ridge is deterministic per dataset -> seed-identical),
and the implications: n_test per dataset (77/25/36/95), 4 LODO folds, 3 seeds.
Also: rel-MSE of joint_eq vs tabular-floor (naive=1) per dataset — how far
above 1 is joint on each real dataset (0 vs 1.28-2.77).
"""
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


BASE = _LQM_ROOT
p = json.load(open(f"{BASE}/results/p2a/preds.json"))
fams = ["boston", "auto_price", "tecator", "strikes"]

print("=== test sizes and per-seed rel-MSE (joint_eq, specialist, ridge) ===")
for f in fams:
    sizes = set()
    eq, sp, rd = [], [], []
    for s in range(3):
        cfg = p[f"{f}_s{s}"]
        sizes.add(len(cfg["joint_eq"]["se"]))
        eq.append(cfg["joint_eq"]["relmse"])
        sp.append(cfg["specialist_C"]["relmse"])
        rd.append(cfg["ridge"]["relmse"])
    print(f"  {f:11s} n_test={sorted(sizes)} eq={[round(v,2) for v in eq]} sp={[round(v,3) for v in sp]} ridge={rd[0]:.3f} (identical across seeds: {len(set(rd))==1})")

print("\n=== joint_eq above naive (=1) and above ridge ===")
for f in fams:
    eq_m = np.mean([p[f"{f}_s{s}"]["joint_eq"]["relmse"] for s in range(3)])
    rd_m = np.mean([p[f"{f}_s{s}"]["ridge"]["relmse"] for s in range(3)])
    sp_m = np.mean([p[f"{f}_s{s}"]["specialist_C"]["relmse"] for s in range(3)])
    print(f"  {f:11s} eq={eq_m:.2f} (naive x{eq_m:.2f}), ridge={rd_m:.2f}, eq/ridge={eq_m/rd_m:.2f}, eq/sp={eq_m/sp_m:.1f}x")

print("\n=== fewshot arm vs joint_eq (does 16-support help on real data?) ===")
for f in fams:
    fs = np.mean([p[f"{f}_s{s}"]["joint_eq_fewshot"]["relmse"] for s in range(3)])
    eq = np.mean([p[f"{f}_s{s}"]["joint_eq"]["relmse"] for s in range(3)])
    print(f"  {f:11s} fs={fs:.2f} vs eq={eq:.2f} improvement {100*(eq-fs)/eq:.1f}%  (still >1: {fs>1})")

sizes = {f: len(p[f"{f}_s0"]["joint_eq"]["se"]) for f in fams}
out = {"sizes": sizes, "note": "ridge deterministic across seeds (same fold split); 3 seeds vary only NN training"}
json.dump(out, open(f"{BASE}/audits/glm53_4_scripts/s3_p2a_context.json", "w"), indent=1)
print("\nsaved -> audits/glm53_4_scripts/s3_p2a_context.json")
