# When Verification Does Not Pay — Verifier Predictiveness ≠ Routing Utility (in the Tested Conversion Channels)

> ICBINB-format English version derived from P3-draft.md v0.4.3 (Russian source of record); prepared 2026-11-20; **v0.4.5 (2026-11-28): W3 critics — greedy-gap t-CI disclosed (S1), W3 cost-matched and V-as-input probes cited (M4), Elkan pages verified 973–977 (M6), Related Work moved inside page budget (M1.1), 5-page body. v0.4.4 (2026-11-21): ICBINB@ICLR 2027 skeleton prep — LLM-Usage Disclosure section added (required by CFP); Reproducibility anonymized for double-blind (repo name and internal draft references removed; artifact released with camera-ready). Rendered via build_latex.py p3 in iclr2026 style, submission mode (anonymous), 5 pages, 0 errors / 0 missing chars. v0.4.3 (2026-11-20): Astra full-review wave (`deleg_e338ad8d`, `review/ASTRA-P3.md`, parent-verified) — baseline key corrected: the signed primary cost-only policy is wv = 0.0 (corr 0.4452, `p3_results.json::aggregate.pooled.arms`); 0.4454 was the wv = 0.2 arm. All V-router Δ recomputed from 0.445216 (λ = 0.05: +0.0145). Family-prior reading weakened: greedy V exceeds the trained policy by ≈ +0.023, of which the prior reproduces only ≈ +0.002; the remaining ≈ +0.021 is a difference of mean correctness between two greedy selectors, not proven instance-information value; ties disclosed (strict 0.571 / tie-aware 0.577). Lesson order: output availability → full price → gain. Verdict P3-INCONCLUSIVE unchanged.** v0.4.2 length trim (abstract condensed, number-to-source map moved to RU source of record). **v0.4.1: OpenAI Sol6.2/Astra6.2 adversarial + counter-review wave (review/SOL62-P3-adversarial.md, review/SOL62-P3-counter.md; parent-verified) — CI estimands relabeled, MDE formula corrected, learned-vs-null "within noise" removed, V-router economics restated (both costs, no dominance claim), causal "collapse"/"86% explained" softened to observations, criterion reframed as checklist.** Page-limit compliance to be checked against the official ICBINB template before submission.

## Abstract

Learned verifiers that predict the correctness of numerical solvers are widely seen as a natural signal for cost-aware routing. We test this assumption on 6 families of numerical tasks (900 eval tasks = 300 × 3 seeds) where a learned verifier reaches pooled Pearson r = +0.908 ± 0.008 and show that it does not convert into routing utility in the two channels we test: (1) verifier signal in the reward of a trained softmax policy and (2) a direct argmax(V − λ·cost) V-router. Channel 1 yields Δcorr = +0.0004, roughly 50× below the pre-registered δ = +0.02, while the oracle policy yields Δ = +0.065, so headroom exists. The best direct-channel point (λ = 0.05, chosen post hoc on eval) reaches Δ = +0.0145 over the signed wv = 0 baseline at chosen-tool cost 2.09, but scoring all candidates costs 24 vs 2.12 for the cost-only policy — higher quality at higher total cost, no Pareto dominance; the λ-scan is descriptive, not a registered test. Post-hoc diagnostics point to partial redundancy: a constant family×tool profile reproduces within-task correlation +0.802 of the verifier's +0.928 (a ratio of correlations, not explained variance); greedy argmax V exceeds the trained cost-only policy by ≈ +0.023 mean correctness (point estimate; seed-level t-CI [−0.004, +0.049] includes zero), of which the prior reproduces only ≈ +0.002 — the remaining ≈ +0.021 is a selector-mean difference, not demonstrated instance-information value at equal cost. A post-hoc cost-matched probe (V-as-input policy, same reward and splits) gains +0.011 at lower chosen cost: the informational channel is not dead — what fails is the economics of obtaining instance scores. We propose a diagnostic checklist: oracle_gap, residual_predictiveness, policy_sensitivity. Verdict: P3-INCONCLUSIVE — empirically redundant in this pool, not proven universally; the design cannot separate the learned verifier from a trivial family-prior null (Δ = +0.0019 vs +0.0004, no paired CI).

## Problem

Tool-orchestration systems increasingly rely on learned verifiers — models that predict the correctness of numerical solver outputs before ground truth is computed. The natural hypothesis: if the verifier predicts correctness well, feeding its signal into a cost-aware routing policy will improve tool selection. Prior work on verifier-based routing reports impressive verifier accuracy but does not separate *verifier predictiveness* from *routing utility* — the question of whether a predictive verifier actually improves routing decisions. That is the gap this paper addresses: we ask under which conditions verifier predictiveness translates into routing utility, and measure a case where it does not.

A task comes with candidate tools (ARIMA, GP, ODE solver, …); the policy picks one maximizing expected correctness under a compute budget. Central finding: a verifier with pooled r = +0.908 ± 0.008 brings no measurable routing utility — Δ = +0.0004 (wv = 0.1, 3 seeds) vs the pre-registered +0.02, ~50× below. Not a weak-verifier artifact: the oracle (V = correctness) attains Δ = +0.065 [0.053, 0.078] — headroom exists. Nor difficulty inflation: only 14.4% of Cov(V, C) is between-task; but most within-task correlation is reproduced by a constant family×tool profile (Reason for Failure), so "within-task" ≠ instance information — and it does not convert in the tested channels.

The design follows a pre-registered protocol (`protocols/p3_routing-protocol.md`, fixed 2026-11-17 before any runs) within a larger pre-registered audit program on verifier correlation, transfer, and routing utility (companion studies, cited anonymously in the submission artifact). The evaluation pool comprises 6 families of numerical tasks — AR(2) extrapolation, Gaussian-process regression with composite kernels, a nonlinear feature map, logistic-growth ODE extrapolation, a random nonlinear SCM function, and a switching-regime process — 100 train / 50 eval tasks per family per seed, all 6 tools executed on every task. Correctness is C = clip(1 − MASE, 0, 1), where MASE is the mean absolute scaled error (MAE divided by the in-sample naive-forecast MAE); tool costs are fixed values matching latency order (in-context linear 1, kNN 2, ridge 2, GP 6, ARIMA 5, ODE solver 8 ms). Three seeds (0/1/2) are independent task generations, not splits of one pool.

The verifier is an MLP (23→64→64→1) on (task, tool) rows: 9 task features, tool one-hot, three reference signals, 5 prediction statistics; no correctness labels as inputs (reference features coincide with two evaluated tools; their ablation costs −0.006 pooled r). Pooled r = +0.908 ± 0.008 (`g8_verifiers.json`).

## Related Work

**Cost-sensitive selection.** \citet{elkan2001cost} gives the optimal
cost-sensitive decision rule — maximize expected utility net of cost — which is
exactly the argmax(V − λ·cost) channel we test. Our negative result concerns the
*price of the inputs* to that rule: when computing V requires running every
candidate, the cost-aware rule defeats its own purpose. The rule is sound; the
accounting of what it costs to obtain its inputs is what fails here.

**Cascade and routing systems.** FrugalGPT \citep{chen2023frugalgpt} cascades
language models under a budget, using cheap quality proxies to decide when to
stop. RouteLLM \citep{ong2024routellm} routes between a strong and a weak model
from preference data. Switchcraft \citep{agarwal2026switchcraft} is the closest
work to ours: a calibrated router for agentic tool calling that optimizes
*tool-call correctness* at lower cost. In all three, the quality signal is
either binary or available cheaply at decision time, and verifier accuracy is
reported without separating it from the routing gain it produces. Our setting
differs on both counts: correctness is continuous, and the verifier's features
require every candidate's prediction, so the signal is expensive precisely
where the budget is tight. Residual predictiveness asks whether a verifier adds
anything over a cheap proxy *before* paying for it.

**Strong verifiers in other domains.** Process- and outcome-reward models
achieve high predictive accuracy in math reasoning and code, where correctness
labels exist for training. The companion inversion study (P1, cited anonymously
in the submission artifact) shows that a scalar verifier can even correlate
*negatively* with accuracy on numerical solvers. The present result is the
complementary failure mode: the verifier is *not* inverted (pooled r = +0.908),
yet its signal is largely redundant with a family-level profile and does not
convert into routing utility. Predictiveness and utility can come apart in
either direction.

**Negative results.** We follow the ICBINB tradition of reporting a
pre-registered test that did not produce the expected effect, with the design's
resolving power stated explicitly. We do not claim that learned verifiers are
useless for routing; we report a pool and two conversion channels in which they
did not pay, and a checklist that makes the failure diagnosable. We know of no
prior pre-registered negative *conversion* result for learned verifiers in
numerical tool routing.

## Solution (What We Tried)

**Conversion channel 1 — verifier signal in the reward of a trained policy.** The policy is an MLP (9 task features → 64 → 64 → 6, softmax) trained by gradient ascent to maximize E[correctness − w4·cost + wv·V], with w4 = 0.05 fixed from an earlier pre-registered usefulness gate on the same pool and wv ∈ {0, 0.05, 0.1, 0.2}; wv = 0 is the cost-only baseline and the oracle (argmax correctness at eval) an unreachable upper bound. Pooled policies train on all families' train tasks; per-family policies train on their own family; the verifier is always trained on all train rows. Thresholds were pre-registered: Δ ≥ +0.02 for significant routing utility, r_resid ≥ 0.1 for residual predictiveness after linear control of task features, oracle Δ ≥ +0.02 for existing headroom.

**Conversion channel 2 — direct V-router.** A trained softmax policy is not the only way to convert verifier signal into routing. The direct V-router picks argmax(V − λ·cost) with no training at all, scanned over λ ∈ {0.02, 0.05, 0.1, 0.2} (`x3_probes.json`, aggregate). This channel isolates the verifier signal itself from any policy-learning artifacts.

**Mechanism probes (post-hoc, marked as such; they do not change the pre-registered verdict).** An independent covariance decomposition Cov(V, C) = Cov(task means) + E[within-task cov]; a family-prior control predictor (constant per (family, tool), no instance knowledge) scored on the same eval tasks; a null-verifier probe feeding the family-prior itself as "verifier" into the routing pipeline; wv = 1.0 probes testing whether the trained policy class can use verifier signal when it dominates the reward; and an aggregate paired bootstrap (n_boot = 2000, seed 20261117) giving the design's minimum detectable effect MDE_80% = 0.0010.

## Outcome

Figure 1 contrasts the oracle headroom with the trained-policy conversion per family; Figure 2 places every policy on the quality–cost frontier.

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

*Source: `p3_results.json`, aggregate. Δcorr columns are means of per-seed point estimates; oracle Δ CIs are **means of per-seed 95% bootstrap endpoint pairs** (`ci_lo_mean`/`ci_hi_mean`, `src/p3_run_p3.py` aggregation), not a single CI for the seed-mean effect; n_boot = 2000 per seed, seed 20261117.*

The pre-registered verdict is **P3-INCONCLUSIVE**: pooled Δ < 0.02 holds, no family satisfies (Δ ≥ 0.02 AND r_resid ≥ 0.1 AND oracle Δ ≥ 0.02), and oracle Δ ≥ 0.02 everywhere rules out P3-REDUNDANCY-UNIVERSAL — no measurable utility in any family, but the pool is not proven headroom-free. All three wv values give practically zero effect (pooled +0.0002 / +0.0004 / +0.0002 for wv = 0.05 / 0.1 / 0.2; mean endpoint pairs [0, 0.0007] / [0, 0.0011] / [0, 0.0005] — lower endpoints touch 0).

**Table 2. Direct V-router: argmax(V − λ·cost), aggregate over 3 seeds.**

| λ | corr | Δ vs trained wv = 0 (0.4452) | cost (chosen-only) |
|---|------|------------------------------|--------------------|
| 0.02 | 0.4624 | +0.0172 | 2.32 |
| **0.05** | **0.4597** | **+0.0145** | **2.09** |
| 0.1 | 0.4547 | +0.0095 | 1.95 |
| 0.2 | 0.4075 | −0.0378 | 1.62 |

*Source: `x3_probes.json`, aggregate `costcorrected_freeverif`; baseline = the signed primary wv = 0.0 arm (`p3_results.json::aggregate.pooled.arms["0.0"].mean_corr` = 0.445216; the earlier 0.4454 was the wv = 0.2 arm). Δ recomputed by the parent from this key; absolute correctness values unchanged. λ chosen post hoc on eval — not an independent test.*

The best direct-channel point, λ = 0.05 (selected post hoc on eval — not an independent test), beats the trained policy on quality (0.4597 vs 0.4452) at slightly lower *chosen-tool* cost (2.09 vs 2.12) — not dominance: the verifier's features require all candidates' predictions (`src/g8_verifiers.py`), so total solver cost is 24 vs 2.12. Every scanned λ either loses on quality (λ = 0.2) or buys a sub-δ gain (+0.0145 < δ = 0.02) for ~11× total cost; δ was registered for the trained channel, and this scan is post-hoc descriptive. We claim no Pareto dominance in either direction. Check order for any routing claim: availability → full price → gain. Neither tested conversion channel shows a registered-threshold pay-off.

**Diagnostic checklist** (proposed, not a proven necessary condition): verification pays in cost-aware routing when (1) oracle_gap ≥ δ, (2) residual predictiveness ≥ ρ beyond task features, (3) the policy class converts signal into better choices. Here: (1) holds by point estimates (+0.031…+0.073) but 3/6 families (AR, ODE, SCM) have mean bootstrap lower endpoints below δ (0.0114 / 0.0160 / 0.0196); (2) passes with margin (+0.778…+0.958) yet is uninformative — a linear control cannot capture the categorical family profile, and the trivial null-verifier passes too; (3) fails (Δ ≈ 0). The checklist is exercised only on the negative side (0/6); a confirmed positive case remains undemonstrated.

## Reason for Failure

**Family-prior redundancy (observation, not a proven cause).** The post-hoc decomposition (independently recomputed; additivity residual < 1e-16) puts the between-task covariance share at 14.4% — not difficulty-inflated. Within-task r = +0.928, but a constant family×tool profile reproduces +0.802: ≈ 86% is a ratio of correlations, not explained variance. Greedy argmax V reaches 0.4684, ≈ +0.023 above the trained policy (point estimate; seed-level t-CI [−0.004, +0.049] over 3 seeds includes zero — not statistically separated), of which the prior accounts for ≈ +0.002; the remaining ≈ +0.021 is a difference of selector means, not demonstrated instance-information value at equal cost (oracle 0.510 at cost 3.33 vs baseline 2.12; gap 0.042). Two post-hoc probes (W3 critic wave, non-preregistered, `audits/w3_scripts/`) bound this reading: (i) cost-matched argmax(V − λc) vs argmax(V_prior − λc) at λ = 0.02: Δcorr = +0.017, CI [+0.003, +0.032], cost gap −0.07 — instance information is *not* redundant when free; (ii) a V-as-input policy (same reward/splits/budget): +0.011 at lower chosen cost, 3/3 seeds. What fails is the economics of obtaining the signal (scoring cost 24 vs 2.12), not its existence. Trainer nondeterminism ~0.002 (re-run guard 1.67e-03); smaller differences are not interpreted. Argmax-best agreement: 0.571 strict; 0.577 tie-aware (0.8% tied; not compared against the strictly computed prior). Most correlation is family-level; the instance-level advantage is small and unconverted.

**No conversion in the tested policy class.** The wv = 1.0 probe refutes the "cost weight suppresses signal" story: choices change, correctness does not. Caveats: (a) the policy never sees instance scores at selection — V enters only the training reward (`src/p3_run_p3.py`), so this channel cannot exploit instance signal at eval by construction; (b) the init seed co-varies with wv (`seed + int(wv*1000)`), confounding reward weight with initialization. For SCM and SW at wv = 0/0.1 the policy always picks the in-context linear tool (Δ = 0 identically). Whether an instance-aware policy class converts the +0.021 component is untested in the shipped pipeline; the post-hoc V-as-input probe above (+0.011, 3/3 seeds) is a first, non-preregistered indication that it can.

**Small oracle-gap; resolution blind zone.** The oracle gains only +0.031…+0.073 (per-seed bootstrap endpoint pairs) at cost 3.33 — not available at the working budget; for 3/6 families not separated from δ. MDE_80% = 0.0010 (δ is 20× MDE) makes "Δ ≈ 0 ≪ δ" solid for the trained-policy mean effect, but does not cover learned-vs-null: family-prior null Δ = +0.0019 vs learned +0.0004, no paired difference bootstrap (shipped CI95 half-width 0.00056 is the learned arm's own) — the design cannot separate them.

## Lessons + Reproducibility

1. **High pooled correlation is a weak screen for routing utility.** r = +0.908 coexists with Δ = +0.0004: predictiveness aggregates across tasks, routing lives within tasks. Report between/within decomposition and family-prior share first.
2. **Check what the baseline already extracts, in the right order.** Availability and full price first, then gain: the V-router needs all candidates' predictions (full cost 24), so its +0.0145 chosen-cost gain is not economically available. The cost-only policy reached 0.4452 of the oracle's 0.510 — near family-prior greedy (0.4471, cost 3.22 vs 2.12); equal means do not imply identical choices. Benchmark against the strongest verifier-free baseline at full price.
3. **Redundancy gates must match the nuisance structure.** The ρ-gate (partial correlation after *linear* control) passed (+0.778…+0.958) yet carried no instance information: linear control cannot remove a categorical family profile. Calibrate gates against a family-prior null (Δ = +0.0019 vs learned +0.0004; no paired CI — "indistinguishable" not established).
4. **Report resolving power with its scope.** MDE_80% = 0.0010 makes "trained-policy Δ ≈ 0 vs δ = 0.02" safe; it does not cover learned-vs-null (no paired bootstrap). State which comparisons the design decides.
5. **Scope negative claims to the tested channels.** Both tested conversions (verifier-in-reward softmax policy; direct argmax(V − λ·cost)) fell below δ. Bandits, cost-constrained solutions, and two-stage screening remain untested. Verdict P3-INCONCLUSIVE: redundant in this pool, not universally; the title's qualifier delimits this.

**Cost-model limitation.** Costs are nominal constants in latency order, not measured; totals assume sequential execution. Parallel scoring changes the economics.

**LLM usage.** LLMs assisted the workflow (adversarial review re-verified against shipped JSON; English writing), not the measured system. W3 probes (`audits/w3_scripts/`) are post-hoc, non-preregistered, re-run against shipped artifacts.

**Reproducibility.** `make reproduce p3_routing p3_diag` from the anonymized artifact (precomputed `g8_preds.json`, 3 seeds × 900 tasks × 6 tools). Protocol fixed before runs (δ = 0.02, ρ = 0.1; bootstrap n = 2000, seed 20261117). Verdict `p3_results.json`: `P3-INCONCLUSIVE, pooled Δ=0.0004`. Number-to-source map ships with the artifact.
