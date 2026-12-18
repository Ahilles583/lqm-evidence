---
license: cc-by-nc-sa-4.0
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
| UCI 321 ElectricityLoadDiagrams20112014 hourly | UCI ML Repository (DOI 10.24432/C58C86) | CC BY 4.0 (may alternatively ship in the main component) |
| FRED series VIXCLS, DGS10, DCOILWTICO, DTWEXBGS | St. Louis Fed / series owner | per-series audit (US gov public domain; VIX © CBOE) — `planning/LICENSE-audit.md` |

Regenerable caches (`feats/preds/tasks`) may be included for convenience; the
canonical regeneration path is `audits/r1_scripts/run_r1.py prepare` from the
raw files above.

## What does NOT ship here

- Frozen choices, result/power/inventory JSON, per-task paired differences
  (`cache_*_d.npz`), all scripts/logs → **main CC BY 4.0 component**
  (`release/p1-supplementary.zip`, Zenodo code deposit, HF evidence repo).
- **Blockchain.com charts: never redistributed anywhere** (terms prohibit);
  local cross-check only, provenance = url + sha256 without the data file.

## Restrictions

NonCommercial use only; in particular no commercial trading activity with
these data or derivatives (owner decision 2026-12-01). ShareAlike applies to
the Binance component. Code and models of the parent repository remain
Apache-2.0.

## Citation

Klishin, S. (2026). LQM R1 NC component: real-domain replication data and
derived artifacts for learned-verifier utility studies. [DOI to be assigned
at deposit creation.]