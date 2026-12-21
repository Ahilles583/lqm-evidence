# A change of decision criterion reclassifies held-out-family performance in a toy numerical model

> English condensed version of P2-draft.md v0.4.4 (Russian source of record); prepared 2026-11-20 for TMLR submission. v0.4.18 (2026-12-21): B02 — S2/FRED exclusion extended to the git history (raw S2/FRED paths purged from every commit; aggregate S2 blocks stripped from historical blobs via `tools/s2_strip.py`; fresh public clone rechecks 58 OK / posthoc 40 OK natively, local 77/48 retained via skip-worktree). Prior: v0.4.17 (2026-12-19): B03 — S2 excluded from the public delivery (FRED Terms §II ML-training prohibition; NOT_SHIPPED descriptor; shipped recheck 58 OK / posthoc 40 OK vs 77/48 local). Prior: v0.4.16 (2026-12-18): DEEP-VERIFY batch I stage 2 — 'adds nothing over no-verifier' softened to 'no gain demonstrated' (absence of a detected effect, not proof of zero). Verdict codes unchanged. v0.4.15 (2026-12-18): DEEP-VERIFY batch I — M5 tabular verdict wording corrected (G0v3 majority INCONCLUSIVE, fewshot blocks NO-GO on 2/3 splits; only NL split NO-GO; "tabular NO-GO stands/confirmed" wording withdrawn); verdict codes unchanged. Prior: v0.4.14 (2026-12-18): residual recheck-critic sweep (deleg_53bd7977 late delivery): N4 ratio split (Δ_placebo 1.2–2.2× / Δ_X 1.2–2.3×), N5 CI-upper clause propagated to P3/p3-insert/replication, N6 band fixed in replication, N7 stale audit twin removed from p2/p3 zips, N8 ledger versions synced, licenses N2/N3 NC README pattern + S2 cache exclusion, licenses N4 S2 FRED-derived caches untracked from git (kept locally, regenerable). Prior: v0.4.13 recheck-critic batch — N1 withdrawn sentence fixed, N3 bias direction corrected, N5 CI-upper caveat added, M6 D1 eval stripped from shipped preds_real (NC), recheck reproducibility claim corrected. v0.4.12 (2026-12-18): integration-critic I1 correction — R1 placebo-specificity wording withdrawn (post-hoc contrast was placebo−X, not XV−placebo; true Δ_placebo L>0 on S1/S3/S4, sub-threshold); verdict codes unchanged. v0.4.10 (2026-12-18): Limitations item 10 added — companion synthetic→real utility divergence (G8 A PASS Δ_X +0.01495 [+0.00998, +0.02021] vs R1 real-domain replication INCONCLUSIVE ×4, a small placebo-specific gain statistically detectable on S1/S3/S4 but sub-threshold (Δ_placebo 1.2–2.2× below Δ_min; Δ_X 1.2–2.3×) (no gain of the permuted-verifier arm over no-verifier demonstrated); numbers from shipped ab_run/a_result.json and results/r1/r1_result.json; context only, no P2 verdict change). v0.4.8 (2026-11-30): ARCH-CLOSE red-team — tabular verdict cell "INCONCLUSIVE (≈ NO-GO)" → "INCONCLUSIVE (fewshot ≥ 20% blocks the NO-GO branch)" (g0v3_verdict.json tabular.verdict = INCONCLUSIVE; §4 fewshot 24.31% ≥ 20% blocks NO-GO); version-note self-reference unified (was v0.4.5); TabPFN-3.5 "advertises larger scales" parenthetical removed from Related Work (unverified qualitative claim, not needed for the design comparison); verdict codes unchanged (review/ARCH-CLOSE-redteam-final.md). v0.4.7 (2026-11-30): ARCH external-architecture wave — §5 TabPFN-3.5 "100M+ [verified: corpus]" removed (bibliographic verification does not verify a numerical scale claim); cross-modality absence argument scoped to our own design and survey; verdict codes unchanged (`planning/ARCH-arbitration.md`). v0.4.6 (2026-11-28): W3 critics — knife-edge disclosure at the 1.2 threshold (D5), local paths and hardware fingerprint anonymized (M1.2), LLM disclosure extended (M3), NL-extrapolation scoped to pool. v0.4.4 (2026-11-20): Astra full-review wave (`deleg_e338ad8d`, parent-verified `review/ASTRA-P2.md`, `planning/ASTRA-arbitration.md`): title narrowed to the criterion-change reclassification (the design holds out a FAMILY across modalities and scores each modality separately — no cross-modality transfer is tested and no mathematical-universality claim is made); capacity wording corrected (joint_eq ≈ the AGGREGATE parameter count of two source specialists, not matched to the target specialist in size/compute/labels); MASE renamed rel-MSE throughout (JSON field `mase` kept for lookup); fewshot >20% only BLOCKS the NO-GO branch, it is not a GO criterion; oracle ridge rel-MSE on AR corrected to 0.0085/0.0139/0.0100 per seed (was wrongly 0.09–0.12) and no longer called a lower bound; Bayesian floors split into known-family floor_gC (0.925–1.106) vs family-averaged floor_UNK (1.041–2.191) Monte Carlo predictors, not proven limits; P2-A "zero-shot" replaced by "no target gradient updates; target-train scaling"; Tecator row-clustered bootstrap (parent-recomputed) Δ −0.416 CI [−0.765, +0.232] (B=2000, seed 20261118; reproduces the critic's [−0.767, +0.207] to Monte Carlo noise) includes zero — naive pooled CI demoted to descriptive. Verdict codes unchanged. Prior waves: `review/SOL62-P2-adversarial.md`, `review/SOL62-P2-counter.md`.
> Every number below is verified against shipped JSON artifacts: `results/gates/g0v3.json`, `results/gates/g0v3_verdict.json`, `results/p2/p2_tabular.json`, `results/p2a/p2a_results.json`, `audits/x2_scripts/x2_probes.json`, `audits/x2_scripts/x2_baselines.json`, `audits/x2_scripts/x2_ar_baselines.json`, `audits/x2_scripts/x2_ts_sensitivity.json`, `audits/parent_p2a_check.json`, `audits/parent_g534_check.json`, `paper/p2_tables.json`, and raw G0v2 files `~/lqm-prototype/results/g0v2_split*.json`.

## Abstract

Can transfer across structurally different numerical domains live in the weights of a single pretrained model? We hold out a task family within each modality (timeseries, irregular, tabular) and score modalities separately; the design does not test cross-modality transfer. Re-running a NO-GO experiment (G0v2) with two implementation artifacts fixed as G0v3 yields **GO (scoped)** in a tolerance sense for held-out families SW and AR on temporal modalities (joint_eq ≤ 1.2× an **in-sample** specialist, 2/3 splits) — a cutoff pass, not equivalence: in 3/4 GO cells the threshold lies inside the 95% t-CI, joint_eq is worse than the specialist in all 4 GO cells, and conditioning adds nothing. Crucially, the NO-GO → GO sign flip is caused by the **change of verdict criterion** (paired z-test → ratio ≤ 1.2), not by the fixes: raw G0v2 numbers already gave eq/sp 1.03–1.21. NL fails on all modalities; tabular is formally INCONCLUSIVE. The apparent "specialist beats ridge-oracle 9/9" is partly an in-sample artifact, and the "1.8–305× worse than ridge" gap uses an oracle denominator fitted on eval targets; against an honest cross-family ridge the gap is 1.01–1.99×. External leave-one-dataset-out validation on four real OpenML datasets (P2-A) yields **TRANSFER-NOT-REPLICATED**: joint_eq loses to both the per-dataset specialist and target-trained ridge on 4/4, wins 0/4 pre-registered tests, and a row-clustered bootstrap on Tecator does not exclude zero. Methodological lessons: freeze the verdict criterion before comparing versions; rel-MSE ratios hide the denominator and the baseline's in-sample status — report absolute MSE against honest baselines; tolerance passes at this scale carry no pre-registered distance criterion predicting the next passing family.

**Keywords:** numerical foundation models, cross-domain transfer, conditioned pretraining, artifact audit, rel-MSE, negative result.

## 1. Introduction

Numerical foundation models are a fast-growing direction: TabPFN \citep{hollmann2022tabpfn} for tabular data, TimesFM \citep{das2023timesfm} and Chronos \citep{ansari2024chronos} for time series, MACE \citep{batatia2022mace} for materials science. Each of these models is trained on a single domain; whether weights transfer across structurally different domains (timeseries, tabular, irregular) remains open. The LQM program probes held-out-family generalization at toy scale (synthetic families AR/NL/SW, n=400, models of ~2.8-11M parameters); the design holds out a family across modalities and scores each modality separately — it does not test cross-modality transfer and does not adjudicate mathematical universality. The G0v2 experiment gave NO-GO under its significance criterion: joint_eq rel-MSE > 1.5 x specialist on 2/3 splits. However, audit E06 identified two code artifacts:

1. **Support mean-pool:** the k=16 support examples were averaged into a single token (`model_v2.py:75`), which constructively destroyed the ICL signal -- joint_eq_fewshot could not use the support examples.
2. **Untrained family-embedding:** training proceeded without the family token (`train_g0v2.py:103`), so the embedding `fam_cond[C]` was never trained (random init); the conditioning token on held-out C was random noise.

Both artifacts weaken the fewshot channel and conditioning. **Caveat:** they are not the cause of the G0v2 NO-GO on ts/irr -- the raw G0v2 numbers already showed eq/sp ~ 1.03-1.21; the NO-GO was issued by the significance criterion, not a ratio threshold.

This paper (P2) presents the artifact-fixed rerun, G0v3, with the two fixes above and with pre-registered thresholds (protocol frozen 2026-11-16, before any runs). The key question: **what exactly changed between G0v2 and G0v3 -- the signal in the data or the verdict criterion?** The answer (Sec. 3.6): on ts/irr, the criterion. We additionally study the tabular anomaly: rel-MSE for tabular is extremely large (eq/sp ratio 38.6-483.6); the small naive denominator can inflate rel-MSE levels but cancels in eq/sp within a seed (Sec. 4.1). The p2_tabular check compares absolute model MSE against a diagnostic ridge-oracle fit, and an external validation (P2-A) tests real OpenML data.

**Contributions:**

- An empirical picture of conditioned cross-family transfer at toy scale: GO (scoped) for SW/AR on ts/irr, failure for NL and tabular -- **but the sign of the ts/irr verdict relative to G0v2 is explained by the criterion change, not the fixes** (Sec. 3.6).
- A demonstration that the verdict criterion (significance vs ratio threshold) is itself a confounder when comparing experiment versions.
- A methodological lesson: an in-sample ceiling and an oracle denominator inflate the joint-vs-baseline gap; honest baselines shrink "1.8-305x" to 1.01-1.99x (Sec. 4).
- An external check on real data: the tabular failure persists as TRANSFER-NOT-REPLICATED on four OpenML datasets under LODO — a separate experiment, not a literal replication of the synthetic INCONCLUSIVE (Sec. 4.5).
- An infrastructural lesson: mandatory independent code audit before publishing a negative result -- and before publishing a positive one too.

## 2. Setup

### 2.1. G0v2 artifacts and their fixes in G0v3

| # | G0v2 artifact | Code location | Effect | G0v3 fix |
|---|---|---|---|---|
| 1 | Support mean-pool into one token | `model_v2.py:75` | ICL signal nearly destroyed; fewshot arm non-functional | k=16 support examples -> k separate tokens (x-embedding + y-embedding) |
| 2 | Untrained family-embedding on held-out C | `train_g0v2.py:103` | Conditioning token is random noise | Family token + family-dropout p=0.25 (learned UNK); eval on C via UNK |

Target normalization was absent in G0v2 across the whole pipeline -- verified by the parent against the code; the G0v2 NO-GO is not a target-normalization artifact.

### 2.2. Arms

| Arm | Dim (D) | Params (M) | Description |
|---|---|---|---|
| `naive` | -- | -- | Floor: rel-MSE = 1.0 (predict-last for ts/irr, mean for tabular) |
| `specialist_C` | 192 | 2.81 | Ceiling: trained and evaluated only on C (not transfer; oracle for the family) |
| `joint_eq` | 272 | 5.57 | Capacity ~ 2S: trained on A,B with conditioning ON; eval on C via UNK (honest conditioned transfer) |
| `joint_big` | 384 | 11.01 | Capacity ~ 4S: same but larger (capacity control) |
| `joint_eq_cf` | 272 | 5.57 | Conditioning OFF: trained on A,B without the family token |
| `joint_eq_fewshot` | 272 | 5.57 | joint_eq + k=16 support examples of C as separate tokens (fixed ICL probe) |

Source: `g0v3.json` (`dims`, `params_M`). joint_eq is approximately matched to the **aggregate parameter count of two source specialists** (D=192 each; joint_eq D=272 ~ sqrt(2) x 192, joint_big = 2 x 192 = 384). It is **not matched to the target specialist_C in size, compute, or labels**: the joint model is wider, processes batches from all family/modality pairs per optimizer step, and never sees target labels, while the comparator is trained in-sample on the target family. The comparison is therefore asymmetric in both directions and cannot be declared conservative overall.

### 2.3. Splits, seeds, data

Three leave-one-family-out splits: split0 (train AR,NL; held-out SW), split1 (train AR,SW; held-out NL), split2 (train NL,SW; held-out AR). **The family is held out across all modalities at once; each modality is scored separately.** Three seeds per split: s0 (seed = split_idx), s1 (+100), s2 (+200). n = 400 examples per modality, epochs = 40. In total 3 splits x 3 seeds x 3 modalities = 27 configurations. Three modalities: **timeseries** (AR time series), **tabular** (x -> y regression), **irregular** (irregular observations). Source: `g0v3.json` (`config`).

### 2.4. Metric and thresholds

**Relative error** (called `mase` in the JSONs, but by the code it is an **MSE-ratio**, not the classical MASE with absolute errors; we write **rel-MSE** throughout and keep `mase` only as the JSON field name): rel = MSE(pred, y) / MSE(naive, y), where naive = predict-last for temporal modalities (ts/irr) and predict-mean for tabular. Data are raw, unnormalized. For the joint model the JSONs additionally store the MSE-ratio to a per-family ridge oracle (`ratio_to_oracle`).

**Pre-registered thresholds** (protocol Sec. 4, frozen before the runs):

- **GO:** joint_eq_fewshot rel-MSE < 0.8 OR joint_eq rel-MSE <= 1.2 x specialist_C.
- **NO-GO:** joint_eq rel-MSE > 1.5 x specialist_C AND fewshot improvement < 20% (fs_imp < 0.20). A fewshot improvement >= 20% therefore only **blocks the NO-GO branch**; it is not itself a GO criterion.
- **Intermediate:** INCONCLUSIVE.

Majority rule: the per-modality verdict is decided by >= 2/3 splits.

## 3. Results

### 3.1. Timeseries

**Table 1.** Mean rel-MSE over 3 seeds, timeseries (source: `g0v3.json`, `paper/p2_tables.json`).

| Arm | split0 (SW) | split1 (NL) | split2 (AR) |
|---|---|---|---|
| naive | 1.000 | 1.000 | 1.000 |
| specialist_C | 0.806 | 0.971 | 0.780 |
| joint_eq | 0.851 | 40.376 | 0.903 |
| joint_big | 0.869 | 34.358 | 0.901 |
| joint_eq_cf | 0.864 | 35.778 | 0.900 |
| joint_eq_fewshot | 0.848 | 38.127 | 0.900 |
| **eq/sp ratio** | **1.06** | **39.86** | **1.16** |
| **Verdict** | **GO** | **NO-GO** | **GO** |

**Majority verdict: GO (scoped)** -- 2/3 splits (SW ratio 1.06, AR ratio 1.16) pass the threshold eq <= 1.2 x sp. NL held-out is a catastrophic NO-GO (ratio 39.86). **The nature of the verdict (v0.4.2):** this is a tolerance verdict ("not worse than the specialist by more than 1.2x"), not superiority -- joint_eq is worse than the specialist in all 4 GO cells (5.6-19.2%). Per-seed ratios with 95% Student t-CIs over the 3 seed ratios (mean-of-ratios; t-interval, not a row bootstrap; `audits/parent_g534_check.json`): ts SW 1.040/1.036/1.091, mean 1.056, t-CI [0.980, 1.131]; ts AR 1.137/1.193/1.141, mean 1.157, t-CI [1.080, 1.234]; irr SW 1.146/1.085/1.036, mean 1.089, t-CI [0.952, 1.225]; irr AR 1.160/1.210/1.206, mean 1.192, t-CI [1.123, 1.261]. **For 3 of the 4 GO cells the 1.2 threshold lies inside the t-CI** -- the cutoff pass is not statistically separated from the boundary, and the specialist comparator is in-sample (Sec. 3.7 item 4). **Threshold sensitivity (W3 S3).** The GO verdict is knife-edge at the registered cutoff: recomputing cell passes from the shipped per-seed ratios, thr = 1.15 yields GO in only 2/4 cells, thr = 1.20 in 4/4; the irr AR mean ratio 1.192 sits 0.008 below the threshold. The 1.2 cutoff was pre-registered before the runs (protocol file predates the run artifacts; single-import git history prevents a commit-order proof), so the verdict stands as registered -- but "GO (scoped)" should be read as "passes a registered tolerance whose boundary the data do not statistically clear", not as comfortable margin.

The NL spread across seeds is large: per-seed 70.1/41.7/7.8 (max/min 8.9x); the arithmetic mean 39.86 is inflated by one seed, the geometric mean is **28.4** (`audits/parent_g534_check.json`). Fewshot gives no meaningful improvement on any split: fs_imp 0.004 (SW), 0.033 (NL), 0.003 (AR) -- all << 0.20. The ICL probe does not fix the NL failure on this pool: even with 16 support examples the model does not extrapolate to the nonlinear dynamics here — a general inability is not established, since ~45% of NL targets sit on an absorbing clip and input normalization removes most of the gap (§3.7 item 2).

**Interpretation:** multi-family pretraining transfer on timeseries **works in the tolerance sense** when the held-out family is "near" the training families (SW and AR share linear structure): joint_eq is not worse than the specialist by more than 1.2x and not better than a per-series AR(2) OLS (eq/AR(2) = 0.97-1.16, Sec. 3.7 item 1). This is not a victory over an honest baseline -- the "foundation-model niche" in the TabPFN sense (pretraining beats baselines) is not demonstrated here. NL is a "far" family outside the training span: its dynamics are s[t] = a*tanh(s[t-1]) - b*s[t-1]^2 + noise, whereas AR is linear autoregression and SW is switching linear regimes; on this pool the NL configuration fails even with 16 support examples; because ~45% of NL targets sit on an absorbing clip and input normalization removes most of the gap (§3.7 item 2), a general inability to extrapolate to nonlinear dynamics is not established — "nearness" of SW/AR is a hypothesis over exactly three chosen families.

### 3.2. Irregular

**Table 2.** Mean rel-MSE over 3 seeds, irregular (source: `g0v3.json`, `paper/p2_tables.json`).

| Arm | split0 (SW) | split1 (NL) | split2 (AR) |
|---|---|---|---|
| naive | 1.000 | 1.000 | 1.000 |
| specialist_C | 0.754 | 0.865 | 0.718 |
| joint_eq | 0.819 | 23.006 | 0.855 |
| joint_big | 0.800 | 21.410 | 0.856 |
| joint_eq_cf | 0.817 | 25.357 | 0.836 |
| joint_eq_fewshot | 0.808 | 23.572 | 0.852 |
| **eq/sp ratio** | **1.09** | **26.35** | **1.19** |
| **Verdict** | **GO** | **NO-GO** | **GO** |

**Majority verdict: GO (scoped)** -- the same pattern: SW ratio 1.09, AR ratio 1.19 (GO), NL ratio 26.35 (NO-GO). Fewshot improvement: 0.013 (SW), -0.018 (NL), 0.004 (AR).

### 3.3. Tabular

**Table 3.** Mean rel-MSE over 3 seeds, tabular (source: `g0v3.json`, `paper/p2_tables.json`).

| Arm | split0 (SW) | split1 (NL) | split2 (AR) |
|---|---|---|---|
| naive | 1.000 | 1.000 | 1.000 |
| specialist_C | 0.015 | 0.051 | 0.007 |
| joint_eq | 7.931 | 1.896 | 1.947 |
| joint_big | 7.898 | 1.922 | 1.997 |
| joint_eq_cf | 8.066 | 1.969 | 2.093 |
| joint_eq_fewshot | 1.976 | 1.834 | 1.290 |
| **eq/sp ratio** | **483.57** | **38.55** | **323.69** |
| **Verdict** | **INCONCLUSIVE** | **NO-GO** | **INCONCLUSIVE** |

**Ratio definition:** in all tables the eq/sp ratio and fs_imp are the *mean over seeds of per-seed ratios* (mean-of-ratios), as in `g0v3_verdict.json`; the ratio-of-means gives close but different values (tabular split0: 537 vs 484; split2: 285 vs 324); verdicts do not change. Both variants are in `paper/p2_tables.json`.

**Majority verdict: INCONCLUSIVE** (`g0v3_verdict.json` final; 0/3 splits GO). No GO criterion is met: fewshot rel-MSE never falls below 0.8, and joint_eq never approaches 1.2 x specialist_C. On split0 (SW) and split2 (AR) the fewshot improvement (0.629 / 0.301) is >= 20%, which **blocks the NO-GO branch** and leaves INCONCLUSIVE; split1 (NL) is NO-GO (ratio 38.55, fs_imp < 0.20). Even with fewshot, joint_eq_fewshot never approaches specialist_C (0.007-0.051). Note that rel-MSE for tabular may be inflated by a small denominator (naive = mean); see Sec. 4.

### 3.4. Capacity and conditioning: joint_big and joint_eq_cf

- **joint_big** (capacity 4S, D=384): widening the model did not rescue the failing configurations. On ts/irr for SW/AR the difference from joint_eq is < 0.03 rel-MSE; for NL joint_big is slightly better (34.36 vs 40.38 ts) but still catastrophic. For tabular there is no change.
- **joint_eq_cf** (conditioning OFF) does not differ from joint_eq. In the 4 GO cells the cf/eq ratios lie in [0.948, 1.043] (12/12 per-seed ratios ~ 1, `audits/parent_g534_check.json`): removing conditioning did not consistently increase loss on these cells — the effects are mixed-direction and small. The observed transfer in the GO cells is therefore associated with multi-family pretraining, not with explicit family conditioning; this is an ablation observation, not a proven mechanism ("transfer is determined by shared data structure" is a hypothesis consistent with it). Conditioning may matter for NL/tabular configurations, but its benefit in the GO cells is not measurable.

### 3.5. Overall G0v3 verdict

| Modality | split0 (SW) | split1 (NL) | split2 (AR) | Majority |
|---|---|---|---|---|
| timeseries | GO (1.06) | NO-GO (39.86) | GO (1.16) | **GO (scoped)** |
| irregular | GO (1.09) | NO-GO (26.35) | GO (1.19) | **GO (scoped)** |
| tabular | INCONCLUSIVE | NO-GO (38.55) | INCONCLUSIVE | **INCONCLUSIVE** (fewshot ≥ 20% blocks the NO-GO branch) |

Source: `g0v3_verdict.json`. Figure 1 shows the per-split arm rel-MSE behind this verdict.

**Central result:** conditioned cross-family transfer for the temporal modalities on "near" held-out families (SW, AR) gives eq/sp <= 1.2; for the "far" NL it breaks; for tabular it is absent. This is a **scoped GO under the G0v3 criterion**. However, the comparison with G0v2 requires Sec. 3.6: the raw G0v2 numbers on the same splits already passed the 1.2 ratio threshold; the G0v2 NO-GO was issued under a different criterion (paired z-significance). The artifact fixes improved the fewshot channel but are not the cause of the verdict sign flip on ts/irr.

### 3.6. Where the sign flip came from: criterion, not fixes (X2 P0-A)

The X2 audit located the raw G0v2 results (shipped as `results/g0v2/g0v2_split*.json`; independently re-derived by a second implementation). On the splits without NL held-out (per-seed, three seeds per split):

| Split | eq/sp (ts, per seed) | eq/sp (irr, per seed) |
|---|---|---|
| split0 (SW) | 1.063 / 1.038 / 1.111 | 1.135 / 1.065 / 1.026 |
| split2 (AR) | 1.139 / 1.181 / 1.139 | 1.142 / 1.214 / 1.208 |

(eq/naive = 0.795-0.931 -- joint_eq already beat naive in G0v2.) The eq/sp range in G0v2 on ts/irr without NL is **1.03-1.21**, practically identical to G0v3 (1.06-1.19). The G0v3 threshold (eq <= 1.2 x sp) would have been passed by these numbers already in G0v2. The G0v2 NO-GO was issued by the statistical-significance criterion (paired z vs specialist), which at ratio ~ 1.05-1.2 and n = 400 does not fire.

**Consequently:** "the artifacts masked a real signal, the fixes flipped the verdict sign" is the wrong causal attribution. The correct statement: *the partial-transfer signal was present in G0v2; applying the new cutoff retrospectively reclassifies it from NO-GO to GO; the fixes changed the support representation, but the magnitude of each fix's independent effect on loss is not identified by this design.* This tightens the methodological conclusion: the verdict criterion must be frozen before experiment versions are compared. (The table above compares per-seed G0v2 ratios with per-seed G0v3 ratios on the same aggregation; it is a retrospective reclassification, not a distributional-identity test.)

### 3.7. Caveats on the scoped GO (X2 P1)

1. **No advantage over an AR(2) baseline is established.** Per-series AR(2) OLS on the GO splits gives eq/AR(2) = 0.97-1.16 (ts) and 0.97-1.12 (irr); the ratios cross 1 and reach 1.164 (`audits/x2_scripts/x2_ar_baselines.json`, parent-recomputed). "Scoped GO" means "not worse than the in-sample specialist by more than 1.2x" — a different comparator from AR(2); no superiority over a two-parameter autoregression is demonstrated.
2. **The NL failure is confounded with an absorbing-state DGP.** About 45% of NL targets sit on the clip at -5. The X2 RevIN probe is **complete on 4 seeds** (`audits/x2_scripts/x2_ts_sensitivity.json`, parent-check PASS): NL-ts rel-MSE raw -> RevIN = 58.99 -> 2.14 (s0), 21.46 -> 4.12 (s1, bit-identical to the original X2 probe), 39.28 -> 6.76 (s2), 31.52 -> 10.19 (s3) -- a 3.1-27.6x reduction on every seed (geometric mean of the factor **7.1x**, `audits/parent_g534_check.json`; residual rel-MSE range **2.14-10.19**), **but rel-MSE remains > 1** (the joint model is still worse than naive). The GO splits (SW/AR) were **not covered** by the RevIN probe -- the statement "normalization does not change the GO verdicts" is a frozen-verdict decision, not a checked result. A "fundamental limit of nonlinear transfer" is not demonstrated: part of the failure is explained by input normalization under absorbing-state dynamics, but not fully removed. This is diagnosis, not a revision of the frozen G0v3 verdicts.
3. **The fewshot probe is compromised.** The support set is drawn from the eval set and the channel is not trained; an honest ICL-trained probe (X2, `x2_probes.json`) gives fewshot worse than zero-shot on 2/2 checked configurations (2.02 vs 1.86; 1.75 vs 1.30). The fewshot improvements in Table 3 are not evidence of ICL capability.
4. **The threshold is inside the t-CI.** For 3 of the 4 GO decisions the 1.2 threshold lies inside the 95% Student t-CI of the mean of the 3 per-seed ratios -- the cutoff pass is not statistically separated from the boundary, and the comparator (specialist) is trained in-sample. **Conditioning is not the carrier of the observed effect:** the cf ablation on all 4 GO cells gives joint_eq_cf/joint_eq in [0.948, 1.043] (12/12 per-seed ratios ~ 1, `audits/parent_g534_check.json`) -- removing conditioning did not consistently increase loss on these cells.

## 4. Tabular artifact check and honest baselines

### 4.1. Motivation and protocol

rel-MSE for tabular is anomalous: joint_eq rel-MSE 1.9-7.9 (split0-2), ratio eq/sp 38.55-483.57. Two distinct questions must be separated. (a) Does the small naive denominator (mean) inflate the *absolute* rel-MSE level? (b) Does it explain the large eq/sp ratio? For (b) the answer is no by construction: within a seed the common naive denominator cancels in eq/sp, so changing it cannot be the cause of a large eq/sp; it can change rel-MSE levels and the fewshot < 0.8 branch. We test (a) with a pre-registered one-shot check (`p2_run_check.py`, ~1 s). Absolute model MSE is recovered as rel-MSE x naive_mse (the denominator is regenerated with the same seed logic as G0v3). Comparisons:

- **ridge-oracle:** ridge regression (lambda = 1) on X -> Y -- it is fitted on the eval targets themselves. This is a diagnostic fit to the evaluated answers, **not** a lower bound of the linear class and not an honest baseline (even unpenalized empirical-error minimization would not bound the error of a future honest algorithm).
- **train-mean-proxy:** the denominator with the mean of another sample of the same family (seed + 7777) -- a proxy, not real training data (C never entered training).
- **Thresholds:** ARTIFACT-CONFIRMED if >= 2/3 NL splits have mase_trainmean < 1 AND eq/ridge <= 1.2; ARTIFACT-REFUTED if >= 2/3 NL have eq/ridge > 2.0.

### 4.2. Results

**Table 4.** Tabular artifact check: absolute MSE, ridge-oracle, and ratios (source: `p2_tabular.json`).

| Configuration | Held-out | naive_mse | ridge-oracle | eq abs MSE | eq/ridge | sp/ridge |
|---|---|---|---|---|---|---|
| split0_s0 | SW | 6.52 | 0.71 | 19.91 | 28.2 | 0.13 |
| split0_s1 | SW | 6.14 | 0.75 | 23.76 | 31.7 | 0.07 |
| split0_s2 | SW | 1.76 | 0.27 | 29.70 | 111.2 | 0.14 |
| split1_s0 | NL | 9.33 | 7.78 | 20.45 | 2.63 | 0.05 |
| split1_s1 | NL | 18.83 | 17.35 | 33.38 | 1.92 | 0.05 |
| split1_s2 | NL | 14.84 | 14.12 | 25.60 | 1.81 | 0.06 |
| split2_s0 | AR | 10.03 | 0.085 | 26.01 | 305.5 | 0.56 |
| split2_s1 | AR | 6.78 | 0.094 | 9.14 | 97.1 | 0.64 |
| split2_s2 | AR | 8.78 | 0.088 | 16.70 | 190.7 | 0.69 |

**Formal verdict: INCONCLUSIVE** (`p2_tabular.json` `verdict.final`): ARTIFACT-CONFIRMED 0/3 NL configurations (mase_trainmean 1.16-1.77, all > 1); ARTIFACT-REFUTED 1/3 (split1_s0 eq/ridge 2.63 > 2.0; split1_s1 1.92 and split1_s2 1.81, both <= 2.0). Thresholds not reached. Note: the three "NL" rows are three seed realizations of the **same** split1, not three different NL splits — the check's unit is the seed realization.

### 4.3. Interpretation

Figure 2 plots the joint_eq / ridge-oracle ratio on a log2 axis; the denominator is the diagnostic oracle, not an honest baseline.

1. **The hypothesis "the tabular failure = denominator artifact" is not supported.** Changing the denominator from eval-mean to train-mean-proxy moves joint_eq rel-MSE by 0.001-1.03 for the NL configurations (NL split1_s0: 2.19 -> 1.16, still > 1; all three NL mase_trainmean = 1.16-1.77 > 1) and by up to 1.86 across all 9 configurations (maximum at SW split0_s2: 16.87 -> 15.01, still >> 1). The denominator does not explain the failure.
2. **joint_eq is worse than the diagnostic target-trained ridge on 9/9** (eq/ridge 1.8-305x) -- but the ridge is fitted on the eval targets and is not an honest baseline (see below: against an honest cross-family ridge the gap is only 1.01-1.99x). The 305x endpoint is a denominator effect, not a model gap: on split2_s0 (AR) ridge-oracle MSE = 0.085 against naive_mse = 10.03, i.e. ridge_oracle/naive = 0.0085 (s1: 0.0139, s2: 0.0100; parent recompute `audits/parent_astra_p2_check.json`) -- the AR targets are almost perfectly linearly predictable, so any ratio to this near-zero denominator explodes.
3. **specialist_C beats ridge-oracle 9/9 in-sample** (sp/ridge 0.05-0.69) -- **caveat:** the specialist is trained and evaluated on the same 400 examples (`train_g0v3.py:101/110`); this is an in-sample fit, not generalization. The honest comparator, stated first: a ridge trained on train-350 and evaluated on test-50 gives **sp/ridge = 1.593 on AR** and **0.113 on NL** (`audits/parent_g534_check.json:honest_ridge_AR`, parent-recomputed). The earlier X2 probe value (1.885 on AR, 0.180 on NL) used a ridge trained on the test-50 examples themselves -- yet another oracle-style baseline. (A stale value of 4.14 in an intermediate parent note, `audits/parent_revision_X1_X3.md`, is superseded.) Three ridge scenarios must be kept distinct: the Sec. 4.1 oracle (fitted on eval targets), the X2 probe (trained on test-50), and the honest cross-family ridge of Sec. 4.4 (trained on other families). The within-family train-350 ridge of this item is yet another variant — do not mix its ratios with the cross-family ridge of Sec. 4.4, and do not use it to replace the denominator in the GO cells (different families, different examples).
4. **Lesson for P2:** the tabular failure stands against an honest baseline (formally the G0v3 majority verdict is INCONCLUSIVE — fewshot ≥ 20% blocks the NO-GO branch on 2/3 splits; only the NL split is NO-GO; `g0v3_verdict.json`), but its magnitude is an order of magnitude smaller than claimed; and the wording "artifacts change the verdict sign" is replaced by "the verdict criterion changes the sign" (Sec. 3.6).

### 4.4. Honest baselines (X2 P0-C)

X2 built an honest cross-family ridge (trained on A+B -> evaluated on C, no access to eval targets) and two Monte Carlo floor predictors (`audits/x2_scripts/x2_baselines.json`; ratios re-derived independently by the parent). The cross-family ridge is the substantive comparator — same source examples, same label access as the joint model; the oracle is a diagnostic fit only:

| Metric | Honest cross-family ridge (A+B -> C) | Diagnostic oracle (fitted on eval targets) |
|---|---|---|
| eq/ridge, 9 configurations | **1.01-1.99x** (all 9 > 1) | 1.8-305x |
| eq/floor_gC (known-family MC predictor) | 1.35-15.3x | -- |
| floor_gC alone (knows g_C, integrates over W) | rel-MSE 0.925-1.106 | -- |
| floor_UNK (averages over families too) | rel-MSE 1.041-2.191 | -- |

Figure 3 shows the per-seed LODO rel-MSE for specialist, target-trained ridge and joint_eq. **Interpretation:** the joint-pretraining failure on tabular is real (all 9 configurations are worse than the cross-family ridge), but "305x worse than the linear ceiling" is an oracle-denominator artifact: a ridge fitted on the eval targets reaches rel-MSE 0.0085 / 0.0139 / 0.0100 on the three AR seeds (ratio ridge_oracle_mse / naive_mse_evalmean, `results/p2/p2_tabular.json:per_config`, parent-recomputed), unattainable for any model without leakage. The two ranges (1.8-305 vs 1.01-1.99) are not paired per-configuration reduction factors — do not read the gap as shrinking "by an order of magnitude everywhere". The cross-family ridge is one linear algorithm with fixed regularization, not the best possible linear transfer; "wins" here means the direction of error on the realized data, not per-configuration significance. The floor_gC / floor_UNK rows are **Monte Carlo predictors under the stated priors**, not proven limits on each finite sample, and their difference does not identify the share of the joint failure caused by not knowing the family. The support-ridge probe is not a fully honest holdout either (it trains on a subset of XC and evaluates on all of XC, including support); a fewshot comparison would require a common disjoint query set for all arms.

### 4.5. External validation on real tabular data (P2-A, OpenML LODO)

The toy-tabular NO-GO could have been an artifact of the synthetic `gen_tabular` generator. To check whether the joint-pretraining failure persists on real data, we ran **P2-A** -- leave-one-dataset-out on four OpenML regression datasets (protocol frozen before the run, commit `19facf1`; $0, local MPS, 508.5 s).

**Data:** boston (OpenML 531, 506 x 11, target MEDV), auto_price (195, 159 x 14, price), tecator (505, 240 x 124, fat), strikes (549, 625 x 6, strike_volume). The tecator spectra were recorded on a Tecator Infratec Food and Feed Analyzer (Tecator AB); the data are public domain under the original permission note (redistribution requires attaching that note; see `planning/LICENSE-audit.md`). Datasets selected a priori by the rule >= 6 numeric features AND >= 150 rows AND numeric target (not by outcome). Preprocessing fit on train only: first 16 numeric features (zero-padded to 16), standardized with train statistics, 70/15/15 split. Each dataset acts as a "family"; the joint model trains on the three others and is evaluated on the held-out TEST. **Label access:** the joint model receives **no target gradient updates**, but the target-train mean/scale of y (and feature standardization) are computed from the target table's train split (`src/p2a_openml.py`) — this is "no target gradient updates; target-train scaling", not zero-shot. The ridge comparator is trained on the **target** table's train split (target-trained ridge), unlike the synthetic cross-family ridge of Sec. 4.4 which sees only sources; "honest" here means a disjoint test set, not an equal label budget. The first 16 numeric features occupy the same positions across tables but need not mean the same thing; the result includes the cost of that representation.

**Table 5.** rel-MSE (mean over 3 seeds; naive = 1; lower is better; **bold = row minimum**; ridge = target-trained ridge). Source: `results/p2a/p2a_results.json`, parent recompute `audits/parent_p2a_check.json` (max |delta| = 0.0 on the stored scalars; the parent recheck reads the saved ridge scalar, it does not re-fit ridge row-by-row).

| dataset | specialist_C | joint_eq | joint_big | joint_eq_cf | fewshot | ridge |
|---|---|---|---|---|---|---|
| boston | **0.140** | 1.715 | 1.610 | 1.699 | 1.548 | 0.364 |
| auto_price | **0.253** | 2.768 | 2.775 | 2.381 | 2.759 | 0.301 |
| tecator | 0.976 | 1.392 | 1.339 | 1.371 | 1.295 | **0.871** |
| strikes | **0.969** | 1.281 | 1.330 | 1.445 | 1.149 | 0.986 |

**Verdict: TRANSFER-NOT-REPLICATED.** Three layers must be kept separate. (a) *Direction (means over 3 seeds):* `joint_eq` is worse than `specialist_C` on **4/4** datasets and worse than target-trained `ridge` on **4/4**, and worse than the mean-naive (rel-MSE > 1) everywhere. (b) *Seed-0 descriptive intervals (paired row-bootstrap on seed-0 test rows, `audits/parent_p2a_check.json`; the shipped field `joint_minus_sp` is computed as specialist − joint, so negative values mean joint is worse):* boston Δ −1.613 CI [−1.865, −1.422]; auto_price Δ −2.403 CI [−4.773, −1.342]; strikes Δ −0.328 CI [−0.845, −0.128]; tecator Δ −0.326 CI [−0.713, +0.293]. The recheck's `boot_ratio` stores the mean bootstrap Δ and a tail fraction (share of bootstrap Δ ≥ 0 for Δ = sp − joint), Holm-adjusted across the four datasets; these are **descriptive tail fractions in the direction opposite to H_transfer**, not a correctly oriented one-sided superiority test for joint, and Holm on tail fractions does not turn the displayed intervals into simultaneous CIs. For these data no hidden wins arise: no mean passes even the direction check. (c) *Pre-registered hypotheses:* H_transfer (joint < specialist with a significant CI on >= 3/4) -> **0/4 wins**; H_classical (joint < ridge) -> **0/4**. Fewshot (16 support rows from the target table) does not rescue it. **Tecator row-clustered bootstrap (parent-recomputed, post hoc, conditional on the fitted seeds; `audits/astra_tecator_rowclustered.json`):** resampling each test row together with all its seed predictions gives Δ = −0.416, CI [−0.765, +0.232] — zero is not excluded (B=2000, seed 20261118; the same statistic recomputed from the same inputs at identical parameters reproduces the critic's [−0.767, +0.207] to Monte Carlo noise). The naive pooling of 108 records (36 rows × 3 seeds) gave Δ = −0.416, CI [−0.660, −0.106] (`audits/parent_g534_check.json`); that resampling does not preserve the row grouping and is reported as **descriptive sensitivity only**. Changing the resampling unit changes the sign conclusion at the same point estimate; this is not uncertainty over new tables.

**Meaning for P2.** On these four real datasets, the toy architecture + 3-source LODO shows **no win over the target-trained specialist or the target-trained ridge** (0/4 on both pre-registered hypotheses) — this is not a claim that no transferable representation exists in general. The per-dataset specialist is dramatically better where the task is learnable (boston 0.14 vs 1.72 -- 12x). The synthetic ts/irr GO (scoped) and the real-tabular failure come from experiments that differ in data, task, target-label budgets and protocol (LODO vs leave-one-family-out); **modality is confounded with all of these and cannot be isolated as the cause** (G0v3 also never runs a cross-modality transfer test). The ridge in Table 5 is trained on the target table's training split (disjoint from the test rows); it beats naive (<= 0.99 on all 4) while joint > 1 — the classical baseline is not beaten, consistent with Sec. 4.4. An honest cross-family ridge was not built for P2-A.

**P2-A caveats.** (1) 4 datasets, 3 training sources per LODO fold -- few for foundation-scale transfer; this is not a refutation of the LQM concept in general but a fix: the current toy architecture + 3-source LODO gives no tabular transfer on this panel. (2) n_feat = 16 (tecator 124 -> 16 loses spectral information). (3) Scaling (more sources, a pretrained backbone such as TabPFN) is future work; P2-A tests our toy architecture, not SOTA tabular FMs. (4) P2-A is a separate experiment, not a literal replication of the synthetic tabular check (Sec. 3.3 formal INCONCLUSIVE); different data, task and protocol mean the two verdicts are complementary evidence, not the same test repeated. (5) Inferential claims use seed-0 rows only; the Tecator row-clustered bootstrap is post hoc and conditional on the fitted seeds, and its interval includes zero — no significance is claimed for tecator under any aggregation. (6) The comparison answers "does this transfer route beat simply training on the available labeled target table?", not "does pretrained initialization help under equal adaptation budgets?" — the latter requires a frozen contrast with identical target adaptation for both arms.

## 5. Related work

**Tabular foundation models.** TabPFN \citep{hollmann2022tabpfn}  is the best-known example: a transformer pretrained on synthetic data from a Bayesian neural network prior, competitive with tuned ML on real tabular tasks. TabPFN v2 \citep{hollmann2025tabpfnnature} scales to 10M rows. Unlike our work, TabPFN operates in a single domain (tabular) and does not test cross-domain transfer.

**Multi-task and multi-domain transfer.** Training one model on several structurally different domains has been studied for time series: TimesFM \citep{das2023timesfm} (Google, decoder-only on synthetic + real series), Chronos \citep{ansari2024chronos} (Amazon, T5 on quantized series), MOIRAI \citep{woo2024moirai} (masked encoder, universal TS FM). All stay within the time-series domain -- cross-modality transfer (timeseries -> tabular -> irregular) is not their goal. **Scope note (ARCH wave):** our own design likewise does not test cross-modality transfer (it holds out a *family* across modalities and scores each modality separately); the absence of such work in the reviewed corpus is an observation about our survey, not a proof that none exists.

**Artifacts and criteria in machine learning.** Reproducibility-crisis work \citep{pineau2020reproducibility} documents that pipeline artifacts (normalization, leakage, implementation bugs) can invert conclusions. Our case adds a less-discussed confounder: **the verdict criterion** -- on identical raw numbers, switching "significance vs ratio threshold" reclassified NO-GO as GO (Sec. 3.6). [verified: this work]

**Numerical foundation models: the landscape.** Surveys of numerical FMs (E03) single out: MLIPs for materials science (MACE/CHGNet/M3GNet), PDE solvers (FNO/DeepONet/Poseidon), world models (DreamerV3/TD-MPC2). None of these test cross-domain transfer in the weights of a single model -- it remains an open question [verified: corpus, E03].

## 6. Limitations

1. **Toy scale.** n = 400 examples per modality, models of 2.8-11M parameters. The results do not extrapolate to production scale (25M+, real data). The TabPFN lesson: scale can flip a NO-GO.
2. **Synthetic families.** AR/NL/SW are three toy families with known structure. The "nearness" of SW/AR vs the "distance" of NL may be an artifact of choosing exactly these three families.
3. **Tolerance, not equivalence.** The scoped GO is a cutoff pass of the mean-of-per-seed-ratios against an in-sample specialist: 3 of 4 GO decisions have the 1.2 threshold inside their 95% Student t-CI (3 seed ratios), and joint_eq is worse than the specialist in all GO cells (5.6-19.2%); the GO splits (SW/AR) were not covered by the RevIN probe -- the freezing decision there is not a checked result.
4. **The NL failure is partly explained by the DGP.** Absorbing-state clip at -5 (~45% of targets) + no input normalization. The RevIN probe is complete on 4 seeds: rel-MSE drops 3.1-27.6x (geometric 7.1x) but stays > 1 on all (residual 2.14-10.19). An lr-sweep on one ts seed shows higher lr / longer training is worse (3e-4 -> 21.46, 1e-3 -> 38.06, 3e-3 -> 129.63, epochs120 -> 50.83); undertraining is not reproduced as an explanation at the checked points. "Fundamental limit" is too strong a claim for the current design; normalization mitigates but does not remove the failure.
5. **specialist_C is an in-sample ceiling.** Trained and evaluated on the same 400 examples; an honest 350/50 split on AR gives sp/ridge 1.59 against an honest ridge-on-train-350 (1.89 in the X2 probe -- ridge trained on test-50; Sec. 4.3). A full G0v3 re-run with an honest specialist split was not done (future work).
6. **Ridge-oracle is not an honest baseline.** It sees eval targets; the honest cross-family ridge shrinks the joint_eq gap from "1.8-305x" to 1.01-1.99x. The tabular failure still stands (G0v3 majority verdict INCONCLUSIVE, NL split NO-GO — not a confirmed majority NO-GO; DEEP-VERIFY M5, corrected v0.4.15), on real data too (P2-A: TRANSFER-NOT-REPLICATED), but with 4 datasets / 3 LODO sources -- few for foundation-scale conclusions, and not a test of SOTA tabular FMs.
7. **Capacity and conditioning caveats.** joint_big (4S) did not rescue failing configurations; the cf/eq ablation in the GO cells (0.948-1.043) is descriptive, not an equivalence test, so the observed association rests on multi-family pretraining, not on conditioning.
8. **Reproducibility boundaries.** Absolute MSE values were recovered as rel-MSE x regenerated naive_mse (seed logic verified against `train_g0v3.py`, and X2 confirmed regeneration: naive_mse_regen_maxdiff = 0.0); the models' weights were not stored. All runs are on a single consumer laptop (16 GB RAM), $0; results are deterministic under fixed seeds, but hardware reproducibility is not guaranteed.
9. **No cross-modality test.** G0v3 evaluates each modality separately (leave-one-family-out within a modality); it never trains on one modality and tests on another. The synthetic-vs-real outcome difference (Sec. 4.5) is confounded with data, task and protocol; "modality matters" is not an isolated causal finding of this design.
10. **Synthetic→real divergence in the companion utility experiments (context, not a P2 result).** The same program's verifier-utility tests show the same pattern on a different axis: on the synthetic G8 panel the V-as-input A-channel passed its pre-registered utility gate (Δ_X = +0.01495 [+0.00998, +0.02021], A PASS; `audits/arch_close_scripts/ab_run/a_result.json`), while the pre-registered real-domain replication R1 (crypto/macro/energy/onchain, frozen protocol, eval opened once) returned INCONCLUSIVE in all four strata — Δ_X gains 1.2–2.3× below the Δ_min = 0.010 threshold (point estimates; CI upper endpoints exceed Δ_min on S3/S4); the learned verifier's gain over a permuted-verifier placebo is statistically detectable on S1/S3/S4 (pre-registered Δ_placebo lower Bonferroni bounds > 0) but still sub-threshold, while no gain of the permuted-verifier arm over no-verifier was demonstrated (post-hoc placebo-arm-minus-X CIs contain zero — absence of a detected effect, not proof of exact zero; `results/r1/r1_result.json`, `audits/parent_r1_placebo_minus_x.json`; P1 Appendix D, P3 §Real-domain replication). B03 (user decision 2026-12-19): the S2 (FRED-derived) stratum is NOT SHIPPED in the public delivery — FRED Terms §II prohibit ML-training use and the S2 heads (MLP + ridge) train on FRED series; historical S2 numbers remain cited as an underpowered descriptor (INCONCLUSIVE, Δ_X = −0.00604), not recomputable from the shipped archive. B02 (2026-12-21) extends the exclusion to the git history itself: raw S2/FRED paths were purged from every commit and S2 blocks stripped from historical aggregate blobs (`tools/s2_strip.py`), so a fresh public clone rechecks 58 OK / posthoc 40 OK natively (local working tree keeps the full originals, 77/48). Like the P2-A tabular failure, this is a scoped negative on the tested design, not a refutation of pretrained transfer or verification in general; the synthetic and real experiments differ in data, task structure and protocol, and the divergence is reported as-is without threshold revision.

## 7. Reproducibility

### 7.1. Artifacts and code

- **G0v3 results:** `results/gates/g0v3.json` -- all 27 configurations (9 keys x 3 modalities x 6 arms).
- **G0v3 verdict:** `results/gates/g0v3_verdict.json` -- per-split and final verdicts under pre-registered thresholds.
- **P2 tabular check:** `results/p2/p2_tabular.json` -- absolute MSE, ridge-oracle, train-mean-proxy for all 9 configurations.
- **P2-A (real tabular):** `results/p2a/preds.json` (per-row predictions), `results/p2a/p2a_results.json` (rel-MSE), `results/p2a/run.log` (508.5 s); data `data/p2a/dataset_{531,195,505,549}.pq` + `sources.json`; protocol frozen before the run (commit `19facf1`); code `src/p2a_openml.py`; parent recheck `audits/parent_p2a_check.py` + `.json` (max |delta| = 0.0).
- **X2 ts-sensitivity:** `audits/x2_scripts/x2_ts_sensitivity.py` + `.json` (RevIN on 4 seeds + ts lr-sweep, CPU, 6868 s, $0); parent check `audits/parent_x2_ts_check.py` (PASS).
- **X2 probes/baselines:** `audits/x2_scripts/x2_probes.json`, `x2_baselines.json`, `x2_ar_baselines.json`.
- **Protocols:** `protocols/G0v3-protocol.md` (pre-registered 2026-11-16), `protocols/p2a_openml_tabular_protocol.md`.
- **Code:** `src/train_g0v3.py`, `src/model_v3.py` (artifact-fixed architecture), `src/p2_run_check.py`.

### 7.2. Environment, budget, verification

**LLM usage disclosure.** Large language models were used in the research workflow behind this paper, not in the measured system: (1) adversarial review and arbitration of drafts and claims (multi-model critic waves; the later W2/W3 critic waves ran on a single frontier model, mitigated by deterministic parent-side recomputation of every load-bearing number; every accepted correction was independently re-verified against the shipped JSON artifacts); (2) writing assistance for the English version. No LLM participated in data generation, model training, or metric computation — all reported numbers come from deterministic scripts over precomputed artifacts. The evaluated stack (toy transformer, ridge/specialist baselines) contains no LLM component. "Independent verification" in this paper means a separately written deterministic recompute script, not a human or external-laboratory replication.

Pinned environment (`requirements.txt`): Python 3.11, numpy 2.4.6, scipy 1.17.1, torch 2.15.0, pyarrow 26.0.1. Device policy: training runs use MPS when available (`torch.backends.mps.is_available()`, `train_g0v3.py`); all verdict-bearing recheck arms (p2 check, P2-A parent recheck, X2 ts recheck) are numpy/scipy-only and device-independent. Reproduction:

```bash
cd <repository-root>
make reproduce            # verdict-bearing checks; exit 0 verified (REPRODUCE_EXIT=0 in reproduce.log)
make verify_manifest      # every MANIFEST sha256 checked against the working tree
```

Computational budget (single consumer laptop, 16 GB RAM): G0v3 ~8141 s; tabular artifact check ~1 s; P2-A ~508 s; X2 ts-sensitivity ~6868 s; total P2 budget $0. Seeds are fixed (`config.seeds = 3`; `split_idx` and `seed * 100 + gidx` for data generation); determinism within one machine was confirmed (repeated runs give identical results).

**Version note.** This is a condensed English version (v0.4.16). Formal verdict codes are preserved verbatim: **GO (scoped)** and **TRANSFER-NOT-REPLICATED**.

## 8. Ethics statement

Only public numerical datasets and deterministically generated synthetic tasks
are used; no human subjects or personal data, hence no IRB review. OpenML 531
(boston) contains a race-related feature criticised in the literature and
deprecated in scikit-learn; we use only its `MEDV` target and numeric predictors,
and that feature contributes to no reported result. The toy numerical model
studied here makes no decisions about people. The risk we flag is
over-generalisation of a scoped negative result: "transfer not replicated under
this criterion" is not "cross-domain transfer is impossible". Scope limits are
stated in §6, and LLM involvement in the research workflow is disclosed in §7.
