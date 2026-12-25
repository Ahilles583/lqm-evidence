---
license: cc-by-4.0
task_categories:
  - tabular-regression
  - time-series-forecasting
tags:
  - synthetic
  - numerical-tools
  - learned-verifiers
  - cost-aware-routing
  - pre-registration
pretty_name: LQM Synthetic Pools
size_categories:
  - 1K<n<10K
---

# LQM Synthetic Pools

Deterministically generated synthetic task pools and per-tool prediction dumps
used in the LQM verifier studies. **No third-party content** — everything here is
produced by repository code from fixed seeds, so it can be regenerated exactly.

## Contents

| Artifact | Shape | Generator |
|---|---|---|
| `results/gates/g8_preds.json` | 3 seeds × 6 task families × (100 train + 50 eval) tasks × 6 tools | `src/train_g0v3.py` (data seed = `seed*100 + gidx`) |
| `results/gates/g8_verifiers.json` | Verifier scores and correctness per task/tool | verifier pipeline over `g8_preds.json` |
| `results/gates/g0v3.json` | 27 configurations (9 keys × 3 modalities × 6 arms), 3 seeds, n=400, 40 epochs | `src/train_g0v3.py` |

Tool set and unit costs (as shipped in `g8_preds.json`):

| Tool | Cost |
|---|---|
| `core_icl` | 1 |
| `knn` | 2 |
| `ridge` | 2 |
| `arima` | 5 |
| `gp` | 6 |
| `ode_solver` | 8 |

Modalities: timeseries, irregular, tabular. Task families are held out per
modality for the cross-domain transfer study (P2).

## Regenerate

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
make reproduce
```

Seeds are fixed (`config.seeds = 3`; data seed `seed*100 + gidx`). Determinism
within one machine was confirmed by repeated runs. Training arms use MPS when
available; all verdict-bearing recheck arms are numpy/scipy-only and
device-independent.

## Intended use

Re-checking the reported verifier/routing results, and studying when a verifier
that predicts correctness fails to improve cost-aware tool selection. The pools
are **toy numerical tasks**, not a realistic benchmark; conclusions about
real-world utility should not be drawn from them alone.

## Licence

CC-BY-4.0. Attribution: see `CITATION.cff` in the companion evidence repository.

## Related

Companion deposit: `lqm-evidence` (protocols, real-domain artifacts, claim
ledger, recompute scripts). Archived on Zenodo:
https://doi.org/10.5281/zenodo.25627310 (concept DOI, all versions).