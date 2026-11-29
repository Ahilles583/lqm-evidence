"""Correct the baseline arm in audits/parent_g534_check.json.

Defect: the parent recheck stored `family_prior.trained_wv0_corr` =
0.4453957974910736, which is `p3_results.json aggregate.pooled.arms["0.2"]`,
not the signed primary wv=0 arm (0.4452160795529683). Two derived deltas
(`null_verifier_delta`, `v_router.delta_vs_wv0`) were therefore computed
against the wrong baseline.

The child recomputation (audits/glm53_4_scripts/s4_gates.py:77) reads
`arms["0.0"]` correctly and its `weak_verifier_delta` = 0.0019320380911482249
already matches the corrected value. The papers cite the corrected numbers
(+0.014514, +0.0019); this brings the shipped parent artifact into agreement.

No verdict changes: both deltas remain far below delta = 0.02.
Recomputes from shipped sources only; asserts before writing.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P3 = json.loads((ROOT / "results/p3/p3_results.json").read_text())
X3 = json.loads((ROOT / "audits/x3_scripts/x3_probes.json").read_text())
S4 = json.loads((ROOT / "audits/glm53_4_scripts/s4_gates.json").read_text())
FP = ROOT / "audits/parent_x3_family_prior_check.json"
prior = json.loads(FP.read_text())

arms = P3["aggregate"]["pooled"]["arms"]
wv0 = arms["0.0"]["mean_corr"]
wv2 = arms["0.2"]["mean_corr"]

agg = prior["aggregate"] if "aggregate" in prior else prior
greedy_prior = agg["greedy_prior"] if "greedy_prior" in agg else agg["agg"]["greedy_prior"]

lam05 = X3["aggregate"]["v_router"]["costcorrected_freeverif"]["lam=0.05"]["corr"]

new_null = greedy_prior - wv0
new_vr = lam05 - wv0

# the child recomputation must agree with the corrected parent value
assert abs(new_null - S4["weak_verifier_delta"]) < 1e-12, "child/parent mismatch"
assert abs(wv0 - 0.4452160795529683) < 1e-12
assert abs(wv2 - 0.4453957974910736) < 1e-12

p = ROOT / "audits/parent_g534_check.json"
d = json.loads(p.read_text())
old_null = d["family_prior"]["null_verifier_delta"]
old_vr = d["v_router"]["delta_vs_wv0"]
assert abs(d["family_prior"]["trained_wv0_corr"] - wv2) < 1e-12, \
    "expected the mislabeled arm 0.2 value; artifact changed, re-inspect"

d["family_prior"]["trained_wv0_corr"] = wv0
d["family_prior"]["null_verifier_delta"] = new_null
d["v_router"]["delta_vs_wv0"] = new_vr
d["baseline_correction"] = {
    "issue": "trained_wv0_corr held arms['0.2'] instead of the signed primary arms['0.0']",
    "wrong_baseline": wv2,
    "correct_baseline": wv0,
    "source": "results/p3/p3_results.json::aggregate.pooled.arms['0.0'].mean_corr",
    "null_verifier_delta_old": old_null,
    "null_verifier_delta_new": new_null,
    "v_router_delta_old": old_vr,
    "v_router_delta_new": new_vr,
    "agrees_with_child": "audits/glm53_4_scripts/s4_gates.json::weak_verifier_delta",
    "verdict_impact": "none: both deltas remain << delta = 0.02",
}
p.write_text(json.dumps(d, indent=1) + "\n")
print(f"null_verifier_delta {old_null:.6f} -> {new_null:.6f}")
print(f"v_router delta      {old_vr:.6f} -> {new_vr:.6f}")
print("baseline            ", wv2, "->", wv0)
print("child agreement OK; verdict unchanged (both << 0.02)")