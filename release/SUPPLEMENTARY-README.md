# Anonymized supplementary material

This archive contains the evidence repository for the submission: pre-registered protocols, raw result JSON, recompute scripts, figures and the claim ledger. Author identity is withheld for double-blind review; a permanent public archive with a DOI will be released at publication.

## Reproduce

```
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
make reproduce
```

`make reproduce` recomputes every reported number from the shipped predictions and re-verifies the claim ledger and the sha256 MANIFEST. No network access and no GPU are required.

## Omitted from this archive

Large raw prediction dumps and the R1 raw third-party data are excluded to respect the supplementary size limit and licence terms; they are inputs to optional re-generation scripts, not to `make reproduce`:

- `audits/r1_scripts/dev_S2_v2.log`
- `audits/r1_scripts/fetch_fred.log`
- `audits/r1_scripts/prep_S2.log`
- `data/expansion/beijing.zip`
- `data/expansion/beijing/2A2478DC-8517-4490-9FA7-36F9A7A542BE.JPG`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Aotizhongxin_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Changping_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Dingling_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Dongsi_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Guanyuan_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Gucheng_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Huairou_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Nongzhanguan_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Shunyi_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Tiantan_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Wanliu_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017/PRSA_Data_20130301-20170228/PRSA_Data_Wanshouxigong_20130301-20170228.csv`
- `data/expansion/beijing/PRSA2017_Data_20130301-20170228.zip`
- `data/expansion/beijing/data.csv`
- `data/expansion/beijing/test.csv`
- `data/expansion/bike.zip`
- `data/expansion/bike/Readme.txt`
- `data/expansion/bike/day.csv`
- `data/expansion/bike/hour.csv`
- `data/expansion/provenance.json`
- `data/monash/cif_2016/cif_2016.json`
- `data/monash/fred_md/fred_md.json`
- `data/monash/hospital/hospital.json`
- `data/monash/m3_monthly/m3_monthly.json`
- `data/monash/nn5_daily/nn5_daily.json`
- `data/monash/tourism_monthly/tourism_monthly.json`
- `data/r1/cache_S1_dev_feats.npz`
- `data/r1/cache_S1_dev_preds.npz`
- `data/r1/cache_S1_eval_feats.npz`
- `data/r1/cache_S1_eval_preds.npz`
- `data/r1/cache_S1_train_feats.npz`
- `data/r1/cache_S1_train_labels.npz`
- `data/r1/cache_S1_train_preds.npz`
- `data/r1/cache_S2_seed0_d.npz`
- `data/r1/cache_S2_seed1_d.npz`
- `data/r1/cache_S2_seed2_d.npz`
- `data/r1/cache_S3_dev_feats.npz`
- `data/r1/cache_S3_dev_preds.npz`
- `data/r1/cache_S3_eval_feats.npz`
- `data/r1/cache_S3_eval_preds.npz`
- `data/r1/cache_S3_train_feats.npz`
- `data/r1/cache_S3_train_labels.npz`
- `data/r1/cache_S3_train_preds.npz`
- `data/r1/cache_S4_dev_feats.npz`
- `data/r1/cache_S4_dev_preds.npz`
- `data/r1/cache_S4_eval_feats.npz`
- `data/r1/cache_S4_eval_preds.npz`
- `data/r1/cache_S4_train_feats.npz`
- `data/r1/cache_S4_train_labels.npz`
- `data/r1/cache_S4_train_preds.npz`
- `data/r1/tasks_S1.json.gz`
- `data/r1/tasks_S3.json.gz`
- `data/r1/tasks_S4.json.gz`
- `results/r1/r1_choices_S2_seed0.json`
- `results/r1/r1_choices_S2_seed1.json`
- `results/r1/r1_choices_S2_seed2.json`
- `results/x8/preds.json`

The R1 raw data (Binance Vision, CoinMetrics Community, UCI 321) carries NC/research-only upstream terms and ships as a separate NC-licensed deposit with attribution (`DATA-SOURCES.md` §6); the frozen choices, per-task paired differences (`cache_*_d.npz`) and result JSON under `results/r1/` + `data/r1/` ship here for S1/S3/S4. **S2 (FRED-derived) is excluded entirely (B03, user decision 2026-12-19)**: its per-task caches, frozen choices and run logs are not shipped, and S2 blocks are stripped from the aggregate JSONs at pack time (a top-level `not_shipped` descriptor marks the omission; historical S2 numbers stay cited in the papers as an underpowered descriptor). R1 feats/preds/tasks caches are regenerable from local NC raw data (not shipped; DATA-SOURCES.md §6) via `run_r1.py prepare`. Expansion-study raw inputs (Beijing PM2.5, UCI bike) and Monash raw series are optional re-generation inputs (`src/expansion_q*.py`, `src/x7_download_hf.py`); their result JSON and the Monash provenance MANIFEST ship. blockchain.com cross-check data is never redistributed.

LaTeX build outputs are excluded; paper sources ship as markdown under `paper/`.

## Manifest note (DEEP-VERIFY m03)

The archive-internal `MANIFEST` is rebuilt from the FINAL archive content and verifies with `shasum -a 256 -c MANIFEST` inside the extracted archive. The repo-root `MANIFEST` (not shipped) lists git-ignored/local-only paths and is NOT portable to the archive. `MANIFEST.json` at the archive root is the Monash provenance manifest (dataset hashes), a different artefact.

## Licences

Code: Apache-2.0 (`LICENSE`). Generated data artifacts: CC-BY-4.0 (`LICENSE-DATA`), **except** the R1 S1 per-task paired-difference caches and frozen choices, which carry a per-file CC BY-NC-SA 4.0 carve-out (Binance Vision Terms §2.4/§4.5; DATA-SOURCES.md §6). R1 S1/S4 raw inputs and regenerable caches ship in the separate NC deposit; **no S2 (FRED-derived) artefacts ship here at all** (B03: FRED Terms §II ML-training prohibition — the right to train / licence S2 derivatives CC BY is not established); no raw FRED series anywhere; archived FRED series-page HTMLs (which embed observation tables) are likewise excluded (DEEP-VERIFY M07) — only the FRED terms page ships. Third-party datasets keep their upstream licences and attribution (`DATA-SOURCES.md`); the Tecator permission note (`planning/tecator-permission-note.txt`) must accompany any redistribution of OpenML 505.
