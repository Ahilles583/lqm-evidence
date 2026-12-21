# R1 data & licences critic review (glm-5.4)

- Repo: `.`, HEAD `a9c4402` (2026-12-18 11:35 +05)
- Reviewer: data-licences critic, READ-ONLY (this file is the only write)
- Scope: R1 real-domain replication component before public release
- Licence sources verified against primary sources on 2026-12-18 (see §Checks passed); unavailable items marked `[unverified]`

## Verdict

**PASS WITH FIXES — publishable after 4 MAJOR fixes; no BLOCKER.**

The shipping split (main CC-BY-4.0 component vs. separate NC deposit) is internally consistent across `DATA-SOURCES.md` §6, `.zenodo.json`, `release/nc-deposit/` and the archive. The NC raw data is absent from `p1-supplementary.zip`, the archive carries no secrets or absolute paths, and the upstream licences claimed for Binance, Coin Metrics and UCI 321 are confirmed verbatim from the primary sources. What remains are documentation and packaging defects: the "conservative reading" of Binance §2.4 that §6 says is disclosed in `SUPPLEMENTARY-README.md` is not there; the HF evidence card does not mention R1 at all; the NC deposit is missing a FRED decision and a licence/attribution file for UCI 321; and the NC deposit README references `planning/LICENSE-audit.md` as the audit trail for R1 although that file has no R1 section.

Findings: **0 BLOCKER, 4 MAJOR, 5 MINOR, 2 NIT.**

## Findings

| # | Sev | Area | Finding |
|---|---|---|---|
| F1 | MAJOR | (5),(6) | `DATA-SOURCES.md` §6 claims the conservative NC-SA reading of Binance §2.4 is "disclosed in `release/SUPPLEMENTARY-README.md`"; the README contains no such disclosure (0 hits for `NC-SA`, `§2.4`, `derivative`, `conservative`). The shipped archive therefore carries Binance-derived statistics under a blanket "Generated data artifacts: CC-BY-4.0" statement with no carve-out. |
| F2 | MAJOR | (1) | `release/hf-evidence-card.md` (the card for the main HF repo) has no R1 section: 0 mentions of R1, Binance, CoinMetrics or NC. It states only CC-BY-4.0 / Apache-2.0. `.zenodo.json` was updated; the HF card was not. |
| F3 | MAJOR | (4) | NC deposit licence set is incomplete: (a) FRED ×4 series listed in `release/nc-deposit/README.md` as "per-series audit — `planning/LICENSE-audit.md`" but no audit result exists and no FRED licence/attribution file exists; (b) UCI 321 is listed with CC BY 4.0 but has no `LICENSE-UCI321` / attribution file in `release/nc-deposit/`; (c) `planning/LICENSE-audit.md` has no R1 section (last commit 2026-11-20, pre-dates the R1 fetch), yet both NC licence files cite it as the archive of the Binance/CoinMetrics terms "fetched 2026-12-01" — an unverifiable citation. |
| F4 | MAJOR | (6) | Shipped artefacts in the main component are **not** free of Binance-derived content: `data/r1/registry.json` publishes `median_quote_volume_2020_2021` per symbol (a statistic computed over ~17.5k hourly Binance volumes per symbol, 85 symbols), `results/r1/q1_inventory.json` publishes per-symbol hour counts/coverage, and `choices`/`d.npz` are deterministic functions of Binance window values (see analysis below). Under Binance §2.4 these are "data derived from, calculated with, or extracted from the Datasets". The project's position that they are "aggregate statistics … not redistributions of the raw series" is defensible for `d.npz`/`delta` but is not supported by any quoted licence text and is not stated in the archive itself. |
| F5 | MINOR | (4) | `release/nc-deposit/README.md` YAML front-matter declares `license: cc-by-nc-sa-4.0` for the whole deposit, but the deposit is mixed: Coin Metrics part is CC BY-NC 4.0 (no SA), UCI 321 part is CC BY 4.0. HF expects `license: other` + per-part list for mixed repos (the repo's own P1 audit says so). |
| F6 | MINOR | (3) | `provenance.json` Binance entries lack `attribution` (present for CoinMetrics/UCI/FRED-less); `license` strings are `CC-BY-NC-SA-4.0` style (hyphenated), while `.zenodo.json`/DATA-SOURCES use `cc-by-4.0` / `CC BY-NC-SA 4.0` — three spellings across the repo. Machine readers may not match them. |
| F7 | MINOR | (2) | `MANIFEST.json` inside the archive is the repo-level manifest (177 entries) and lists 10 files that are not in the archive (`.DS_Store`, 6 Monash JSONs, …) and omits 355 files that are. The archive-internal `MANIFEST` (523 entries, verified 0 mismatches) is correct, but two manifests with different coverage under near-identical names is a reproducibility trap. |
| F8 | MINOR | (5) | `SUPPLEMENTARY-README.md` "Omitted" section says the R1 raw data is excluded "to respect the supplementary size limit and licence terms". The 4 105 Binance zips (~? see note) are excluded for licence reasons, not size; conflating the two weakens the licence rationale. |
| F9 | MINOR | (6) | `eval_task_ids` in every `r1_choices_*.json` exposes `(series, start_timestamp, cluster)` for 28 092 S1 tasks: this identifies exactly which Binance hourly windows were evaluated. It is metadata, not market data, but under the conservative reading it is "data extracted from the Datasets". |
| F10 | NIT | (4) | `LICENSE-NC-BINANCE` says terms were "fetched and archived 2026-12-01"; the GitHub history of `TERMS_AND_CONDITIONS.md` shows the file was added 2026-09-30 and last changed 2026-10-16 — the "Last Updated: August 26, 2026" in the document is self-consistent, but no archived copy exists in the repo to prove what was read on 2026-12-01. |
| F11 | NIT | (1) | `.zenodo.json` `license: cc-by-4.0` with NC content described in `notes` is acceptable for Zenodo (notes are free text), but Zenodo's licence field is what is indexed; the NC-split statement should also go into `description` so it is visible in the record page without opening notes. |

### Detail: (6) Are `d.npz` / choices "derivatives" under Binance §2.4?

**Primary-source text (Binance Vision Dataset Terms v1.0, `TERMS_AND_CONDITIONS.md` in `binance/binance-public-data`, fetched 2026-12-18):**

> **2.4.** Use of any data derived from, calculated with, or extracted from the Datasets (including charts, models, and derivative analytical indicators) is strictly governed by these Vision Dataset Terms.
>
> **3.1.** Datasets are provided to you under the Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International Public License ("CC BY-NC-SA 4.0"), incorporated herein by reference, except where specifically designated otherwise.
>
> **4.5.** You shall ensure that any redistributed derivative work based on the Datasets provides appropriate attribution to Binance Vision and remains licensed under the identical CC BY-NC-SA 4.0 terms.

**What the shipped files contain (verified by loading from the archive):**

- `cache_S{1..4}_seed{0..2}_d.npz`: arrays `d_X`, `d_placebo`, `clusters`. `d_X[i] = corr(preds[i, choice_XV[i]], qz_i, z_i) − corr(preds[i, choice_X[i]], qz_i, z_i)`, where `corr = clip(1 − MASE, 0, 1)`, `MASE = |pred − qy| / |qy − mean(sy)|`, `qy` = realised Binance query values (z-scored), `sy` = support window values. Source: `audits/r1_scripts/run_r1.py:333-354`, `src/train_b2.py:77-80`. For S1: 28 092 values, 11 266 distinct, 59.9 % exactly 0 (tasks where XV and X chose the same tool).
- `r1_choices_*.json`: tool indices chosen (integers 0–5), verifier `tool_scores` (model outputs, range −484…1349), `spend`, `eval_task_ids` (series + window start + week), `d_by_cluster` (means per ISO week), `delta`. No OHLCV fields (0 hits for `open/high/low/close/volume`).
- `r1_result.json`: deltas, cluster-bootstrap CIs, verdicts. Purely aggregate.
- `registry.json`: `median_quote_volume_2020_2021` per symbol — a single number per symbol computed from Binance quote volumes.

**Assessment.**

1. **CC BY-NC-SA 4.0 "Adapted Material" test** (legalcode: "material … derived from or based upon the Licensed Material and in which the Licensed Material is translated, altered, arranged, transformed, or otherwise modified in a manner requiring permission under the Copyright and Similar Rights held by the Licensor"). Market price series are arguably facts (not copyrightable in most jurisdictions), so a strict copyright-law answer would be "no Adapted Material at all". The project should **not** rely on that: Binance §2.4 is a contractual term that applies on download ("you will be deemed to have agreed", §1.4) and is deliberately broader than copyright — it covers any data "calculated with" the Datasets, "including … models".

2. **By §2.4's own wording**, `d.npz` and `delta` are "data calculated with the Datasets". They are not raw series and not reconstructible into them (28 092 scalars vs ~2.4 M hourly bars; ~60 % are zero; inversion would need the 6 tool predictions and the query values, neither of which ships). So the *risk* is low in practice, but the *category* is squarely what §2.4 names. Calling them "not redistributions of the raw series" is true; calling them "not derived data" under §2.4 is not.

3. **What actually protects the main component** is not an argument that the files are non-derivative; it is that §2.4 + §4.5 require (a) NC use, (b) attribution to Binance Vision, (c) SA on redistributed derivative works. A CC-BY-4.0 artefact that embeds Binance-derived statistics is, on the conservative reading, a derivative work licensed under a *different* licence — which §4.5 forbids ("remains licensed under the identical CC BY-NC-SA 4.0 terms"). There is no de-minimis clause.

4. **Conclusion.** The shipped `d.npz`, `delta`, `registry.json` volume medians and `q1_inventory.json` coverage counts are Binance-derived data within the meaning of §2.4. They cannot be relabelled CC-BY-4.0 without contradicting §4.5. Two consistent resolutions exist:
   - **(A) Recommended:** add an explicit per-file licence carve-out to `SUPPLEMENTARY-README.md`, `DATA-SOURCES.md` §6, `.zenodo.json` notes and the HF card: "`data/r1/cache_*_d.npz`, `data/r1/registry.json`, `results/r1/r1_choices_*.json`, `results/r1/q1_inventory.json` and `results/r1/r1_result.json` contain statistics calculated from Binance Vision data and are licensed CC BY-NC-SA 4.0 (Binance Vision Dataset Terms v1.0 §2.4/§4.5); attribution: Binance Vision / binance-public-data. Everything else in this archive is CC-BY-4.0 / Apache-2.0 as stated." This keeps the main component free of raw NC data while honouring §4.5 for the derivatives it does contain.
   - **(B) Alternative:** move those five groups into the NC deposit and ship in the main component only the protocol, scripts, and `r1_result.json` re-expressed without per-task detail (debatable whether even deltas escape §2.4). Higher cost, no clear licence gain over (A).

   Option (A) is consistent with the user's decision (variant (a)) and with the NC deposit README, which already says the paired-difference caches ship in the main component; it only requires that the main component *say* they are NC-SA.

### Detail: (4) NC deposit licence files — assessment of what exists

`release/nc-deposit/` exists (untracked at review time, `?? release/nc-deposit/` not shown in `git status` short because parent dir listed; files present on disk, mtime 11:29):

| File | Content | Verdict |
|---|---|---|
| `LICENSE-NC-BINANCE` | CC BY-NC-SA 4.0 declaration, §2.4 notice, attribution, upstream URL, "no commercial trading" restriction | **Correct and complete** for the Binance part. Quotes v1.0 "updated 2026-08-26" — matches the primary source. |
| `LICENSE-NC-COINMETRICS` | CC BY-NC 4.0 declaration, attribution, upstream URL | **Correct and complete** for the Coin Metrics part. |
| `README.md` | HF dataset card: split table, "NOT yet published", never-shipped list, citation | **Correct on split**; defects F5 (single licence in front-matter), F3 (FRED/UCI rows lack backing files). |

Missing, concretely, for a publishable NC deposit:

1. `LICENSE-FRED` (or fold into README): per-series outcome for VIXCLS (© CBOE, "reprinted with permission" per FRED), DGS10 / DCOILWTICO / DTWEXBGS (US-government series, public domain, but FRED terms of use are the governing text and were not retrievable today — `[unverified]`). Right now the deposit cannot be published with FRED because no decision is recorded.
2. `LICENSE-UCI321` (or fold into README): CC BY 4.0 attribution text — "Artur Trindade, ElectricityLoadDiagrams20112014, UCI ML Repository, DOI 10.24432/C58C86, CC BY 4.0". The licence is confirmed from the UCI page; only the attribution file is missing.
3. A full CC BY-NC-SA 4.0 and CC BY-NC 4.0 legalcode copy (or an unambiguous link) inside the deposit — the current files link to creativecommons.org, which is acceptable, but HF/Zenodo reviewers look for the text in-repo.
4. Fix F3(c): add an R1 section to `planning/LICENSE-audit.md` (or a new `planning/LICENSE-audit-R1.md`) recording: terms URL, fetch date, version string, sha256 of the terms file as fetched, and the decision per source. Without it the "see planning/LICENSE-audit.md" pointer in both licence files is a dead reference.

## Checks passed

- **HEAD**: `a9c4402` (2026-12-18 11:35:49 +05). Working tree: only untracked `data/r1/raw/`, `data/r1/uci321_hourly/` (expected; both are excluded from the archive and from the repo).
- **(1) Consistency DATA-SOURCES §6 ↔ .zenodo.json ↔ nc-deposit**: all three state the same split; Binance = CC BY-NC-SA 4.0 incl. derivatives (§2.4), Coin Metrics = CC BY-NC 4.0, UCI 321 = CC BY 4.0, blockchain.com = never redistributed. `.zenodo.json` notes carry the NC-split sentence. No absolute paths or author handle leaks in `.zenodo.json`.
- **(2) Archive `release/p1-supplementary.zip`** (56 985 472 B, 524 entries, `testzip()` clean):
  - `data/r1/raw/**` = 0 files; `data/r1/uci321_hourly/**` = 0 files; `data/r1/tasks_*` = 0; `cache_S*_train/dev/eval_*` = 0.
  - Contains: 12 × `r1_choices_*.json`, 12 × `cache_S*_seed*_d.npz`, `r1_result.json`, `q1_power.json`, `q1_inventory.json`, `provenance.json`, `registry.json`, `R1-protocol.md`, `run_r1.py`, `tasks.py`, `recheck.py`, logs.
  - Secrets scan over every member (api keys, bearer, `sk-`, `ghp_`, `hf_`, private key blocks, AWS key IDs, password/token assignments): **0 hits**. Identity scan (`<home-dir>/<name>`, `/home/`, personal handle, noreply email): **0 hits**. The only absolute-path hit is `<home-dir>/` as a literal placeholder in `planning/ARCH-CLOSE-briefing.md` (an instruction "don't print <home-dir>/ … paths in reports") — not a leak.
  - `release/` itself is not in the archive (`EXCLUDE_PREFIXES` contains `"release/"`), so `nc-deposit/`, `hf-*-card.md` and `SUPPLEMENTARY-README.md` ship separately — consistent with the parent's note (5). The README does not claim otherwise.
  - Archive-internal `MANIFEST`: 523 entries, **0 hash mismatches**, member set identical to `namelist − {MANIFEST}`. (Repo-level `MANIFEST.json` inside the archive is stale relative to the archive — F7.)
- **(3) provenance.json / registry.json**:
  - `provenance.json`: 4 143 sources, **100 % have** `url`, `sha256` (64 hex), `fetched_at` (2026-11-30T19:50Z…22:08Z), `license`. Breakdown: 4 105 Binance (`CC-BY-NC-SA-4.0`), 32 CoinMetrics (`CC-BY-NC-4.0`), 4 FRED (`per-series (audit before release)`), 1 UCI (`CC-BY-4.0`, attribution + DOI), 1 blockchain.com (`NO-REDISTRIBUTION`, `redistribute: false`). `protocol_sha256`, `frozen_at`, `base_rev`, `user_decisions` (incl. `nc_license: option (a) 2026-12-01`), script sha256s present. Complete except Binance `attribution` (F6).
  - `registry.json`: rule, `frozen_at`, `protocol_sha256`, `top40` (40), `ranked` (85), `excluded` (691 with reasons). Complete for its purpose. Note it publishes Binance-derived volume medians (F4).
- **(4) Primary-source licence verification** (all fetched 2026-12-18):
  - Binance: `https://raw.githubusercontent.com/binance/binance-public-data/master/TERMS_AND_CONDITIONS.md` — HTTP 200, "Version 1.0, Last Updated: August 26, 2026"; §2.4, §3.1, §4.5 quoted above. `https://www.binance.com/en/legal/data-terms` returns 202 to curl and 403 to the extractor; the GitHub copy is the same document the data portal links to and is treated as primary.
  - Coin Metrics: `https://raw.githubusercontent.com/coinmetrics/data/master/README.md` ("Data is made available under the CC BY-NC 4.0 license") and `…/LICENSE` ("This work by Coin Metrics, Inc is licensed under the Creative Commons Attribution-NonCommercial 4.0 International License"). `https://coinmetrics.io/community-data/` returns 403 to non-browser clients `[unverified directly]`, but the repo LICENSE is Coin Metrics' own publication.
  - UCI 321: `https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014` — HTTP 200, "licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license", DOI 10.24432/C58C86. **Confirmed.**
  - UCI 360 Air Quality: page HTTP 200, **CC BY 4.0** (not "research-only" as the task brief supposed). It is **not used in R1** (0 references in `audits/r1_scripts/`, `src/r1_*.py`, `protocols/R1-protocol.md`; the only `360` hits are millisecond constants). The Air Quality dataset actually used by the repo is UCI 501 Beijing Multi-Site (DATA-SOURCES §2, CC BY 4.0). The brief's "research-only" assumption is wrong and should not be propagated; no action needed because 360 is not shipped.
  - blockchain.com: `https://blockchain.com/legal/api-terms` (via search index) — "You shall not … provide the Blockchain Content … to any third parties", "shall not commercialize … copy, store or cache the Blockchain Content". The repo's "never redistributed" rule is correct and enforced (0 files in archive, provenance keeps url + sha256 only).
  - FRED terms of use: `fred.stlouisfed.org/legal/terms-of-use` unreachable from this environment (HTTP 000) — `[unverified]`. VIXCLS page notes "Reprinted with permission … Chicago Board Options Exchange" (search snippet). See F3.
- **(5) SUPPLEMENTARY-README**: "Omitted" section lists every excluded path (Binance zips, CoinMetrics JSONs, FRED CSVs, UCI zip + 370 hourly JSONs, caches, blockchain.com file) and states why (size + licence). "Licences" section names Apache-2.0 / CC-BY-4.0 / upstream licences / Tecator note. Correct on *what* is excluded; defects F1 (no §2.4 disclosure) and F8 (size vs licence conflation).

## Bottom line

At HEAD `a9c4402` the R1 licence architecture is sound and the archive is clean of raw NC data, secrets and paths. The four MAJOR items are all documentation/packaging, fixable without touching data or code:

1. **F1/F4** — write the §2.4 carve-out (option A above) into `SUPPLEMENTARY-README.md`, `DATA-SOURCES.md` §6, `.zenodo.json` and the HF card, or move the five Binance-derived artefact groups into the NC deposit.
2. **F2** — add an R1/NC paragraph to `release/hf-evidence-card.md` mirroring `.zenodo.json` notes.
3. **F3** — add FRED decision + `LICENSE-UCI321` attribution to `release/nc-deposit/`; create an R1 section in `planning/LICENSE-audit.md` so the licence files' pointer resolves.
4. **F5** — change the NC card front-matter to `license: other` with a per-part table.

Until F1 is fixed, the main component's blanket "CC-BY-4.0" claim is contradicted by Binance §4.5 for the five Binance-derived artefact groups it ships; this is the one item that should block the Zenodo/HF publish button.
