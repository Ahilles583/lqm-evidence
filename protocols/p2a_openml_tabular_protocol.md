# P2-A protocol — real tabular cross-dataset transfer (OpenML), $0

Status: **FROZEN before any P2-A run** (2026-11-18). Pre-registration discipline: thresholds, splits, metrics and the decision rule are fixed here; any deviation is logged to `results/p2a/deviations.md` BEFORE the affected metric is computed.

## 0. Question

Does the G0v3 transfer finding (joint pretraining beats a matched-capacity specialist on a HELD-OUT family) replicate on REAL tabular regression datasets, with the criterion change (rel-MSE vs mean-naive) that reclassified toy tabular? Toy tabular joint_eq/ridge was 1.8–305x WORSE than ridge; here we test joint vs specialist on real data, no synthetic family generator.

## 1. Data (frozen)

Four OpenML regression datasets, each with a numeric target and >=6 numeric features, >=150 rows (parquet mirror `data.openml.org/datasets/0000/0<id>/dataset_<id>.pq`, HTTP 200 verified 2026-11-18):

| id | name | rows | numeric feats | target |
|---|---|---|---|---|
| 531 | boston | 506 | 11 | MEDV |
| 195 | auto_price | 159 | 14 | price |
| 505 | tecator | 240 | 124 | fat |
| 549 | strikes | 625 | 6 | strike_volume |

Excluded a priori: sensory (546, ordinal features -> 0 numeric), pollen (529, 5 feats <6), cpu (561, target 'class' is classification), election2000 (527, 67 rows <150). Selection is by the row/feature/type rule above, NOT by any outcome.

Preprocessing (fixed, fit on TRAIN only): drop rows with NaN in target or any selected feature; select the first 16 numeric features in schema order (pad with zero columns if <16, so all datasets share n_feat=16 matching ToyLQMv3.tab_embed); standardize each feature and the target to zero mean / unit variance using TRAIN statistics; rows are shuffled with a fixed seed then split 70% train / 15% val / 15% test. No row from val/test influences any fitted statistic.

## 2. Design: leave-one-dataset-out (LODO)

Each dataset is a 'family'. For each held-out dataset C in {boston, auto_price, tecator, strikes}:
- Train arms on the OTHER THREE datasets pooled (their train splits), evaluate on C's TEST split.
- Arms (mirroring G0v3): specialist_C (trained on C's own train split), joint_eq (matched-capacity joint on the other 3, UNK family token), joint_big (2x width joint), joint_eq_cf (conditioned=False ablation), joint_eq_fewshot (joint_eq + 16 support rows from C's train split), naive (train-mean of C, rel-MSE=1 by construction), ridge (closed-form ridge on C's train split, alpha=1.0, the honest classical baseline).
- Model: ToyLQMv3, tabular modality, d_model from capacity_variants() (specialist vs joint_eq matched). AdamW lr=3e-4, wd=0.01, cosine schedule, FAM_DROPOUT=0.25, batch=64, epochs=40, grad-clip 1.0, device MPS.
- 3 seeds (0,1,2) per split; 4 LODO splits => 12 runs per arm. Support k=16 drawn from C train with seed.

## 3. Metric

Primary: rel-MSE = MSE(model on C test) / MSE(C-train-mean on C test), the G0v3 criterion (mean-naive denominator). Lower is better; naive=1. Report per-dataset mean over seeds with 95% series-cluster bootstrap CI (resample test rows within dataset, 2000 reps, seed 20261118). Secondary: joint_eq/specialist_C ratio and joint_eq/ridge ratio per dataset (the criterion-change comparison vs toy).

## 4. Hypotheses & decision rule (frozen thresholds)

- H_transfer: on >=3 of 4 held-out datasets, joint_eq rel-MSE < specialist_C rel-MSE (mean over seeds), AND the paired bootstrap CI of (specialist - joint_eq) excludes 0 on those datasets. Mirrors the G0v3 scoped-GO logic.
- H_classical: joint_eq rel-MSE < ridge rel-MSE on >=3 of 4 datasets (does the pretrained joint beat the honest classical baseline on real data?).
- Verdict TRANSFER-REAL if H_transfer holds; else TRANSFER-NOT-REPLICATED. H_classical reported separately (a positive H_transfer with negative H_classical means 'beats specialist but not ridge' — the toy pattern).
- Multiple comparisons: Holm across the 4 datasets for each hypothesis.

## 5. Honesty guards

No test-row statistic enters training/standardization/support. UNK token on held-out eval (no memorized family id). ridge alpha fixed=1.0, not tuned on test. All numbers written to results/p2a/preds.json + p2a_results.json; parent recomputes independently (audits/parent_p2a_check.py). Deviations logged before metrics. $0: local MPS, no rental.

СТАТУС: ПРОТОКОЛ ЗАМОРОЖЕН (до любого прогона P2-A)
