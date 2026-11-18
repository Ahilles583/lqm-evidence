# X8 deviations log (protocol §1: deviations logged BEFORE metrics)

## D1. H_scale p-value direction bug — fixed before final metric computation

The first full run (2026-11-18, 156s wall-clock) computed the one-sided bootstrap
p-value for the clip metric with a single direction `p = P(boot r >= 0)` (H1: r<0),
inherited from the X7 code. The X8 protocol H_scale (§3) instead tests **r>0** at
s=0.01. Using the r<0-direction p-value made both tourism_monthly and m3_monthly
non-significant regardless of data (p=1.0 by construction for positive r), which is
a code defect, not a protocol deviation. The Holm-adjusted H_scale test was
therefore re-implemented with the correct direction `p = P(boot r <= 0)` (H1: r>0)
and the affected p-values/H_scale decision were recomputed from the SAME stored
bootstrap distributions and preds.json (no new sampling, no threshold changes).
Everything else (windows, tools, seeds, verifier import, metrics, MASE, cluster
bootstrap, Holm family of 6 per scale) is unchanged. The bug affected only the
p-value direction in the H_scale branch, and it was caught and logged before the
final x8_results.json used for the report was written.

## D2. Structural NaN in r_nonfloored (constant verifier on the non-floored subset)

At s=100 the imported V_old_real saturates to 0 for every non-floored row on
tourism_monthly / hospital / fred_md (V1 boundedness fails everywhere at raw
scale ~1e5..1e7 > 1e3), and at s=0.01 on m3_monthly the verifier is constant 0.5
inside the subset. Pearson r is undefined when the verifier column is constant
(0 variance) → r_nonfloored = NaN. Reported as NaN (not dropped silently); n for
the subset is reported alongside. This is a structural property of the frozen
absolute-threshold verifier, not a code fix; no imputation.

## D3. core_icl failure-flag increase at s=100 (flagged, kept — as X7 semantics)

At s=100 core_icl predictions exceed `1e6 * max(|ctx|)` on part of the windows
(tourism 630, fred_md 575 rows across 5 seeds; cif_2016 16–27 rows at every
scale, matching X7's known behavior). Failures are recorded in preds.json
(`fail` field) and excluded from correlations only where non-finite, exactly as
in X7. No change to tool code or thresholds.

## D4. Non-finite ODE warnings at extreme scales (benign, handled by X7 code)

At s=100 / s=0.01 the logistic ODE fit emits overflow warnings and LAPACK
DLASCL warnings; X7's run_tool already catches non-finite/exploding outputs and
flags them as failures (recorded, not dropped). No action needed.

## D5. No other deviations

Windows, split, seeds, tools, verifier import (V1=1e3, V2=0.5 absolute, frozen),
metrics (c_clip/c_unclip/non-floored, MASE denominator = mean|qy − mean(sy)|),
cluster bootstrap (2000, cluster = eval-series), Holm-Bonferroni family (6
datasets per scale) — all exactly per protocol. Eval-series check vs X7
preds.json: all 6 datasets match bit-for-bit (logged in run output; check
executed BEFORE any metric per §7). s=1.0 r_clip reproduces X7's pooled
r_clip exactly (diff = 0.0 on all 6 datasets).
