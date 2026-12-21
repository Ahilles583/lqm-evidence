# R1 recheck #2 (integration + statistics) — I1/I2 fix verification, fresh look

**Reviewer:** glm-5.4 adversarial integration/statistician critic (read-only; no eval opened, no `run_r1`, no `make reproduce`)
**Date:** 2026-12-18. Repo HEAD `9085ff0` (the R1 fix commit is `678c693`; three critic commits follow it). Working tree: only this file and `review/R1-critic-glm54-recheck-licenses.md` are modified by critics; no paper/result/audit file is dirty.
**Authority for numbers:** `results/r1/r1_result.json`, `audits/parent_r1_placebo_minus_x.json`, `audits/parent_r1_absolute_levels.json`, `audits/arch_close_scripts/ab_run/{a,b}_result.json` (all read directly; contrasts and ratios recomputed in Python from the JSON).

## Verdict: PASS WITH FIXES

I1 (BLOCKER) and I2 (MAJOR) are fixed correctly and completely in the markdown sources of P1/P2/P3, the review fragments and the claim ledger; every R1 number quoted in the papers matches the shipped JSON at the stated precision; the verdict INCONCLUSIVE ×4, the thresholds (Δ_min = 0.010, m = 2/8, Bonferroni), the protocol sha and the synthetic A PASS / B INCONCLUSIVE contrast are untouched. No BLOCKER. Three MAJOR residuals: one withdrawn reading still live in `review/R1-main-results.md:21`; the P2 PDF still ships the withdrawn wording under the old audit name; and a direction-of-bias contradiction (fold deviation: "no smaller" vs "no larger") between the papers and the review report.

## Confirmed fixed

### I1 — post-hoc contrast label — CORRECT

- `audits/parent_r1_placebo_minus_x.py:7-15,28` and `.json:5`: `contrast_definition` = "placebo-arm minus X = d_X - d_placebo = corr(placebo) - corr(X); XV cancels. NOT XV-minus-placebo (that is the pre-registered d_placebo in r1_result.json)." Algebra is right: (corr_XV − corr_X) − (corr_XV − corr_pl) = corr_pl − corr_X.
- Recomputed `delta.X − delta.placebo` from `results/r1/r1_result.json` vs `seed_mean.delta` of the audit: S1 −0.000257175, S2 −0.002269430, S3 +0.000095490, S4 −0.000138156; max |diff| 1.3e-18. Quoted values (−0.00026 / −0.00227 / +0.00010 / −0.00014; CIs [−0.00078, +0.00027] / [−0.01202, +0.00564] / [−0.00038, +0.00057] / [−0.00099, +0.00071]) match `seed_mean` exactly.
- The true XV−placebo = pre-registered Δ_placebo is cited correctly everywhere with L > 0 on S1/S3/S4: S1 +0.00463 [+0.00228, +0.00693] (m=2), S3 +0.00830 [+0.00548, +0.01165], S4 +0.00710 [+0.00354, +0.01084] (`r1_result.json` `delta.placebo`, `L.placebo`, `U.placebo`).
- Residual "XV−placebo" strings were checked by regex over the whole repo: all remaining occurrences are either the pre-registered contrast (correct usage) or historical/withdrawn context (P1 Status l.371, P3 history l.5, the "(Correction …)" parentheticals, `review/R1-main-results.md` items 2/12/106, `deviations.log` rows 06:12:47/06:49:46/08:10:00, earlier critic reports). One exception is a live withdrawn *reading* (not a label) — see N1.

### I2 — R1 CI captions — CORRECT

- `paper/P1-draft.md:379`, `review/R1-p1-appD-en.md:7`: "a single seed-pooled cluster-bootstrap interval — seeds pooled within each cluster, not resampled, conditional on seeds 0/1/2 — not a mean of per-seed endpoint pairs".
- `paper/P3-icbinb-en.md:152`, `review/R1-replication-section-en.md:5`: same sentence / consistent short form ("seeds pooled within cluster, not resampled").
- `paper/P3-icbinb-en.md:85` (λ/oracle table: "means of per-seed 95% bootstrap endpoint pairs (`ci_lo_mean`/`ci_hi_mean`)") is a different experiment (P3 G8) and is correctly left untouched. Likewise the P1 mean-of-bounds captions for D1/D2 (lines 56/85/118) belong to P1's own experiment and are not R1.
- The post-hoc placebo−X CI is correctly described as a *seed-mean of per-seed endpoint pairs* (`P1:388`, `appD:16`) — this is what `parent_r1_placebo_minus_x.py:53-71` actually computes; `review/R1-main-results.md:90` documents the pooled-CI sensitivity.

### Wording and numbers

- "A small, placebo-specific gain, statistically detectable on S1/S3/S4 but 1.2–2.3× below the usefulness threshold, while the permuted verifier itself adds nothing over no-verifier" is present and consistent in P1 header l.3, §5 l.214, App D l.388/390; P2 l.3, l.259; P3 l.5, l.161; `review/R1-main-results.md:27,75,106,147`; `review/R1-replication-section-en.md:14,16`; `review/R1-p1-appD-en.md:16,18`; `review/R1-p3-insert-en.md:1`; `src/p1_build_claim_ledger.py:252` / `results/p1/claim_ledger.json` C14. The banned phrases ("indistinguishable from placebo", "no detected specificity", "reproduces almost the entire gain") appear only negated ("not 'indistinguishable from placebo'") or in WITHDRAWN/correction notes.
- Table values (5 dp, P1 App D / replication section): S1 +0.00437 [+0.00199, +0.00669] / +0.00463 [+0.00228, +0.00693]; S2 −0.00604 [−0.02288, +0.00710] / −0.00377 [−0.01266, +0.00455]; S3 +0.00840 [+0.00556, +0.01183] / +0.00830 [+0.00548, +0.01165]; S4 +0.00696 [+0.00347, +0.01062] / +0.00710 [+0.00354, +0.01084]; clusters 252/57/105/57; verdicts INCONCLUSIVE ×4 — all equal to `r1_result.json`. P3 Table 6 (4 dp) and `review/R1-main-results.md` per-seed table (5 dp) match as well. Pooled descriptive X +0.00342 / placebo +0.00406 matches `pooled_delta_descriptive`.
- Absolute levels (`parent_r1_absolute_levels.json`, `cluster_balanced_arms.XV` vs `cluster_balanced_fixed[best_fixed]`): S1 0.46165 vs naive 0.47003; S2 0.51128 vs naive 0.51949; S3 0.71610 vs snaive 0.71138; S4 0.26667 vs naive 0.24814 — match the quoted 0.4616/0.4700, 0.5113/0.5195, 0.7161/0.7114, 0.2667/0.2481.
- Choice-overlap shares: placebo==X 0.934/0.808/0.985/0.951 ("81–99%"), placebo==XV 0.522/0.529/0.750/0.544 ("52–75%") — match the audit `seed_mean`.
- Synthetic A/B: A Δ_X +0.01495 [+0.00998, +0.02021], Δ_placebo +0.01739 [+0.01213, +0.02301], verdict PASS; B Δ_X +0.00038 [−0.00468, +0.00553], verdict INCONCLUSIVE — match `ab_run/{a,b}_result.json`.
- MDE_80 at m=8: the registered m=2 constant 2.8016 = 1.96 + 0.8416; at m=8, 2.4977 + 0.8416 = 3.3393 → ratio 1.19; S3 0.00275×1.19 = 0.00328, S4 0.00410×1.19 = 0.00489 — consistent with P1 App D Design and `q2_power.json`.

## Findings

### N1 — MAJOR — withdrawn reading still live in `review/R1-main-results.md:21`

> "Placebo-контроль даёт почти тот же прирост (0.00463): отличие выученного V от перемешанного V не обнаружено при данной мощности (см. контраст ниже), эквивалентность не доказана."

This is the pre-I1 reading ("difference between learned and permuted V not detected"), which is the Russian form of the withdrawn "no detected specificity". It contradicts `r1_result.json` (Δ_placebo S1 = +0.00463, L = +0.00228 > 0 under the pre-registered one-sided Bonferroni bound) and line 27 of the same file ("малый, статистически обнаружимый прирост над placebo-перемешанным V на S1/S3/S4"). Lines 22–23 ("placebo ≈ X (0.00830 / 0.00710)") are point-estimate descriptions and are fine.
**Fix:** "Placebo-контроль даёт почти тот же прирост (0.00463); прирост XV над placebo-arm статистически положителен (Δ_placebo: L = +0.00228 > 0), но ниже Δ_min; контраст placebo-arm минус X содержит ноль (см. ниже)."

### N2 — MAJOR — `paper/latex/p2/main.pdf` still ships the withdrawn claim and the old audit name

PDF text (PyMuPDF, full document) contains `xv_placebo_contrast` (True) and lacks `v0.4.11` (False); the corrected `paper/latex/p2/p2_body.tex` (mtime 12:49) and `paper/P2-draft-en.md:259` carry the correct text ("post-hoc placebo-arm-minus-X CIs contain zero; … `audits/parent_r1_placebo_minus_x.json`"). The PDF (mtime 11:33) was not rebuilt. P1 and P3 PDFs were checked the same way and are clean (contain `seed-pooled`, `placebo-arm-minus-X` / `placebo−X`, no `xv_placebo_contrast`).
**Fix:** rebuild the P2 PDF from the current tex; verify the extracted text no longer contains `xv_placebo_contrast` / `no detected specificity` and contains `parent_r1_placebo_minus_x`, `v0.4.11`.

### N3 — MAJOR — direction of the OOF-fold bias is stated in opposite directions

- P1 `paper/P1-draft.md:392` and `review/R1-p1-appD-en.md:20`: "the true channel effect under correct folds is likely **no smaller** than measured".
- `audits/r1_scripts/deviations.log` (06:12:47, folds-disclosure row): "bias direction against XV (optimistic V_oof), true channel effect likely **>=** measured".
- `review/R1-main-results.md:129` (engineer-critic v2 summary) and `review/R1-critic-glm54-engineer2.json`: "направление смещения: против XV, т.е. истинный эффект канала A скорее **не выше** измеренного".

"Against XV" and "true effect ≥ measured" are the same statement; "true effect ≤ measured" is the opposite. The mechanism argument (optimistic V_oof → the head over-weights V at train time → XV under-performs on honest eval V) supports "≥ measured", as do the deviations log and the papers. The review report and the engineer-2 JSON carry the inverted conclusion; the review report is a cited artifact of ledger claim C14 ("biases plausibly against XV").
**Fix:** in `review/R1-main-results.md:129` replace "истинный эффект канала A скорее не выше измеренного" with "истинный эффект канала A скорее не ниже измеренного (смещение против XV)"; add a one-line NOTE in `deviations.log` that the engineer-2 report's conclusion sentence has the direction inverted relative to its own mechanism argument. Papers need no change.

### N4 — MINOR — "1.2–2.3×" is attached to the gain over placebo, but 2.3 is the vs-X ratio

`paper/P1-draft.md:390`, `paper/P3-icbinb-en.md:161`, `review/R1-replication-section-en.md:16`: "the learned verifier's marginal gain over a permuted-verifier placebo is statistically detectable on S1/S3/S4 but 1.2–2.3× below the usefulness threshold". Ratios recomputed from `r1_result.json`: Δ_min/Δ_X = 2.288 / 1.191 / 1.437 (range 1.2–2.3); Δ_min/Δ_placebo = 2.161 / 1.205 / 1.409 (range 1.2–2.2). The 2.3 belongs to Δ_X, not to the XV−placebo gain.
**Fix:** either "…is statistically detectable on S1/S3/S4 but sub-threshold (Δ_placebo 1.2–2.2× below Δ_min; Δ_X 1.2–2.3×)", or keep "1.2–2.3×" only on sentences about Δ_X / the effect vs both controls.

### N5 — MINOR — "below Δ_min" is a point-estimate statement; on S3/S4 the CI upper bounds exceed Δ_min

`r1_result.json`: U_X = 0.01183 (S3), 0.01062 (S4); U_placebo = 0.01165 (S3), 0.01084 (S4) — all > 0.010 (only S1 has U < Δ_min: 0.00669 / 0.00693). P1 App D l.388, P3 l.161 and the replication section say the effect is "statistically positive (lower endpoint > 0) but 1.2–2.3× below Δ_min", which a reader can take as "statistically below". The verdict is unaffected (gate = Δ ≥ 0.010 and L > 0), but the honest reading is "point estimate below Δ_min; the data do not exclude a threshold-level effect on S3/S4".
**Fix:** add one clause, e.g. "(point estimates; on S3/S4 the interval upper bounds exceed Δ_min, so a threshold-level effect is not excluded — hence INCONCLUSIVE, not a negative)".

### N6 — MINOR — half-width band "≈ 0.0004–0.0006" excludes S4

Quoted in `paper/P1-draft.md:388`, `paper/P3-icbinb-en.md:161`, `review/R1-main-results.md:27`, `review/R1-p1-appD-en.md:16`, `review/R1-p3-insert-en.md:1`. Audit `seed_mean` half-widths: S1 0.00053, S3 0.00048, **S4 0.00085** (S2 0.0088).
**Fix:** "half-width ≈ 0.0005–0.001 on S1/S3/S4" (S4 ≈ 0.0009).

### N7 — MINOR — superseded audit file still shipped under the mislabeling name

`audits/parent_r1_xv_placebo_contrast.json` is still on disk (mtime 12:02), tracked in `MANIFEST:123`, and present in `release/p{1,2,3}-supplementary.zip` (1 entry each). It is the pre-rename twin without `contrast_definition`; the deviations row 08:10:00 says "renamed" while a copy was retained. The anonymous archive thus still ships a file whose name asserts "XV−placebo" for a placebo−X contrast.
**Fix:** delete the file (history is in git and the deviations log) or add `contrast_definition` + `superseded_by`; then rebuild MANIFEST and the three zips.

### N8 — MINOR — claim ledger is stale (versions and hashes)

- `results/p1/claim_ledger.json`: `draft_version` = "P1 v0.4.13 / P2 v0.4.10 / P3 v0.4.11" and C14 `protocol_ref` = "… P1 v0.4.13 Appendix D; P3 v0.4.11 Table 6; P2 v0.4.10 limitations #10", while the papers are P1 v0.4.14 / P2 v0.4.11 / P3 v0.4.12. Source: `src/p1_build_claim_ledger.py:259,264`.
- C14 artifact hashes do not match the files on disk: `audits/r1_scripts/deviations.log` recorded `71efca2cac471be5`, actual `ad458af38f80c7aa`; `review/R1-main-results.md` recorded `b64a8d09a1f3ded5`, actual `e2882f09c083064c`.
**Fix:** bump the version strings, then run `make p1_ledger p1_manifest` as the very last step after N1/N3/N7 are applied.

### Observations (no action required)

- "The permuted verifier itself adds nothing over no-verifier" is well supported on S1/S3/S4 (half-width ≤ 0.001); on S2 the CI [−0.01202, +0.00564] is wide, so there it is absence of evidence. A parenthetical "(S2 wide)" would be more precise but is not required.
- `paper/P2-draft.md` (RU source of record) has no counterpart of Limitations #10 and is at v0.4.5; the EN header declares it a condensed derivative.
- `review/R1-p1-appD-en.md` is in sync with P1 Appendix D; `review/R1-p3-insert-en.md:1` is in sync with P3 l.161.
- Version notes: P1 v0.4.14 header l.3 / Status l.371; P2 v0.4.11 header l.3; P3 v0.4.12 history l.5 — all describe the I1/I2 corrections accurately.
