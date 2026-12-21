# DATA-SOURCES — provenance, licences and attribution

Every external dataset shipped in this repository is listed here with its
upstream source, licence and the attribution required for redistribution.
Verification trail (primary sources + fetch dates): `planning/LICENSE-audit.md`.
Machine-readable checksums: `data/p2a/sources.json`,
`data/expansion/provenance.json`, `data/monash/MANIFEST.json`, and the
repository-wide `MANIFEST` (sha256 of every shipped file).

Third-party data is **not** relicensed by this repository. Our own generated
artifacts are CC-BY-4.0 (`LICENSE-DATA`); code is Apache-2.0 (`LICENSE`).

## 1. Tabular regression (P2-A) — `data/p2a/`

| OpenML ID | Name | Target | Licence | Attribution |
|---|---|---|---|---|
| 531 | boston | MEDV | Public | Harrison, D. & Rubinfeld, D.L. (1978). Hedonic housing prices and the demand for clean air. *J. Environ. Econ. Manage.* 5:81-102 |
| 195 | auto_price | price | Public | UCI Machine Learning Repository; donor Jeff Schlimmer (1985) |
| 505 | tecator | fat | Public + permission note | Tecator AB — see mandatory note below |
| 549 | strikes | strike_volume | Public + author permission | Bruce Western, StatLib (1999); "Permission is given by the author to freely use and redistribute these data" |

Source of record: `https://www.openml.org/api/v1/json/data/{531,195,505,549}`.

### Tecator — mandatory condition

Redistribution of `dataset_505.pq` is permitted **only** together with the
verbatim permission statement from Tecator, shipped at
`planning/tecator-permission-note.txt`. Any archive, dataset card or mirror
containing this file must include that note. The data were recorded on a
Tecator Infratec Food and Feed Analyzer (850-1050 nm, Near Infrared
Transmission principle).

### Boston — ethics note (not a licence condition)

OpenML 531 includes a race-related feature (`B`) criticised in the literature.
Only the `MEDV` target and numeric predictors are used in this work; the
feature contributes to no reported result. Downstream users should apply the
same caution as the scikit-learn deprecation notice.

## 2. Air quality / bike sharing (Q0, M1, M4) — `data/expansion/`

| UCI ID | Name | Licence | Attribution |
|---|---|---|---|
| 501 | Beijing Multi-Site Air Quality | CC BY 4.0 | Song Chen. UCI Machine Learning Repository, dataset 501 |
| 275 | Bike Sharing | CC BY 4.0 | Fanaee-T, H. & Gama, J. UCI Machine Learning Repository, dataset 275 |

Licences read from the dataset HTML pages (`https://archive.ics.uci.edu/dataset/501`,
`.../275`); the UCI API does not expose a licence field. Original archive
checksums are pinned in `data/expansion/provenance.json`.

## 3. Monash forecasting series (P1-D2) — `data/monash/`

Six configurations, all **CC BY 4.0**:

`tourism_monthly`, `hospital`, `cif_2016`, `fred_md`, `m3_monthly`, `nn5_daily`.

Attribution: Monash Time Series Forecasting Repository — Godahewa, R.,
Bergmeir, C., Webb, G.I., Hyndman, R.J. & Montero-Manso, P. (2021),
*Monash Time Series Forecasting Archive*, arXiv:2105.06643
(https://arxiv.org/abs/2105.06643 — title verified 2026-11-29).

`nn5_daily` carries no licence field in the HF mirror README; its CC BY 4.0
terms were confirmed on the original Zenodo deposit (record 4656110,
"NN5 Daily Dataset (with Missing Values)"). Per-configuration licences take
precedence over the mirror's repository-level `license: other` tag.

## 4. Crypto daily candles (P1-D1) — NOT shipped

D1 uses daily candles from a separate market-data collection project. Those
raw candles are **not redistributed here**; only derived per-asset metrics and
predictions are shipped (`results/p1/`). To re-collect from your own store, set
`SCREENER_DATA=/path/to/data` and run `make p1_collect` (optional; the shipped
predictions are sufficient for `make reproduce`).

Asset universe: all assets with contiguous >=58-day stretches (53 assets;
deviation from the planned 60 is logged in
`protocols/p1_replication-protocol.md` before any metric was computed).

## 5. Synthetic pools (P1 g0v3, P3, M1, M4) — generated, CC-BY-4.0

Generated deterministically by repository code (`src/train_g0v3.py`,
`data_seed = seed*100 + gidx`). No third-party content. Licence: CC-BY-4.0
(`LICENSE-DATA`).

## 6. R1 real-domain replication — NC component (approved 2026-12-01, option (a))

R1 (`protocols/R1-protocol.md`, frozen 2026-12-01) introduces external data
whose licences are **non-commercial**. Per the user's decision of 2026-12-01
these artifacts are released as a **separate NC component** (HF dataset repo +
Zenodo deposit), never merged into the CC-BY-4.0 component above:

| Source | Raw + derived artefacts | Licence | Attribution |
|---|---|---|---|
| Binance Vision monthly klines (`data.binance.vision`) | raw zips, windows, predictions, labels | **CC BY-NC-SA 4.0** (Vision Dataset Terms v1.0, updated 2026-08-26; §2.4 extends terms to derivative data) | Binance Vision / binance-public-data |
| Coin Metrics Community (API + frozen GitHub CSV archive) | raw series, windows, predictions, labels | **CC BY-NC 4.0** | Coin Metrics |
| UCI 321 ElectricityLoadDiagrams20112014 | raw + derived | CC BY 4.0 (may ship in the main component) | UCI ML Repository, dataset 321, DOI 10.24432/C58C86 |
| FRED series (VIXCLS, DGS10, DCOILWTICO, DTWEXBGS) | **raw NOT redistributed** (FRED Terms §II prohibits ML-training use — a disclosed upstream-terms conflict for the S2 stratum; VIXCLS © CBOE "Citation required", attribution not pre-approval); **B03 (user decision 2026-12-19): NO S2 artefacts ship in the public delivery at all** — aggregate S2 blocks are stripped from shipped aggregate JSONs at pack time (`not_shipped` marker), and `cache_S2_seed*_d.npz` / `r1_choices_S2_seed*.json` / S2 run logs are excluded (FRED Terms §II ML-training prohibition; the right to licence S2 derivatives CC BY is not established); historical S2 numbers remain cited in the papers as a NOT_SHIPPED underpowered descriptor; no raw series anywhere; provenance url+sha256 local only; S2 feats/preds/tasks caches are NOT git-tracked and NOT shipped (untracked 2026-12-18, licenses-critic N4; kept locally, regenerable via `tasks.py S2` + `run_r1.py prepare S2`) | no redistribution (decision 2026-12-18, `planning/LICENSE-audit.md` §7.4, `release/nc-deposit/LICENSE-FRED`) | St. Louis Fed / series owner (cite "Source: … via FRED" if referencing) |
| Blockchain.com charts | **never redistributed** (terms prohibit); local cross-check only, provenance = url + sha256 without the data file | — | — |

Rules: fetch scripts + checksums always ship; NC data and derivatives must not
be used for commercial trading activity; code and our models stay Apache-2.0.

**Status (2026-12-18): R1 fetch executed** (4 105 Binance monthly 1h zips, all
`.CHECKSUM` verified; FRED ×4; UCI 321; CoinMetrics Community ×12 networks;
provenance `data/r1/provenance.json`, registry `data/r1/registry.json`).
Shipping split (option (a), approved):

- **Main CC BY 4.0 component** (`release/p1-supplementary.zip`, Zenodo code
  deposit, HF evidence repo): frozen choices (`results/r1/r1_choices_*.json`),
  result/power/inventory JSON, per-task paired differences
  (`data/r1/cache_*_seed*_d.npz`), all scripts and logs. These are aggregate
  statistics over tool outputs, not redistributions of the raw series.
  **Per-file licence carve-out (Binance Vision Dataset Terms v1.0 §2.4/§4.5,
  data-licences critic F1/F4, option A):** the following five artefact groups
  contain statistics *calculated from* Binance Vision data (S1 stratum; the
  S2 files formerly matched by the wildcard patterns are FRED-derived and
  are NOT part of this carve-out) and are therefore
  licensed **CC BY-NC-SA 4.0**, not CC-BY-4.0 —
  `data/r1/cache_S1_seed*_d.npz`, `data/r1/registry.json`
  (`median_quote_volume_2020_2021`), `results/r1/r1_choices_S1_seed*.json`,
  the S1 block of `results/r1/q1_inventory.json`, the S1 block of
  `results/r1/r1_result.json`, and the S1 blocks of
  `results/r1/q2_power.json`, `audits/parent_r1_placebo_minus_x.json`,
  `audits/parent_r1_absolute_levels.json` and the pooled S1 statistics
  (DEEP-VERIFY M06 — the carve-out list was incomplete). **B03 (user decision
  2026-12-19): the S2 (FRED-derived) stratum is excluded from the public
  delivery entirely** — per-task statistics (`cache_S2_seed*_d.npz`,
  `r1_choices_S2_seed*.json`), frozen choices, run logs and aggregate S2
  blocks are NOT shipped (pack-time strip; top-level `not_shipped` marker in
  the aggregate JSONs). S2 heads are MLP + ridge (not ridge only); FRED
  Terms §II ML-training prohibition applies to both, and the right to train /
  to licence S2 derivatives CC BY is not established — disclosure alone does
  not resolve the conflict, hence exclusion. Historical S2 numbers remain
  cited in the papers as a NOT_SHIPPED underpowered descriptor (INCONCLUSIVE,
  Δ_X = −0.00604); the local repository retains the historical artefacts.
  Attribution: **Binance Vision / binance-public-data**. They are not
  reconstructible into the raw series (28 092 scalars vs ~2.4 M hourly bars;
  ~60 % zero), but §2.4 contractually covers any data "calculated with" the
  Datasets, so the conservative NC-SA reading is applied. **Everything else in
  the archive is CC-BY-4.0 / Apache-2.0 as stated.** The same carve-out is
  mirrored in `release/SUPPLEMENTARY-README.md`, `.zenodo.json` notes and
  `release/hf-evidence-card.md`.
- **Separate NC deposit** (HF dataset repo + separate Zenodo record, NOT yet
  created — accounts are the user's step): `data/r1/raw/` (Binance zips,
  CC BY-NC-SA 4.0), `data/r1/uci321_hourly/` (CC BY 4.0, may alternatively ship
  in the main component), CoinMetrics Community raw series (CC BY-NC 4.0; attribution: Coin Metrics, Inc., https://coinmetrics.io/community-data/), plus
  regenerable feats/preds/tasks caches. **FRED raw series are NOT shipped here
  or anywhere; S2 derived artefacts are likewise NOT shipped in the public
  delivery (B03, 2026-12-19)** (FRED Terms §II ML-training prohibition — disclosed upstream-terms
  conflict for S2; VIXCLS © CBOE "Citation required", attribution not pre-approval;
  decision 2026-12-18, `planning/LICENSE-audit.md` §7.4).
  Required licence files for that deposit: `LICENSE-NC-BINANCE` (CC BY-NC-SA 4.0
  text + attribution + §2.4 notice), `LICENSE-NC-COINMETRICS` (CC BY-NC 4.0 text
  + attribution), `LICENSE-UCI321` (CC BY 4.0 attribution + DOI), `LICENSE-FRED`
  (no-redistribution decision + per-series sha256; **B02, 2026-12-21: this file is
  kept locally only — purged from the git history along with all raw S2/FRED paths;
  the FRED terms are cited via https://fred.stlouisfed.org/legal/terms-of-use**),
  dataset card with
  `license: other` + per-part table stating the split and the never-redistributed
  blockchain.com cross-check.
- **Never shipped anywhere**: blockchain.com data (1 cross-check record;
  provenance = url + sha256 only); FRED raw series (provenance = url + sha256
  + fetched_at local only). Note (DEEP-VERIFY m04): the review ZIPs carry
  FRED provenance records (url/sha256/fetched_at) for auditability; this is
  metadata, not series redistribution — the local-only wording above refers
  to the public-release policy, corrected here for consistency. Archived FRED
  series-page HTMLs (`planning/license-sources/fred-*.html`, embedding
  observation tables) are excluded from the review ZIPs (DEEP-VERIFY M07).
  **B02 (2026-12-21): the FRED terms page and `LICENSE-FRED` are now also purged
  from the git history** (raw S2/FRED exclusion extended to every commit); they
  are kept locally (ignored) for audit only. The FRED terms decision is cited via
  the live URL (https://fred.stlouisfed.org/legal/terms-of-use) and
  `planning/LICENSE-audit.md` §7.4; no FRED file ships in the public delivery.