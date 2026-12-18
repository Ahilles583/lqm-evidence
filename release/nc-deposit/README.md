---
license: other
license_name: lqm-r1-nc-mixed
license_link: LICENSE-NC-BINANCE
license_note: Mixed NC component — Binance Vision CC BY-NC-SA 4.0 (S1) + CoinMetrics Community CC BY-NC 4.0 (S4); see per-file licences below.
task_categories:
- time-series-forecasting
tags:
- lqm
- learned-verifiers
- numerical-tool-orchestration
- replication
- non-commercial
pretty_name: LQM R1 NC component (real-domain replication data)
---

# LQM R1 — NC data component (separate deposit, option (a))

**Status: prepared, NOT yet published.** Accounts (HF dataset repo + separate
Zenodo record) are created by the repository owner; this card and the licence
files ship with that deposit, never merged into the main CC BY 4.0 component.

Companion to the LQM evidence repository (P1/P2/P3 studies on learned
verifiers in numerical tool orchestration). R1 = pre-registered real-domain
utility replication, verdict INCONCLUSIVE in all four strata
(`results/r1/r1_result.json` in the main component).

## What ships here (NC / upstream-licensed raw + derivatives)

| Content | Upstream | Licence |
|---|---|---|
| Binance Vision monthly spot 1h klines, 40 USDT symbols, 2019-08..2026-10 (4 105 ZIPs, `.CHECKSUM` verified) + windows/features/predictions/labels | Binance Vision / binance-public-data | **CC BY-NC-SA 4.0** (Vision Dataset Terms v1.0 §2.4 extends to derivatives) — `LICENSE-NC-BINANCE` |
| Coin Metrics Community daily series, 12 networks (through 2026-11-29) + derivatives | Coin Metrics | **CC BY-NC 4.0** — `LICENSE-NC-COINMETRICS` |
| UCI 321 ElectricityLoadDiagrams20112014 hourly | UCI ML Repository (DOI 10.24432/C58C86), Artur Trindade | **CC BY 4.0** (may alternatively ship in the main component) — `LICENSE-UCI321` |
| FRED series VIXCLS, DGS10, DCOILWTICO, DTWEXBGS | St. Louis Fed / series owner | **NOT REDISTRIBUTED** — FRED Terms §II prohibits ML-training use (disclosed upstream-terms conflict for S2); VIXCLS © CBOE "Citation required" (attribution, not pre-approval). Decision + per-series sha256 in `LICENSE-FRED` and `planning/LICENSE-audit.md` §7.4. Provenance (url+sha256) kept locally for the public release; the review ZIPs carry the provenance records (url/sha256/fetched_at) for auditability — metadata, not series redistribution (DEEP-VERIFY m04). |

### Per-part licence table (front-matter `license: other`)

This deposit is mixed-licence; the single front-matter licence is `other`
(`lqm-r1-nc-mixed`). Each part carries its own licence file:

| Part | Licence | File |
|---|---|---|
| Binance raw + derivatives | CC BY-NC-SA 4.0 | `LICENSE-NC-BINANCE` |
| CoinMetrics raw + derivatives | CC BY-NC 4.0 | `LICENSE-NC-COINMETRICS` |
| UCI 321 raw + derivatives | CC BY 4.0 | `LICENSE-UCI321` |
| FRED | no redistribution (decision) | `LICENSE-FRED` |

Full CC BY-NC-SA 4.0 / CC BY-NC 4.0 / CC BY 4.0 legalcode:
https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode ,
https://creativecommons.org/licenses/by-nc/4.0/legalcode ,
https://creativecommons.org/licenses/by/4.0/legalcode .

Regenerable caches (`feats/preds/tasks`) may be included for convenience for
Binance/CoinMetrics/UCI 321; the canonical regeneration path is
`audits/r1_scripts/run_r1.py prepare` from the raw files above. **S2 (FRED-derived)
feats/preds/tasks caches are excluded and must NOT be added to this deposit**
(`LICENSE-FRED`).

## What does NOT ship here

- Frozen choices, result/power/inventory JSON, per-task paired differences
  (`data/r1/cache_S{1..4}_seed{0,1,2}_d.npz`, 12 files; the S2 ones are
  FRED-derived statistics, the S1/S3/S4 ones Binance/UCI/CoinMetrics-derived),
  all scripts/logs → **main CC BY 4.0 component**
  (`release/p1-supplementary.zip`, Zenodo code deposit, HF evidence repo).
  Note: the Binance-derived artefacts in the main component (five groups
  plus the S1 blocks of q2_power/placebo_minus_x/absolute_levels/pooled
  audits — DEEP-VERIFY M06) carry a per-file CC BY-NC-SA 4.0 carve-out
  (Vision Terms §2.4/§4.5; S1-scoped patterns — the S2 files are NOT
  Binance-derived) — see `DATA-SOURCES.md` §6.
- **FRED raw series (VIXCLS, DGS10, DCOILWTICO, DTWEXBGS): NOT redistributed
  anywhere** — FRED Terms §II prohibits ML-training use (disclosed upstream-terms
  conflict for S2); VIXCLS © CBOE "Citation required" (attribution, not
  pre-approval) (`LICENSE-FRED`, `planning/LICENSE-audit.md` §7.4). S2 remains an
  underpowered descriptor; the aggregate S2 result JSON plus per-task
  derived statistics (paired differences / choices — not the raw series)
  ship in the main component; no raw series anywhere.
- **Blockchain.com charts: never redistributed anywhere** (terms prohibit);
  local cross-check only, provenance = url + sha256 without the data file.

## Restrictions

NonCommercial use only; in particular no commercial trading activity with
these data or derivatives (owner decision 2026-12-01). ShareAlike applies to
the Binance component. FRED data are excluded entirely (see above). Code and
models of the parent repository remain Apache-2.0.

## Citation

The Authors (2026). LQM R1 NC component: real-domain replication data and
derived artifacts for learned-verifier utility studies. [DOI to be assigned
at deposit creation.]