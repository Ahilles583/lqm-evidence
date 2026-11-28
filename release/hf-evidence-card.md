---
license: cc-by-4.0
task_categories:
  - tabular-regression
  - time-series-forecasting
tags:
  - negative-results
  - reproducibility
  - learned-verifiers
  - pre-registration
  - evidence-repository
pretty_name: LQM Evidence Repository
size_categories:
  - 1K<n<10K
---

# LQM Evidence Repository

Protocols, raw artifacts and recompute scripts for three studies on **learned
verifiers** in numerical tool orchestration. Every reported claim maps to a
pre-registered protocol, a raw JSON artifact and an independently written
recompute script.

This is an **evidence** deposit, not a benchmark leaderboard: two of the three
studies report negative or inconclusive results, and the artifacts are shipped
so those verdicts can be re-checked rather than taken on trust.

## What is here

| Path | Contents |
|---|---|
| `protocols/` | Pre-registered protocols with timestamps (thresholds fixed before runs) |
| `results/` | Raw per-task predictions and computed metrics (JSON) |
| `src/` | Metric, ledger and routing code |
| `audits/` | Independent recompute scripts and adversarial critic-wave outputs |
| `paper/` | Paper sources (markdown) and figure generators |
| `MANIFEST` | sha256 over every shipped file |

## Reproduce

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
make reproduce
```

`make reproduce` recomputes every reported number from the shipped predictions,
rebuilds the claim ledger and re-verifies the MANIFEST. No network access and no
GPU required. Verified exit code 0 from a clean extraction of the archive.

## Studies

- **P1 — verifier inversion on real domains.** A boundedness-and-agreement score
  correlates *negatively* with clipped forecast accuracy on two real domains
  (53 crypto assets; 6 Monash configurations). Pre-registered external
  non-replication is reported alongside the confirmation.
- **P2 — scoped cross-domain transfer.** Changing the decision criterion
  reclassifies held-out-family performance; normalization artifacts are
  separated from genuine transfer. Verdict: TRANSFER-NOT-REPLICATED.
- **P3 — predictiveness ≠ utility.** A verifier that predicts correctness well
  does not automatically improve cost-aware routing. Verdict: INCONCLUSIVE.

## Licences and attribution

- Generated artifacts in this deposit: **CC-BY-4.0** (`LICENSE-DATA`).
- Code: **Apache-2.0** (`LICENSE`).
- Third-party datasets retain upstream licences and attribution requirements —
  see `DATA-SOURCES.md` and `planning/LICENSE-audit.md`.
- **OpenML 505 (Tecator)** may be redistributed only together with the verbatim
  permission note in `planning/tecator-permission-note.txt`, which is included.

## Ethics note

OpenML 531 (boston) contains a race-related feature criticised in the literature.
Only the `MEDV` target and numeric predictors are used here; the feature
contributes to no reported result. Downstream users should apply the same caution
as the scikit-learn deprecation notice.

## Citation

See `CITATION.cff`. A Zenodo DOI will be added at release.