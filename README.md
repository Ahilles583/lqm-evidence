# lqm-evidence

Evidence repository for the LQM research program (Large Quantitative Models).
Companion to three papers:

- **P1** — Verifier inversion in numerical tool orchestration (TMLR target)
- **P2** — Scoped cross-domain transfer and normalization artifacts (G0v2 → G0v3)
- **P3** — When does verification pay off for routing? (predictiveness ≠ utility)

Every claim in the papers maps to a pre-registered protocol, a raw JSON artifact,
and a recompute script (`results/p1/claim_ledger.json`). No claim rests on an
agent self-report: headline numbers were independently recomputed by the
orchestrating researcher from raw predictions.

## Layout

```
protocols/   pre-registrations (fixed BEFORE data collection / runs)
results/     raw metrics JSON + RESULTS.md per experiment
src/         all experiment code (seeds pinned)
audits/      adversarial reviews, deviations logs, independent rechecks
paper/       P1 draft + related work
MANIFEST.json  sha256 of every shipped file
```

## Reproduce

Requirements: Python 3.11, `numpy`, `scipy`, `torch` (MPS or CPU), `statsmodels` optional.

```bash
python -m venv .venv && . .venv/bin/activate
pip install numpy scipy torch
make reproduce
```

`make reproduce` re-runs, in order:

1. `p1_collect` — rebuild real-domain predictions (needs crypto-screener candles; see below)
2. `p1_metrics` — verifier arms on real preds (Run ONCE semantics; thresholds pre-registered)
3. `p1_ledger` — claim ledger with independent recheck
4. `p2_check` — tabular denominator artifact check (regenerates data from pinned seeds)
5. `p3_routing` — routing-utility criterion on G8 pool
6. `p3_diag` — post-hoc within/between-task decomposition

Raw prediction dumps (`preds_real.json` 22 MB, `g8_preds.json` 20 MB) are hosted
on HuggingFace (link added at release); `make reproduce` downloads them if absent.
P2 and P3-regeneration steps need no external data.

### External data for P1-D1

D1 uses daily candles from the crypto-screener project
(`data/candles/*/*_1d.json`, read-only). The collect script expects
`SCREENER_DATA=/path/to/crypto-screener/data`. Asset universe: all assets with
contiguous ≥58-day stretches (53 assets; deviation from planned 60 logged in
`protocols/p1_replication-protocol.md` BEFORE metrics).

## Discipline

- Pre-registration before data; deviations logged before metrics; thresholds never tuned post-hoc.
- Bootstrap CIs (2000 reps, pinned seed 20261117); cluster-robust where windows overlap.
- Post-hoc robustness checks are labeled and never change the pre-registered verdict.
- Cost-adjusted effects; oracle baselines explicitly labeled as oracles.

## License

Code: MIT. Data artifacts: CC-BY-4.0.