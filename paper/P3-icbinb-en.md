# When Verification Does Not Pay — Verifier Predictiveness ≠ Routing Utility (in the Tested Conversion Channels)

> ICBINB-format English version derived from P3-draft.md (Russian source of record). **v0.4.20 (2026-12-25): B04 — model names removed from submission prose (double-blind); critic attributions kept in the evidence repository; verdict unchanged. Prior: v0.4.19 (2026-12-21): B02 — S2/FRED exclusion extended to the git history (raw paths purged from every commit; aggregate S2 blocks stripped from historical blobs, `tools/s2_strip.py`; fresh public clone rechecks 58 OK / posthoc 40 OK natively, local 77/48 retained). Prior: v0.4.18 (2026-12-19): B03 — S2 excluded from the public delivery (FRED Terms §II; NOT_SHIPPED descriptor; shipped recheck 58 OK). Prior: v0.4.17 (2026-12-18): DEEP-VERIFY batch I stage 2 — gate stated with L>0 against both controls (m02); fold-bias direction retracted (A4/M01); 'adds nothing' softened to 'no gain demonstrated'; FRED §II MLP+ridge disclosure (B03); bootstrap-fix post-join timing (M02). Verdict unchanged. v0.4.6 (2026-11-29): compression rollback — Related Work restored into the body; wv-sensitivity table, decomposition tables and the archived M4-cascade replay restored from the RU source; verified natbib bibliography (4 entries, all machine-verified against arXiv API / IJCAI proceedings); null-verifier delta corrected to +0.0019 (shipped-artifact baseline fix: parent_g534_check.json had used the wv=0.2 arm as the wv=0 baseline; authority = p3_results.json aggregate.pooled.arms["0.0"]). Built with iclr2026 style, submission mode (anonymous): 9 pages total — body pp. 1–8 plus the Reproducibility paragraph at the top of p. 9 (References start on p. 9); ICBINB counts ≤8 pages EXCLUDING references — the Reproducibility spill to p. 9 is disclosed, body prose otherwise ends on p. 8); ethics statement added; 0 errors, 0 missing characters, 0 undefined citations.** **v0.4.7 (2026-11-30): ARCH external-architecture wave — P3 Lessons item 3 weakened ("carried no instance information" → "no additional routing gain over the family-prior null was demonstrated"); abstract within-task sentence de-categoricalized; Ethics statement corrected (routing pool = synthetic generator tasks, not public benchmark series; §Limitations cross-reference replaced by the named Lessons item); verdict codes unchanged (parent-verified `planning/ARCH-arbitration.md`).** **v0.4.8 (2026-11-30): ARCH-CLOSE red-team — abstract verdict sentence re-scoped to the two tested channels (registered reward channel below threshold; direct selector no Pareto dominance under the adopted cost model), "empirically redundant in this pool" removed from abstract and Lessons item 5; Lessons item 3 scoped to the reward comparison with the post-hoc V-as-input +0.011 probe noted; "what fails is the economics" scoped to the adopted nominal sequential cost model (abstract + Reason for Failure); verdict codes unchanged (review/ARCH-CLOSE-redteam-final.md, parent-verified).** Prior history: v0.4.5 W3 critics (greedy-gap t-CI, cost-matched and V-as-input probes, Elkan pages 973–977); v0.4.4 ICBINB@ICLR 2027 skeleton (LLM-Usage Disclosure, double-blind reproducibility); v0.4.3 Astra full-review wave (baseline key corrected to wv=0.0, family-prior reading weakened, ties disclosed); v0.4.2 length trim; v0.4.1 Sol/Astra adversarial + counter-review (CI estimands relabeled, MDE formula corrected, V-router economics restated, criterion reframed as checklist). v0.4.16 (2026-12-18): verification-critic batch H (deleg_e49a6ef3) — M2 changelog Δ_placebo range corrected to 1.2–2.2×; N1 page-count disclosure updated (9 pages: body pp. 1–8 + Reproducibility top of p. 9, References p. 9); M3 licence texts: S2 per-task derived statistics ship as derived statistics (FRED-derived), Binance carve-out scoped to S1. Prior: v0.4.15 (2026-12-18): residual recheck-critic sweep (deleg_53bd7977 late delivery): N4 ratio split (Δ_placebo 1.2–2.2× / Δ_X 1.2–2.3×), N5 CI-upper clause propagated to P3/p3-insert/replication, N6 band fixed in replication, N7 stale audit twin removed from p2/p3 zips, N8 ledger versions synced, licenses N2/N3 NC README pattern + S2 cache exclusion, licenses N4 S2 FRED-derived caches untracked from git (kept locally, regenerable). Prior: v0.4.14 recheck-critic batch — recheck reproducibility claim corrected (requires local NC raw, not 'regenerable from NC raw deposit'); FRED §II use-prohibition disclosed. v0.4.13 (2026-12-18): integration-critic I1 BLOCKER corrected — the post-hoc "XV−placebo" contrast was algebraically placebo−X (XV cancels); audit renamed `parent_r1_placebo_minus_x`, the "no detected specificity over placebo" wording is WITHDRAWN. The true XV−placebo = pre-registered Δ_placebo, statistically positive on S1/S3/S4 (L>0) but 1.2–2.2× below Δ_min; verdict INCONCLUSIVE unchanged. CI caption corrected to single seed-pooled interval (I2). v0.4.11 (2026-12-18): second statistician batch disclosures added to the R1 paragraph: blindness hygiene (procedural, audit-verified no influence), S2 weighting fragility (task-weighted −0.0007). v0.4.10 (2026-12-18): critic-review fixes (integration critic batch) integrated: fold-deviation disclosure, absolute-level context, seed-pooled CI wording; v0.4.9: R1 real-domain replication added (Table 6 + paragraph before Lessons): pre-registered external replication of the A-channel on S1 crypto / S2 macro / S3 energy / S4 onchain — INCONCLUSIVE all strata; gain shows no detected specificity over a permuted-verifier placebo at the achieved resolution (v0.4.10 wording, WITHDRAWN in v0.4.13 — see I1 correction); synthetic A PASS contrast reported as-is; thresholds unchanged, eval opened once, recheck 77 OK. Numbers from shipped `results/r1/r1_result.json` and `ab_run/a_result.json`.

## Abstract

Learned verifiers that predict the correctness of numerical solvers are widely seen as a natural signal for cost-aware routing. We test this assumption on 6 families of numerical tasks (900 eval tasks = 300 × 3 seeds) where a learned verifier reaches pooled Pearson r = +0.908 ± 0.008 and show that it does not convert into routing utility in the two channels we test: (1) verifier signal in the reward of a trained softmax policy and (2) a direct argmax(V − λ·cost) V-router. Channel 1 yields Δcorr = +0.0004, roughly 50× below the pre-registered δ = +0.02, while the oracle policy yields Δ = +0.065, so headroom exists. The best direct-channel point (λ = 0.05, chosen post hoc on eval) reaches Δ = +0.0145 over the signed wv = 0 baseline at chosen-tool cost 2.09, but scoring all candidates costs 24 vs 2.12 for the cost-only policy — higher quality at higher total cost, no Pareto dominance; the λ-scan is descriptive, not a registered test. Post-hoc diagnostics point to partial redundancy: a constant family×tool profile reproduces within-task correlation +0.802 of the verifier's +0.928 (a ratio of correlations, not explained variance); greedy argmax V exceeds the trained cost-only policy by ≈ +0.023 mean correctness (point estimate; seed-level t-CI [−0.004, +0.049] includes zero), of which the prior reproduces only ≈ +0.002 — the remaining ≈ +0.021 is a selector-mean difference, not demonstrated instance-information value at equal cost. A post-hoc cost-matched probe (V-as-input policy, same reward and splits) gains +0.011 at lower chosen cost: the informational channel is not dead — under the adopted nominal sequential cost model, what fails is the economics of obtaining instance scores. We propose a diagnostic checklist: oracle_gap, residual_predictiveness, policy_sensitivity. Verdict: P3-INCONCLUSIVE — the registered reward channel did not reach the pre-registered threshold in this pool, and the direct selector showed no Pareto dominance under the adopted cost model; redundancy is not proven universally (a post-hoc free-score probe improves correctness over the family prior). The design cannot separate the learned verifier from a trivial family-prior null in the reward comparison (Δ = +0.0019 vs +0.0004, no paired CI).

## Problem

Tool-orchestration systems increasingly rely on learned verifiers — models that predict the correctness of numerical solver outputs before ground truth is computed. The natural hypothesis: if the verifier predicts correctness well, feeding its signal into a cost-aware routing policy will improve tool selection. Prior work on verifier-based routing reports impressive verifier accuracy but does not separate *verifier predictiveness* from *routing utility* — the question of whether a predictive verifier actually improves routing decisions. That is the gap this paper addresses: we ask under which conditions verifier predictiveness translates into routing utility, and measure a case where it does not.

A task comes with candidate tools (ARIMA, GP, ODE solver, …); the policy picks one maximizing expected correctness under a compute budget. Central finding: a verifier with pooled r = +0.908 ± 0.008 brings no measurable routing utility — Δ = +0.0004 (wv = 0.1, 3 seeds) vs the pre-registered +0.02, ~50× below. Not a weak-verifier artifact: the oracle (V = correctness) attains Δ = +0.065 [0.053, 0.078] — headroom exists. Nor difficulty inflation: only 14.4% of Cov(V, C) is between-task; but most within-task correlation is reproduced by a constant family×tool profile (Reason for Failure), so "within-task" correlation is largely a family profile, not demonstrated instance information — and it does not convert in the tested channels.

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

**Table 2. Sensitivity to the verifier reward weight (pooled, mean over 3 seeds).**

| wv | mean Δ | std Δ | mean per-seed bootstrap endpoints |
|----|--------|-------|-----------------------------------|
| 0.05 | +0.0002 | 0.0003 | [0.0, 0.0007] |
| 0.1 | +0.0004 | 0.0003 | [0.0, 0.0011] |
| 0.2 | +0.0002 | 0.0003 | [0.0, 0.0005] |

*Source: `p3_results.json`, `aggregate.pooled.deltas`. The interval column averages per-seed 95% task-bootstrap endpoints (`ci_lo_mean`/`ci_hi_mean`), not a single CI for the seed-mean effect.*

Lower endpoints touch zero at every weight: raising the verifier's reward weight does not change the picture. One design caveat bounds the comparison between wv points: each policy is trained with an initialization shift `seed + int(wv*1000)` (`src/p3_run_p3.py`), so initialization co-varies with the reward weight and these are not common-random-number comparisons on a fixed initialization. At effects this close to zero the verdict is unaffected, but differences *between* wv points should not be read as weight effects.

**Table 3. Direct V-router: argmax(V − λ·cost), aggregate over 3 seeds.**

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

**Family-prior redundancy (observation, not a proven cause).** The post-hoc decomposition (independently recomputed; additivity residual < 1e-16) puts the between-task covariance share at 14.4% — not difficulty-inflated. Within-task r = +0.928, but a constant family×tool profile reproduces +0.802: ≈ 86% is a ratio of correlations, not explained variance. Greedy argmax V reaches 0.4684, ≈ +0.023 above the trained policy (point estimate; seed-level t-CI [−0.004, +0.049] over 3 seeds includes zero — not statistically separated), of which the prior accounts for ≈ +0.002; the remaining ≈ +0.021 is a difference of selector means, not demonstrated instance-information value at equal cost (oracle 0.510 at cost 3.33 vs baseline 2.12; gap 0.042). Two post-hoc probes (W3 critic wave, non-preregistered, `audits/w3_scripts/`) bound this reading: (i) cost-matched argmax(V − λc) vs argmax(V_prior − λc) at λ = 0.02: Δcorr = +0.017, CI [+0.003, +0.032], cost gap −0.07 — instance information is *not* redundant when free; (ii) a V-as-input policy (same reward/splits/budget): +0.011 at lower chosen cost, 3/3 seeds. What fails is the economics of obtaining the signal (scoring cost 24 vs 2.12) under the adopted nominal sequential cost model, not its existence. Trainer nondeterminism ~0.002 (re-run guard 1.67e-03); smaller differences are not interpreted. Argmax-best agreement: 0.571 strict; 0.577 tie-aware (0.8% tied; not compared against the strictly computed prior). Most correlation is family-level; the instance-level advantage is small and unconverted.

**Table 4. Post-hoc decomposition of the pooled correlation (mean over 3 seeds).**

| Metric | Value |
|--------|-------|
| within-task Spearman ρ (mean ± std) | +0.719 ± 0.367 |
| between-task r (mean V vs mean C) | +0.810 |
| greedy argmax V corr | 0.468 |
| oracle corr | 0.510 |
| fraction of tasks where argmax V is best | 0.571 strict / 0.577 tie-aware |

*Source: `diagnostic_within_task.json`, aggregate. Ties occur in 0.8% of tasks (`audits/parent_p3_ties_check.json`); the strict count uses the first argmax index of C.*

The covariance decomposition (independent recomputation, `results/p3/parent_cov_decomposition.json`; additivity residual < 1e-16) splits Cov(V, C) into a between-task term and the expected within-task covariance. The between-task share of covariance is only 14.4% (per seed: 15.3 / 13.4 / 14.6%), so the high pooled r is not a task-difficulty artifact. Within-task centered Pearson r = +0.928 (per seed: 0.919 / 0.930 / 0.935); Spearman ρ is lower because ranks span only six tools on noisy tasks, but the sign and ordering survive.

**Table 5. What a verifier-free control reproduces (same eval tasks).**

| Predictor | r within (centered) | greedy argmax corr | frac best | oracle |
|-----------|--------------------|--------------------|-----------|--------|
| family-prior (constant per family×tool) | **+0.802** | **0.447** | 0.512 | 0.510 |
| V_learn (MLP, 23 features) | +0.928 | 0.468 | 0.571 | 0.510 |
| trained policy, wv = 0 | — | 0.4452 | — | 0.510 |

*Sources: `audits/parent_x3_family_prior_check.json`, `audits/parent_g534_check.json`, `p3_results.json`. The family-prior uses train-mean correctness per (family, tool) and no instance features.*

**No conversion in the tested policy class.** The wv = 1.0 probe refutes the "cost weight suppresses signal" story: choices change, correctness does not. Caveats: (a) the policy never sees instance scores at selection — V enters only the training reward (`src/p3_run_p3.py`), so this channel cannot exploit instance signal at eval by construction; (b) the init seed co-varies with wv (`seed + int(wv*1000)`), confounding reward weight with initialization. For SCM and SW at wv = 0/0.1 the policy always picks the in-context linear tool (Δ = 0 identically). Whether an instance-aware policy class converts the +0.021 component is untested in the shipped pipeline; the post-hoc V-as-input probe above (+0.011, 3/3 seeds) is a first, non-preregistered indication that it can.

**A budgeted-purchase variant fails for a different reason: pre-buy leakage.** An archived probe-then-escalate cascade (`protocols/m4-cascade-protocol.md`, `results/expansion/m4_results.json`, 3 seeds × 150 held-out tasks) gives mean correctness 0.3095 (V) / 0.3081 (VF) / 0.2601 (probe); V − VF = +0.0014 [−0.0063, +0.0087], V − probe = +0.0494 [+0.0356, +0.0645], at costs 1.0 / 1.4617 / 1.4994 — higher quality at higher spend, not dominance. But before `select` runs, the feature builder reads every candidate's stored prediction (`src/g8_verifiers.py::v_ref_score`), so outputs of *unpaid* candidates enter the head's input (paying for all would cost 24 against a 3.12 action cap). The +0.0014 contrast is an offline ablation with privileged features, not the effect of legally buying a verifier; the bias sign vs a legal feature set is unidentified. Reported as an archived replay (M4-REDUNDANT); budgeted interpretation deferred to a rerun with physically hidden unpaid outputs. The VF arm still builds reference predictions/residuals ("without V slots", not "without verifier-like information"); the action cap differs from the main experiment's mean cost, so correctness scales are not directly comparable.

**Small oracle-gap; resolution blind zone.** The oracle gains only +0.031…+0.073 (per-seed bootstrap endpoint pairs) at cost 3.33 — not available at the working budget; for 3/6 families not separated from δ. MDE_80% = 0.0010 (δ is 20× MDE) makes "Δ ≈ 0 ≪ δ" solid for the trained-policy mean effect, but does not cover learned-vs-null: family-prior null Δ = +0.0019 vs learned +0.0004, no paired difference bootstrap (shipped CI95 half-width 0.00056 is the learned arm's own) — the design cannot separate them.

**Real-domain replication (R1, pre-registered; eval opened once).** The A-channel contrast was replicated on four real strata (`protocols/R1-protocol.md`, sha256 `5718ffd3…de5c`): S1 crypto hourly (primary, 252 weekly eval clusters, truncated to 2026-10-31 — the 2026-11 archive was unpublished), S2 macro daily (57 monthly clusters, underpowered at the dev-only gate), S3 energy hourly (105 weekly), S4 onchain daily (57 monthly). Same estimand/gate as the synthetic A/B: cluster-balanced paired differences, cluster bootstrap n = 10000, one-sided Bonferroni; PASS requires Δ ≥ 0.010 AND lower bound L > 0 against BOTH X (no verifier) and placebo (V permuted within calendar month of target). Choices frozen before OPEN-EVAL; recheck from frozen choices: 77 ALL OK locally (58 OK in the S2-stripped public archive — S2 NOT SHIPPED, B03; B02, 2026-12-21, extends the exclusion to the git history — raw S2/FRED paths purged from every commit, S2 blocks stripped from historical blobs via `tools/s2_strip.py`, so a fresh public clone rechecks 58 OK / posthoc 40 OK natively).

**Table 6. R1 main (source: `results/r1/r1_result.json`; CIs = single seed-pooled cluster-bootstrap intervals — seeds pooled within each cluster, not resampled, conditional on seeds 0/1/2 — not a mean of per-seed endpoint pairs).**

| Stratum | Clusters | Δ vs X [CI] | Δ vs placebo [CI] | Verdict |
|---|---|---|---|---|
| S1 | 252 | +0.0044 [+0.0020, +0.0067] | +0.0046 [+0.0023, +0.0069] | INCONCLUSIVE |
| S2 (NOT SHIPPED, B03) | 57 | -0.0060 [-0.0229, +0.0071] | -0.0038 [-0.0127, +0.0045] | INCONCLUSIVE |
| S3 | 105 | +0.0084 [+0.0056, +0.0118] | +0.0083 [+0.0055, +0.0116] | INCONCLUSIVE |
| S4 | 57 | +0.0070 [+0.0035, +0.0106] | +0.0071 [+0.0035, +0.0108] | INCONCLUSIVE |

No stratum passed the gate. On S1/S3/S4 the effect is statistically positive but 1.2–2.3× below Δ_min (point estimates; on S3/S4 the CI upper endpoints exceed Δ_min, so a threshold-level effect is not excluded — hence INCONCLUSIVE, not a negative). The pre-registered XV−placebo contrast (Δ_placebo = corr(XV) − corr(placebo)) is statistically positive on S1/S3/S4 (lower Bonferroni bounds +0.00228/+0.00548/+0.00354 > 0) yet still below Δ_min — **a small, placebo-specific gain that is detectable but sub-threshold**, not "indistinguishable from placebo". What contains zero on every stratum is the placebo arm's gain over no-verifier: a post-hoc descriptive **placebo-arm-minus-X** contrast (`audits/parent_r1_placebo_minus_x.json`; = d_X − d_placebo, XV cancels; S1 −0.00026 [−0.00078, +0.00027]; S3 +0.00010; S4 −0.00014; S2 −0.00227; half-width ≈ 0.0005–0.001 on S1/S3/S4, 0.0088 on S2). (Correction, integration critic I1: an earlier audit mislabelled this contrast "XV−placebo"; it is placebo−X.) Mechanically, placebo picks the same tool as X on 81–99% of tasks and as XV on 52–75%, so Δ_placebo ≈ Δ_X is partly structural. Disclosed limitations (adversarial review): the OOF folds use calendar month number mod 5 rather than the protocol's month index mod 5 — not strictly temporal blocks, biasing V_oof optimistic; the direction of the eval bias is NOT established (the validating fold is excluded entirely, `tr = folds_rows != f`; magnitude unknown; rerun forbidden by the single-open rule — DEEP-VERIFY A4/M01); absolute levels differ by stratum — on S1/S2 all heads fall below the best fixed tool (naive), on S3/S4 XV exceeds it (`audits/parent_r1_absolute_levels.json`); the task builder attaches target queries for all splits (the "no outcomes" docstring is inaccurate) while labels are built train-only — an audit rebuilds eval features without the query bit-identically, so blindness was procedural, not structural (`audits/parent_r1_blindness_hygiene.json`); S2's (NOT SHIPPED in the public delivery, B03 — historical descriptor) negative cluster-balanced delta is fragile to weighting (task-weighted −0.0007; micro-clusters of 1–15 tasks) and underpowered (descriptor, not evidence against). The synthetic A-channel passed the same gate (Δ_X = +0.0149 [+0.0100, +0.0202], A PASS; `ab_run/a_result.json`); the real replication did not confirm it. Thresholds were not revised; the divergence is reported as-is and sharpens the central claim: on real domains the learned verifier's marginal gain over a permuted-verifier placebo is statistically detectable on S1/S3/S4 but sub-threshold (Δ_placebo 1.2–2.2× below Δ_min; Δ_X 1.2–2.3×), while no gain of the permuted verifier over no-verifier was demonstrated (post-hoc placebo−X CIs contain zero — absence of a detected effect, not proof of exact zero). Caveats: same clip(1−MASE) metric, different tool pools/horizons/task structure (descriptive contrast, not a quantitative effect-size comparison); strata bootstrapped separately; deviations logged in `audits/r1_scripts/deviations.log` (all pre-outcome except the bootstrap-join fix D:43, applied after the eval join but before the verdict D:44 — disclosed post-hoc timing, DEEP-VERIFY M02); raw data ships separately under NC terms (Binance CC BY-NC-SA 4.0, CoinMetrics CC BY-NC 4.0); FRED Terms §II prohibit ML-training use of FRED content (incl. non-commercial); the S2 stratum trains MLP and ridge heads on FRED series, a disclosed upstream-terms conflict — S2 is an underpowered descriptor only and is NOT SHIPPED in the public delivery (B03, user decision 2026-12-19 — exclusion, not disclosure alone); no FRED raw data is redistributed; VIXCLS is © CBOE "Citation required" (attribution, not pre-approval); a permissive macro source is required for future replication. Report: `review/R1-main-results.md`; `run_r1.py` + `recheck.py` (77 OK); API spend $0.

## Lessons + Reproducibility

1. **High pooled correlation is a weak screen for routing utility.** r = +0.908 coexists with Δ = +0.0004: predictiveness aggregates across tasks, routing lives within tasks. Report between/within decomposition and family-prior share first.
2. **Check what the baseline already extracts, in the right order.** Availability and full price first, then gain: the V-router needs all candidates' predictions (full cost 24), so its +0.0145 chosen-cost gain is not economically available. The cost-only policy reached 0.4452 of the oracle's 0.510 — near family-prior greedy (0.4471, cost 3.22 vs 2.12); equal means do not imply identical choices. Benchmark against the strongest verifier-free baseline at full price.
3. **Redundancy gates must match the nuisance structure.** The ρ-gate (partial correlation after *linear* control) passed (+0.778…+0.958), yet in the reward comparison no additional routing gain over the family-prior null was demonstrated: linear control cannot remove a categorical family profile. Calibrate gates against a family-prior null (Δ = +0.0019 vs learned +0.0004; no paired CI — "indistinguishable" not established). This scopes the reward-channel null, not the informational signal: the post-hoc V-as-input probe (§Family-prior redundancy) gains +0.011 when the score is fed to the policy.
4. **Report resolving power with its scope.** MDE_80% = 0.0010 makes "trained-policy Δ ≈ 0 vs δ = 0.02" safe; it does not cover learned-vs-null (no paired bootstrap). State which comparisons the design decides.
5. **Scope negative claims to the tested channels.** Both tested conversions (verifier-in-reward softmax policy; direct argmax(V − λ·cost)) fell below δ. Bandits, cost-constrained solutions, and two-stage screening remain untested. Verdict P3-INCONCLUSIVE: the registered reward channel did not reach the threshold in this pool and the direct selector showed no Pareto dominance under the adopted cost model — not a proof of universal redundancy (the post-hoc free-score probe improves correctness over the family prior); the title's qualifier delimits this.

**Cost-model limitation.** Costs are nominal constants in latency order, not measured; totals assume sequential execution. Parallel scoring changes the economics.

**LLM usage.** LLMs assisted the workflow (adversarial review re-verified against shipped JSON; English writing), not the measured system. W3 probes (`audits/w3_scripts/`) are post-hoc, non-preregistered, re-run against shipped artifacts.

**Ethics statement.** No LLM component; no decisions about people. The routing pool is **synthetic generator tasks** (six families; seeds disclosed); public data enter only the R1 replication. The negative result is scoped to the tested channels and pool (§Lessons, item 5), not a claim that verification is useless in general. Costs are nominal latency-order constants. Non-archival; extended versions may be submitted elsewhere.

**Reproducibility.** `make reproduce p3_routing p3_diag` (artifact: `g8_preds.json`, 3 seeds × 900 tasks × 6 tools; δ = 0.02, ρ = 0.1, n = 2000, seed 20261117); `p3_results.json`: P3-INCONCLUSIVE (Δ = 0.0004); R1 recheck 77 OK; number-to-source map in artifact.
