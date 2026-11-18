# X7 — Monash real-data replication of verifier inversion (pre-registration)

Status: PRE-REGISTERED 2026-11-18, BEFORE any X7 data collection or metric computation.
Parent: orchestrating researcher. Executor: subagent (model glm-5.3), read-only on all prior results.

## Motivation

P1 (v0.3) established verifier inversion on two real domains (crypto daily closes D1; Lotka–Volterra D2) with three audit-imposed caveats: (a) inversion is a property of the clipped correctness metric (unclipped 1−MASE: D1 +0.262, D2 +0.003); (b) the boundary claim via LV invariant failed (C5 withdrawn); (c) D1 windows overlap within assets (impact ≈ −0.016 r). X6 proposed external validation on the Monash Time Series Forecasting Archive (30 datasets, 58 variations; Godahewa et al. 2021). This protocol pre-registers that replication and its decision rules.

## Data (fixed before download)

Six Monash datasets, chosen for domain diversity and small size ($0, CPU-only):

| # | Dataset | Zenodo record | Frequency | Series (approx) |
|---|---|---|---|---|
| 1 | tourism_monthly | 4656102 | monthly | 366 |
| 2 | hospital | 4656014 | monthly | 767 |
| 3 | fred_md | 4654833 | monthly | 107 |
| 4 | nn5_daily (with missing) | 4656148 | daily | 111 |
| 5 | cif_2016_12 | 4656222* | monthly | 72 |
| 6 | m3_monthly | 4656298 | monthly | 1428 |

*cif_2016_12 record id must be resolved from forecastingdata.org at download time; if a record id cannot be verified against the live page, substitute the next small monthly dataset from the archive table and log the substitution in deviations BEFORE computing any metric. Record ids above come from the HF monash_tsf loader table [snippet]; the executor MUST verify each id resolves to the named dataset zip before use (one retry per source, then substitute+log).

Download: `https://zenodo.org/record/<id>/files/<name>_dataset.zip`, unzip to `~/lqm-evidence/data/monash/<name>/`. SHA-256 of each zip logged to `data/monash/MANIFEST.json`. No other datasets may be added post hoc.

## Task construction (fixed)

Per dataset: up to 60 series (if more, take the first 60 in file order; log actual count). Per series: rolling-origin windows, context L=48 (or L=min(48, len//3) for short series; series shorter than 24 points are skipped and logged), horizon H=12 (H=6 for yearly-like short series). Stride = H (NON-OVERLAPPING evaluation windows — fixes the X4-01 defect by design). Support for learned verifier: separate series from the same dataset (train/test split BY SERIES, 70/30, seed 20261118); no window may share a series across support and eval.

## Tools (fixed, same six as G8 where applicable)

`arima` (AR(p), p≤3, OLS), `ridge` (lag features), `knn` (lag-window kNN), `gp` (RBF kernel ridge proxy), `ode_solver` (logistic-growth fit), `core_icl` (nearest-analog from support series). All fit on the context window only. Failures (non-finite, explosion >1e6×context scale) recorded as failures, not dropped.

## Verifiers (fixed)

- V_old_real = 0.5·V1 + 0.5·V2 (boundedness + cross-tool agreement), exactly as `g8_verifiers.py` (import, do not reimplement).
- V_ref = reference-model residual score (arima p=3), as in P1.
- V_learn: trained on support-series windows only (series-disjoint), features as in P1 minus any tool-identity flags (X3 leak fix: NO reference==tool bit-exact channel; reference model must differ from all six tools — use AR(p=5) as reference).

## Correctness metrics (BOTH pre-registered, primary = clipped)

- c_clip = clip(1 − MASE, 0, 1) (MASE denominator: seasonal-naive m=12 for monthly, m=7 for daily; in-sample naive on context).
- c_unclip = 1 − MASE (unbounded below).
Primary endpoint uses c_clip (continuity with P1); c_unclip is the co-primary sensitivity endpoint (X1 P0-2). Both are reported for every dataset; no metric may be swapped after seeing results.

## Hypotheses and decision rules (fixed)

Per dataset d, per metric m: r(d,m) = mean over 5 seeds of Pearson(V_old_real, c_m) across eval windows (pooled across series within dataset). Bootstrap 2000 resamples, seed 20261118, resampling unit = SERIES (cluster bootstrap — series are independent, windows within series are not).

- H1 (inversion replicates): ≥4/6 datasets have r(d,clip) < 0 with 95% series-cluster CI excluding 0 → INVERSION-REPLICATES.
- H0 (no inversion): ≥4/6 datasets have CI including 0 or r > 0 → INVERSION-NOT-REPLICATED.
- Otherwise → MIXED (report per-dataset table; no global claim).
- Metric sensitivity: report sign(r(d,unclip)) for all 6; if ≥3/6 flip sign vs clipped, the paper must state inversion is metric-scoped (already in P1 v0.3; this quantifies external generality).
- V_learn control: report r(V_learn, c_clip) per dataset; expected positive (sanity).
- Multiple comparisons: 6 datasets × 2 metrics = 12 tests; Holm-Bonferroni on the 6 primary (clipped) CIs at α=0.05. Decision rule H1/H0 uses Holm-adjusted CIs.

## Deviations log

`results/x7/deviations.md` — any substitution, skipped series, failed download, or parameter fallback logged BEFORE metrics. Empty file created at protocol freeze.

## Outputs

- `data/monash/MANIFEST.json` (urls, sha256, bytes, download timestamps)
- `results/x7/preds.json` (raw per-window tool predictions, verifier scores, correctness both metrics, seeds)
- `results/x7/x7_results.json` (per-dataset r, CIs, Holm-adjusted, verdict)
- `results/x7/deviations.md`
- Report: `Vault/LQM-Research/review/X7-monash-results.md` (RU, ≤2500 words, footer СТАТУС: ЗАВЕРШЁН, all numbers from files)

## Budget

$0 (public data, CPU). Time cap for executor: 90 min wall; if a dataset's tool fits exceed 10 min, reduce to 30 series and log. No GPU, no paid APIs.

## Freeze

This file is the protocol. Executor may not change thresholds, metrics, tools, or decision rules. Parent will independently recompute headline r from preds.json with a separate implementation before any claim enters P1 v0.4.

СТАТУС: PRE-REGISTERED (2026-11-18)
