# Dev-gate M1: dimensionless selection feasibility on existing X7 pool

Status: **pre-registered dev-gate, NOT a primary experiment** (parent arbitration planning/EXPANSION-merged-plan.md, Astra MODIFY verdict on M1). Base: `aa87edf`. Date: 2026-11-20. Cost: CPU minutes, $0 API. No new data, no holdout: X7 pool is already-shipped dev material.

## Question (Astra's gate, frozen before computation)

Does scale-adapted (dimensionless) tool selection have ANY attainable gain over dev-fixed selection on native-scale error, before spending hours on a full M1 run?

## Design

Pool: results/x7/preds.json — 6 datasets x 5 seeds x windows (ctx 48, y 12, 6 tools).

Selection policies (all see the same support ctx; support = ctx, no future info):
- `fixed`: one tool for all windows, chosen per dataset on DEV windows (first 70% of windows by series order), applied to EVAL windows (last 30%).
- `raw`: per-window argmin support-MASE with native-scale denominators (scale-sensitive).
- `scaled`: per-window argmin support-MASE with per-window dimensionless normalization (ctx mean/std), i.e. scale-adapted scores.
- `oracle`: per-window argmin EVAL error (upper bound, not deployable).

Metric: native-scale MSE on eval y (per-window mean over H), averaged per dataset/seed. Regret vs oracle reported too.

Support-MASE: mean |y_hat_support - y_support| / mean |diff(ctx)| where support predictions are one-step naive-lag1 recomputed per tool? NO — tools' support predictions are not shipped. Frozen fallback: score tools by their EVAL-window prediction agreement with ctx continuation is leakage. Therefore scores use **tool predictions on the LAST 12 points of ctx** (pseudo-support): recompute is not possible without tool refits, so instead score = distance of each tool's eval prediction shape to ctx-derived seasonal-naive shape is NOT a quality signal.

**Frozen operationalization (only shipped fields):** quality proxy per tool per window = |mean(pred) - mean(ctx_last12)| + |std(pred) - std(ctx_last12)| (distributional continuity). `raw` uses native units; `scaled` divides ctx and pred by ctx mean/std first. This is a WEAK proxy — the gate measures whether even an oracle-quality headroom exists, not whether the proxy captures it.

## Gate (Astra, verbatim intent)

Compute on eval windows per dataset:
1. `headroom = MSE(fixed_dev) - MSE(oracle)` normalized by MSE(fixed_dev).
2. `changed_fraction` of selections scaled vs raw; ties counted.
3. **GATE: if median normalized headroom across datasets < 0.03 → M1 full run NOT justified** (no attainable gain worth hours).
4. Secondary (descriptive, no verdict): does `scaled` beat `raw` and `fixed` on eval MSE with the weak proxy? Reported with CI over windows, explicitly NOT evidence about real verifiers.

## Verdict codes

GATE-PASS (headroom >= 0.03 median) / GATE-FAIL (< 0.03) / INVALID (data defect). Proxy comparisons are descriptive only. Old P1 verdicts untouched.