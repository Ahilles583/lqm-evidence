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
paper/       P1/P2/P3 drafts + related work + figure generators (stdlib SVG)
MANIFEST     sha256 of every shipped file (verify: shasum -a 256 -c MANIFEST)
```

## Reproduce

Requirements: Python 3.11; pinned versions in `requirements.txt`
(numpy 2.4.6, scipy 1.17.1, torch 2.15.0, pyarrow 26.0.1 — pyarrow only for the
OpenML P2-A collect step).

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt   # or: uv pip install -r requirements.txt
make reproduce
```

`make reproduce` re-runs, in order:

1. `p1_metrics` — verifier arms on shipped real preds via `p1_run_replication_v2.py`
   (corrected invariant V_phys_I inside the pipeline; legacy arms guarded bit-for-bit)
2. `p1_ledger` — claim ledger with independent recheck (13 claims, idempotent)
3. `p1_figures` — all paper figures (stdlib SVG, numbers read from shipped JSONs)
4. `p2_check` — tabular denominator artifact check (regenerates data from pinned seeds)
5. `p2a_check` — P2-A parent recheck from shipped per-row preds (deterministic)
6. `x2ts_check` — X2 ts-sensitivity parent recheck from shipped JSON (deterministic)
7. `p3_routing`, `p3_diag`, `p3_cov` — routing-utility criterion + decompositions
8. `verify` — ledger assertions (artifacts present, rechecks match)

`make p1_manifest` rebuilds MANIFEST (excludes MANIFEST itself and reproduce.log); `make verify_manifest` checks every hash against the working tree.
`make p1_collect` is optional full re-collection from raw candles (needs SCREENER_DATA).

### Device policy and bit-for-bit scope

`train_learned` (V_learn head) selects `mps` when available, else `cpu`
(`src/p1_run_replication.py:109`). All shipped numbers were produced on
Apple-Silicon MPS (float32). **Bit-for-bit identity is guaranteed on the same
device class; on a CPU-only machine the V_learn arm may differ in low-order
digits** (torch MPS/CPU kernel differences). All other arms (V_old_real, V_ref,
V_boot, V_phys_I, legacy V_phys) are numpy/scipy-only and device-independent.
Verdict logic does not depend on V_learn.

Raw prediction dumps (`preds_real.json` 22 MB, `g8_preds.json` 20 MB) are
**shipped in-repo**; HF hosting is added at release (no download step exists yet).
P2 and P3 regeneration steps need no external data.

### External data for P1-D1

D1 uses daily candles from the crypto-screener project
(read-only). The collect script expects
`SCREENER_DATA=/path/to/crypto-screener/data`. Asset universe: all assets with
contiguous ≥58-day stretches (53 assets; deviation from planned 60 logged in
`protocols/p1_replication-protocol.md` BEFORE metrics).

## Discipline

- Pre-registration before data; deviations logged before metrics; thresholds never tuned post-hoc.
- Bootstrap CIs (2000 reps, pinned seed 20261117); cluster-robust where windows overlap.
- Post-hoc robustness checks are labeled and never change the pre-registered verdict.
- Cost-adjusted effects; oracle baselines explicitly labeled as oracles.
- Parent rechecks: every critic-wave finding applied to a draft was first
  independently recomputed from shipped artifacts (`audits/parent_*`).

## License

Code: MIT. Data artifacts: CC-BY-4.0.