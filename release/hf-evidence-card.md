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

- Generated artifacts in this deposit: **CC-BY-4.0** (`LICENSE-DATA`), **except the Binance-derived carve-out below**.
- Code: **Apache-2.0** (`LICENSE`).
- Third-party datasets retain upstream licences and attribution requirements —
  see `DATA-SOURCES.md` and `planning/LICENSE-audit.md`.
- **OpenML 505 (Tecator)** may be redistributed only together with the verbatim
  permission note in `planning/tecator-permission-note.txt`, which is included.

### R1 real-domain replication — NC split and Binance §2.4 carve-out

The R1 real-domain utility replication (S1 crypto / S2 macro / S3 energy /
S4 onchain; verdict INCONCLUSIVE ×4) uses third-party data with non-commercial
licences. Per the approved shipping split (option (a), 2026-12-01):

- **Separate NC deposit** (HF dataset repo + separate Zenodo record, not yet
  created): raw Binance Vision klines (**CC BY-NC-SA 4.0**, Vision Dataset Terms
  v1.0 §2.4 extends terms to derivatives), CoinMetrics Community raw series
  (**CC BY-NC 4.0**), UCI 321 (CC BY 4.0). **FRED raw series are NOT redistributed
  anywhere** — FRED Terms §II prohibits ML-training use (disclosed upstream-terms
  conflict for S2); VIXCLS © CBOE "Citation required" (attribution, not
  pre-approval) (decision 2026-12-18, `planning/LICENSE-audit.md` §7.4,
  `release/nc-deposit/LICENSE-FRED`); **B03 (user decision 2026-12-19): S2 is excluded from the public delivery
  entirely** — no S2 caches, frozen choices, run logs or aggregate S2 blocks
  ship (pack-time strip, `not_shipped` marker); historical S2 numbers remain
  cited as a NOT_SHIPPED underpowered descriptor. **B02 (2026-12-21): the S2/FRED
  exclusion is extended to the git history** — all 27 raw S2/FRED paths (caches,
  choices, logs, series HTML, `fred-terms.html`, `release/nc-deposit/LICENSE-FRED`)
  were purged from every commit; aggregate S2 blocks were stripped from historical
  blobs (`tools/s2_strip.py`). The `LICENSE-FRED` decision file is retained locally
  only (gitignored); the terms are cited via the live URL
  https://fred.stlouisfed.org/legal/terms-of-use.
  Attribution: Binance Vision / binance-public-data; Coin Metrics; UCI ML
  Repository dataset 321 (DOI 10.24432/C58C86).
  **Non-commercial use only; no commercial trading activity.**
- **Per-file carve-out in THIS main component** (Binance Vision Terms v1.0
  §2.4/§4.5): `data/r1/cache_S1_seed*_d.npz`, `data/r1/registry.json`
  (`median_quote_volume_2020_2021`), `results/r1/r1_choices_S1_seed*.json`,
  the S1 blocks of `results/r1/q1_inventory.json`, `results/r1/r1_result.json`, `results/r1/q2_power.json`, `audits/parent_r1_placebo_minus_x.json`, `audits/parent_r1_absolute_levels.json` and the pooled S1 statistics (DEEP-VERIFY M06) contain
  statistics calculated from Binance Vision data and are licensed
  **CC BY-NC-SA 4.0**, NOT CC-BY-4.0. Attribution: Binance Vision /
  binance-public-data. They are aggregate statistics, not redistributions of the
  raw series and not reconstructible into it, but §2.4 contractually covers data
  "calculated with" the Datasets, so the conservative NC-SA reading is applied.
  Everything else in this deposit is CC-BY-4.0 / Apache-2.0 as stated.
- **Blockchain.com** cross-check data is **never redistributed** (terms prohibit);
  provenance keeps url + sha256 only.

See `DATA-SOURCES.md` §6, `release/SUPPLEMENTARY-README.md` (Licences) and
`.zenodo.json` notes for the identical carve-out. Archived FRED series-page
HTMLs (embedding observation tables) are excluded from the review ZIPs
(DEEP-VERIFY M07). **B02 (2026-12-21): the FRED terms page itself is also purged
from the git history** (no FRED HTML ships anywhere); the terms are cited via the
live URL https://fred.stlouisfed.org/legal/terms-of-use. B03: the S2 pipeline
trains MLP **and** ridge heads on FRED series; FRED Terms §II prohibit
ML-training use and the right to train / licence S2 derivatives CC BY is
NOT established — **S2 is therefore excluded from the public delivery entirely
(user decision 2026-12-19)**; historical numbers stay cited as a NOT_SHIPPED
underpowered descriptor.

## Ethics note

OpenML 531 (boston) contains a race-related feature criticised in the literature.
Only the `MEDV` target and numeric predictors are used here; the feature
contributes to no reported result. Downstream users should apply the same caution
as the scikit-learn deprecation notice.

## Citation

See `CITATION.cff`. Zenodo DOI: **10.5281/zenodo.25627310** (concept, all versions);
version v1.0.1: **10.5281/zenodo.25627311** — https://doi.org/10.5281/zenodo.25627311