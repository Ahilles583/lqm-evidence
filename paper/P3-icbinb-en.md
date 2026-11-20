# When Verification Does Not Pay — Verifier Predictiveness ≠ Routing Utility (in the Tested Conversion Channels)

> ICBINB-format English version (4 pp.) derived from P3-draft.md v0.4 (Russian source of record); prepared 2026-11-20; target ICBINB @ ICLR 2027 (CFP expected Nov–Dec 2026, unverified).

## Abstract

Learned verifiers that predict the correctness of numerical solvers are widely seen as a natural signal for cost-aware routing: if the verifier knows which tool is better, a routing policy fed with that signal should pick it more often. We test this assumption on a pool of 6 families of numerical tasks (G8: AR, GP, NL, ODE, SCM, SW; 900 eval tasks = 300 × 3 seeds) where a learned verifier reaches pooled Pearson r = +0.908 ± 0.008 — a level usually considered strong enough for practical use — and show that it does not convert into routing utility in the two conversion channels we test: (1) verifier signal in the reward of a trained softmax policy and (2) a direct argmax(V − λ·cost) V-router. Adding verifier signal to the cost-aware policy (wv ∈ {0.05, 0.1, 0.2}, w4 = 0.05, 3 seeds) yields Δcorr = +0.0004, roughly 50× below the pre-registered threshold δ = +0.02, while the oracle policy (V = correctness) yields Δ = +0.065, so headroom exists. The best direct-channel point (V-router, λ = 0.05) reaches Δ = +0.0143 at chosen-tool cost 2.09 — still below δ. A post-hoc decomposition explains the mechanism: within-task centered r = +0.928, but 86% of it is reproduced by a constant family×tool profile that a cost-only policy already extracts from task features; the verifier's instance component contributes only +0.021 argmax-corr, and the policy class collapses to the family profile even at wv = 1.0. We formulate a diagnostic (not formally proven) criterion: oracle_gap ≥ δ AND residual_predictiveness ≥ ρ AND policy_sensitivity. Verdict: P3-INCONCLUSIVE — redundancy is observed empirically in this pool, but no positive family exists, and the design cannot distinguish a "strong" verifier from a trivial family-prior null-verifier (Δ = +0.0018). Our negative result is scoped: it rules out neither verifier-based routing in general, nor channels not tested here.

## Problem

Tool-orchestration systems increasingly rely on learned verifiers — models that predict the correctness of numerical solver outputs before ground truth is computed. The natural hypothesis: if the verifier predicts correctness well, feeding its signal into a cost-aware routing policy will improve tool selection. Prior work on verifier-based routing reports impressive verifier accuracy but does not separate *verifier predictiveness* from *routing utility* — the question of whether a predictive verifier actually improves routing decisions. That is the gap this paper addresses: we ask under which conditions verifier predictiveness translates into routing utility, and measure a case where it does not.

Concretely, a task (e.g., forecast a time series) comes with several candidate tools (ARIMA, Gaussian process, ODE solver, etc.); the policy must pick one tool maximizing expected correctness under a compute-cost budget. Our central finding: a learned verifier with pooled r = +0.908 ± 0.008 brings no measurable routing utility — Δ = +0.0004 (pooled, wv = 0.1, 3 seeds) against the pre-registered threshold +0.02, roughly 50× below it. This is not an artifact of a weak verifier: the oracle policy (V = correctness) attains Δ = +0.065 [0.053, 0.078], confirming that headroom exists. Nor is the pooled correlation an artifact of task difficulty: an independent covariance decomposition attributes only 14.4% of Cov(V, C) to between-task variation — the signal is within-task and real, yet it does not convert.

The design follows a pre-registered protocol (`protocols/p3_routing-protocol.md`, fixed 2026-11-17 before any runs). The evaluation pool is G8: 6 families of numerical tasks — AR(2) extrapolation, Gaussian-process regression with composite kernels, a nonlinear feature map, logistic-growth ODE extrapolation, a random nonlinear SCM function, and a switching-regime process — 100 train / 50 eval tasks per family per seed, all 6 tools executed on every task. Correctness is C = clip(1 − MASE, 0, 1); tool costs are fixed values matching latency order (core_icl 1, knn 2, ridge 2, gp 6, arima 5, ode_solver 8 ms). Three seeds (0/1/2) are independent task generations, not splits of one pool.

The learned verifier is an MLP (23→64→64→1) trained on (task, tool) train rows across all families to predict correctness, with inputs of 9 task features, a tool one-hot, three reference signals, and 5 prediction statistics. It never sees correctness labels as inputs (non-circular design, with the caveat that reference features coincide with two of the evaluated tools; an ablation without reference features costs only −0.006 pooled r). Predictive power: pooled r = +0.908 ± 0.008 (`g8_verifiers.json`, aggregate V_learn).

## Solution (What We Tried)

**Conversion channel 1 — verifier signal in the reward of a trained policy.** The policy is an MLP (9 task features → 64 → 64 → 6, softmax) trained by gradient ascent to maximize E[correctness − w4·cost + wv·V], with w4 = 0.05 fixed from the earlier G8-usefulness gate and wv ∈ {0, 0.05, 0.1, 0.2}; wv = 0 is the cost-only baseline and the oracle (argmax correctness at eval) an unreachable upper bound. Pooled policies train on all families' train tasks; per-family policies train on their own family; the verifier is always trained on all train rows. Thresholds were pre-registered: Δ ≥ +0.02 for significant routing utility, r_resid ≥ 0.1 for residual predictiveness after linear control of task features, oracle Δ ≥ +0.02 for existing headroom.

**Conversion channel 2 — direct V-router.** A trained softmax policy is not the only way to convert verifier signal into routing. The direct V-router picks argmax(V − λ·cost) with no training at all, scanned over λ ∈ {0.02, 0.05, 0.1, 0.2} (`x3_probes.json`, aggregate). This channel isolates the verifier signal itself from any policy-learning artifacts.

**Mechanism probes (post-hoc, marked as such; they do not change the pre-registered verdict).** An independent covariance decomposition Cov(V, C) = Cov(task means) + E[within-task cov]; a family-prior control predictor (constant per (family, tool), no instance knowledge) scored on the same eval tasks; a null-verifier probe feeding the family-prior itself as "verifier" into the routing pipeline; wv = 1.0 probes testing whether the trained policy class can use verifier signal when it dominates the reward; and an aggregate paired bootstrap (n_boot = 2000, seed 20261117) giving the design's minimum detectable effect MDE_80% = 0.0010.

## Outcome

**Table 1. Routing utility of the learned verifier (pooled, 300 eval tasks × 3 seeds; wv = 0.1 vs wv = 0).**

| Subset | Δcorr | Oracle Δ | r_resid | r_pooled |
|--------|-------|----------|---------|----------|
| pooled | +0.0004 | +0.065 [0.053, 0.078] | +0.898 | +0.908 |
| AR | +0.0000 | +0.031 [0.011, 0.057] | +0.958 | +0.955 |
| GP | −0.0003 | +0.073 [0.053, 0.096] | +0.778 | +0.847 |
| NL | −0.0059 | +0.070 [0.050, 0.092] | +0.808 | +0.819 |
| ODE | −0.0040 | +0.045 [0.016, 0.083] | +0.918 | +0.917 |
| SCM | +0.0000 | +0.035 [0.020, 0.052] | +0.927 | +0.928 |
| SW | +0.0000 | +0.059 [0.038, 0.081] | +0.799 | +0.807 |

*Source: `p3_results.json`, aggregate; CIs are 95% bootstrap (n_boot = 2000, seed 20261117).*

The pre-registered verdict is **P3-INCONCLUSIVE**: pooled Δ < 0.02 holds, but no family satisfies (Δ ≥ 0.02 AND r_resid ≥ 0.1 AND oracle Δ ≥ 0.02) simultaneously — so P3-CRITERION-CONFIRMED does not fire — while oracle Δ ≥ 0.02 everywhere, so P3-REDUNDANCY-UNIVERSAL does not fire either. In plain terms: the verifier brings no measurable utility in any family, but the pool is not proven structurally free of headroom. All three wv values give practically zero effect (pooled means +0.0002 / +0.0004 / +0.0002 for wv = 0.05 / 0.1 / 0.2, all bootstrap CIs containing 0).

**Table 2. Direct V-router: argmax(V − λ·cost), aggregate over 3 seeds.**

| λ | corr | Δ vs trained wv = 0 (0.4454) | cost (chosen-only) |
|---|------|------------------------------|--------------------|
| 0.02 | 0.4624 | +0.0170 | 2.32 |
| **0.05** | **0.4597** | **+0.0143** | **2.09** |
| 0.1 | 0.4547 | +0.0093 | 1.95 |
| 0.2 | 0.4075 | −0.0379 | 1.62 |

*Source: `x3_probes.json`, aggregate `costcorrected_freeverif`; Δ recomputed by the parent against the shipped wv = 0 arm (`parent_g534_check.json::v_router` = +0.014334).*

The best direct-channel point, λ = 0.05, dominates the trained policy on both quality (corr 0.4597) and cost (2.09 < 2.12) — yet still falls short of the pre-registered δ = 0.02. Under honest accounting the channel loses outright: the V-router needs verifier scores for all 6 tools, i.e., execution of the whole pool (honest cost 24 vs 2.12), so it is economically dominated by the cost-only policy even at its best λ. The negative result is therefore not an artifact of a single (trained) conversion channel: both tested channels fall below the pay-off threshold.

**Diagnostic criterion.** From these results we state a diagnostic (deliberately not "formal") criterion for when verification pays off in cost-aware routing: verification converts (Δ ≥ δ) only when all three conditions hold — (1) oracle_gap ≥ δ (headroom exists), (2) residual predictiveness ≥ ρ (verifier signal beyond task features), and (3) policy sensitivity (a policy class that actually converts the signal into different, better choices). In G8: condition 1 holds by point estimates (+0.031…+0.073) but 3 of 6 families (AR, ODE, SCM) have bootstrap CI lower bounds below δ = 0.02 (0.0114 / 0.0160 / 0.0196); condition 2 holds with a large margin (+0.778…+0.958) but the ρ-gate is uninformative in this pool — a linear control cannot capture the categorical family profile, and even the trivial null-verifier passes it; condition 3 fails outright (Δ ≈ 0). The positive case of the criterion — a setting where it predicts pay-off and pay-off is confirmed — has not been demonstrated; it is validated here only on the negative side (0/6 families).

## Reason for Failure

**Family-prior dominance.** The post-hoc decomposition (independently recomputed; additivity residual < 1e-16) splits the verifier's pooled r = +0.908: between-task covariance share is only 14.4% (per-seed 15.3/13.4/14.6%), so the pooled correlation is not inflated by task difficulty. The within-task signal is strong — centered Pearson r = +0.928 (per-seed 0.919/0.930/0.935) — but **86% of it (r = +0.802) is reproduced by a constant family×tool profile** with no instance knowledge at all. The cost-only policy already extracts this profile from task features: its corr 0.445 ≈ family-prior greedy 0.447. What remains of the verifier — its instance component — contributes only +0.021 argmax-corr (0.468 vs 0.447 family-prior, against oracle 0.510, a gap of 0.042) and picks the best tool on just 57% of tasks. In short: the verifier mostly knows which tool is better *in this family*, not *on this task*.

**Policy-class collapse, not cost suppression.** The v0.2 explanation — "cost weight suppresses the verifier signal" — was refuted by the wv = 1.0 probe: with verifier signal dominating the reward, the policy's choices do change, but correctness does not improve. The trained policy class collapses to the same family profile regardless of wv. For SCM and SW at wv = 0 and wv = 0.1 the policy always picks core_icl (Δ = 0 identically) — not because cost suppresses instance signal, but because the family profile of those families is already optimal for the cost-only reward. The instance component (+0.021 argmax-corr) is too small to survive inside any cost-aware policy of this class.

**Small oracle-gap and a resolution blind zone.** Even the oracle policy gains only +0.031…+0.073: tools' correctness differs only slightly for most tasks, so the ceiling itself is low, and for 3/6 families that ceiling is not statistically separated from δ at the CI level. The design's resolving power sharpens the honest reading: MDE_80% of the aggregate paired bootstrap is 0.0010 (2.8 × std of per-task deltas; per-seed 0.0013/0.0017/0.0), so the conclusion "Δ ≈ 0 ≪ δ" is statistically solid — δ = 0.02 is 20× the MDE. But the design cannot distinguish a "strong, lost" verifier from a "weak" one: a trivial family-prior null-verifier (no verification at all) yields Δ = +0.0018, and the learned verifier's Δ = +0.0004 sits within noise of it (CI95_task half-width 0.00056). The causal chain is: verifier signal is 86% family profile → the cost-only policy already extracts it → the instance component is small (+0.021) and is not converted by the policy class → Δ ≈ 0, in the presence of real headroom that only an instance-aware channel could capture.

## Lessons + Reproducibility

### Lessons

1. **High pooled correlation is a weak screen for routing utility.** r = +0.908 coexists with Δ = +0.0004. Predictiveness statistics aggregate across tasks; routing decisions live within tasks. Report decomposition (between/within, family-prior share) before claiming a verifier is useful for selection.
2. **Check what the baseline already extracts.** The cost-only policy reached 0.445 of the oracle's 0.510 without any verifier — nearly all of the family-prior greedy baseline (0.447). Any claimed verifier gain must be measured against the strongest verifier-free baseline, not against random or single-tool baselines.
3. **Redundancy gates must match the nuisance structure.** The pre-registered ρ-gate (partial correlation after *linear* control of task features) passed with margin +0.778…+0.958 yet carried no instance information: a linear control cannot remove a categorical family profile. Gates should be calibrated against a family-prior null-verifier; in this pool that null yields Δ = +0.0018, inside noise of the learned verifier's Δ = +0.0004.
4. **Report the design's resolving power.** MDE_80% = 0.0010 makes "Δ ≈ 0 vs δ = 0.02" a safe claim, but "learned verifier ≤ null-verifier" an unsafe one. State which comparisons the design can and cannot decide.
5. **Scope negative claims to the tested conversion channels.** We tested two: verifier-in-reward of a trained softmax policy, and a direct argmax(V − λ·cost) router. Both fell below δ. Policy classes able to exploit instance signal (contextual bandits, explicit cost-constrained solutions) and two-stage designs (cheap family-prior screening, instance verification only where expected margin is high) remain untested — the latter as future work, not a demonstrated fix. The verdict P3-INCONCLUSIVE stays: empirically redundant in this pool, not proven universally.

### Reproducibility

All experiments run from the repository root of `lqm-evidence` with `make reproduce p3_routing p3_diag` (Python 3.11+, numpy, scipy, torch on MPS/CPU; no new solver runs — routing operates on precomputed correctness and cost in `g8_preds.json`, 3 seeds × (600 train + 300 eval) tasks × 6 tools, ~20 MB). Pre-registration: `protocols/p3_routing-protocol.md` (δ = 0.02, ρ = 0.1, fixed before any runs). Bootstrap: n_boot = 2000, seed 20261117, 95% percentile CIs. The verdict prints from `p3_results.json`: `Verdict: P3-INCONCLUSIVE, pooled Δ=0.0004, positive_families=[]`.

Number-to-source map (every figure in this paper was re-verified against these files):
- Table 1 (Δ, oracle Δ with CIs, r_resid, r_pooled; wv-sensitivity; verdict): `results/p3/p3_results.json` (cross-checked against `results/gates/g8_usefulness.json` for the same Δ = +0.0004 and w4 = 0.05 arm costs).
- Verifier strength r = +0.908 ± 0.008 (and V_ref +0.158, V_old_real −0.158): `results/gates/g8_verifiers.json`, aggregate.
- Table 2 (V-router λ-scan, corr/cost; honest cost 24; trained policy cost 2.12): `audits/x3_scripts/x3_probes.json`, aggregate; parent recompute Δ = +0.014334: `audits/parent_g534_check.json::v_router`.
- Oracle-gap CI lower bounds (AR 0.0114 / ODE 0.0160 / SCM 0.0196; GP 0.0526 / NL 0.0501 / SW 0.0382): `audits/parent_g534_check.json::oracle_ci_lo`, matched to `audits/glm53_4_scripts/s4_gates.json::oracle_ci_lo`.
- Family-prior share 86% (0.802/0.928), null-verifier Δ = +0.0018, trained wv = 0 corr 0.445: `audits/parent_g534_check.json` (`family_prior`, `share`), consistent with `results/p3/parent_cov_decomposition.json` and `audits/x3_scripts/x3_family_prior.json`; prior_share 0.8646 and weak_verifier_delta 0.00193: `audits/glm53_4_scripts/s4_gates.json`.
- Covariance decomposition (between-task share 14.4%, within-task r = +0.928, per-seed values): `results/p3/parent_cov_decomposition.json`.
- wv = 1.0 probe (choices change, corr does not improve; overlap 0.972): `audits/x3_scripts/x3_probes.json::aggregate.wv_probes`; policy-training side: `audits/x3_scripts/x3_policy_diag.json`.
- MDE_80% = 0.0010 (2.8 × std of per-task deltas; per-seed 0.0013/0.0017/0.0), CI95_task 0.00056: `audits/x3_scripts/x3_probes.json::aggregate.bootstrap`, formula in `audits/x3_scripts/x3_probes.py` (`boot["MDE_80pct"]`).
- argmax-V corr 0.468, oracle 0.510, frac-best 0.571: `results/p3/diagnostic_within_task.json`, aggregate.

This English version is a derived rendering; the Russian `paper/P3-draft.md` v0.4 (with its revision audit trail) is the source of record. The title's scope qualifier — "(in the Tested Conversion Channels)" — is inherited from v0.4 and delimitates the claim.
