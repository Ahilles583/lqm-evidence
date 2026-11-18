# Parent check: F4 B0 seed-level t(2) claim

**Date:** 2026-11-18. **Source:** `~/lqm-prototype/results/b0_full.json` (raw per-seed MASE arrays).
**Claim (F4-defend-toy-foundations.md):** seed-level paired t(2): NL +4.74 (p≈0.04), SW +1.74 (n.s.), ODE +3.83 (p≈0.06). Only 1/3 families passes p<0.05.

## Independent recompute (parent, scipy.stats.ttest_1samp on per-seed mean MASE diffs)
Configuration k=32 (the one F4 references; sample-efficiency sweep k∈{4,8,16,32,64}):

| Family | n | seed diffs (knn−icl) | mean | t(2) | p (two-sided) | F4 claim | match |
|---|---|---|---|---|---|---|---|
| NL_k32 | 3 | [−0.0573, −0.0467, −0.0925] | −0.0655 | −4.738 | 0.0418 | +4.74, p≈0.04 | ✓ (magnitude) |
| SW_k32 | 3 | [+0.0031, −0.0319, −0.0339] | −0.0209 | −1.743 | 0.2235 | +1.74, n.s. | ✓ |
| ODE_k32 | 3 | [−0.0862, −0.2345, −0.2168] | −0.1791 | −3.831 | 0.0619 | +3.83, p≈0.06 | ✓ |

Sign convention: diff = knn_mean − icl_mean; negative ⇒ icl_core has LOWER MASE (better). F4 reports the magnitude with "+" framing icl-better. Magnitudes and p-values match to 2 decimals.

## Verdict
**F4 seed-level claim VERIFIED.** All three t(2) statistics reproduce from raw b0_full.json at k=32. Only NL passes p<0.05 (1/3); SW n.s., ODE borderline (p=0.062). F4's interpretation ("на грани, не фатально; n=3 мощность ~0.3") is correct. B0 remains NO-GO by pre-registration (task-paired threshold passed 3/3 but icl does not robustly beat knn); the seed-level caveat is a power limitation, not a fatal flaw. B0 is not a load-bearing element of the pivot (core = fallback).

Note: at other k the picture differs (e.g. ODE_k16 t=−9.92 p=0.010 significant; NL_k4 t=1.33 n.s.) — F4's "1/3" is specific to k=32. This is disclosed, not hidden.

**Artifact:** this file. Raw source unchanged (read-only). No protocol verdict altered.