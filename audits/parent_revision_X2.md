# Родительская независимая ревизия находок X2 (P2-критик, glm-5.3)

Дата: 2026-11-18. Все проверки выполнены родителем без переиспользования скриптов ребёнка (чтение сырых JSON + собственные пересчёты в execute_code).

## P0-A: sign flip G0v2→G0v3 = смена критерия, не фиксы — ПОДТВЕРЖДЁН

Источник: `~/lqm-prototype/results/g0v2_split{0,1,2}.json` (сырые, найдены X2).
Родительский пересчёт eq/sp по всем записям без NL в held-out:

- timeseries: 1.063 / 1.038 / 1.111 (split0 s0/s1/s2); 1.139 / 1.181 / 1.139 (split2)
- irregular: 1.135 / 1.065 / 1.026 (split0); 1.142 / 1.214 / 1.208 (split2)
- eq/naive на этих записях: 0.795–0.931 (joint_eq уже бил naive в G0v2)

Диапазон 1.026–1.214 ≈ G0v3 (1.06–1.19). Порог G0v3 «eq ≤ 1.2×sp» эти числа проходили бы в G0v2. NO-GO в G0v2 выносился по paired z-значимости. Причинная атрибуция «фиксы артефактов изменили знак вердикта» неверна для ts/irr.

## P0-B: specialist_C in-sample — ПОДТВЕРЖДЁН (дважды)

1. Код: `train_g0v3.py:101` (обучение на всех 400), `:110` (eval на тех же 400). Подтверждено родителем чтением кода (ранее, ревизия X4).
2. Проба X2 (`audits/x2_scripts/x2_probes.json`, родитель сверил значения):
   - honest_spec_split2_s1 (AR): mase_train350 = 0.0060, mase_test50 = 0.0158, sp/ridge(test50) = **1.885**
   - honest_spec_split1_s1 (NL): mase_train350 = 0.0500, mase_test50 = 0.1080, sp/ridge(test50) = **0.180**
   На AR преимущество специалиста над ridge исчезает вне выборки; на NL сохраняется. «9/9 лучше oracle» — in-sample утверждение.

## P0-C: oracle-знаменатель завышает провал — ПОДТВЕРЖДЁН

Источник: `audits/x2_scripts/x2_baselines.json` (X2), родитель пересчитал отношения из полей eq_mase / ridge_cross_mase / floor_gC_mase:
- eq/ridge_cross (честный cross-family ridge): min **1.012**, max **1.988**, все 9 > 1
- eq/floor_gC: 1.35–15.26
- floor_gC MASE: 0.925–1.106 (байесовский предел задачи ≈ naive)
- naive_mse_regen_maxdiff = 0.0 (регенерация знаменателя точна)

«1.8–305×» — против ridge, видящего eval target (ridge_sup16 MASE 0.085–0.12 на AR). Честный разрыв ≤ 2×.

## P1: AR(2)-baseline, fewshot-зонд, RevIN — ПОДТВЕРЖДЕНЫ (частично)

- eq/AR(2) на GO-сплитах (SW/AR), пересчёт из `x2_ar_baselines.json`: ts 0.974–1.164, irr 0.968–1.120. Scoped GO ≈ per-series AR(2).
- ICL-trained probe (`x2_probes.json`): split2_s1 fs 1.747 vs zs 1.303; split1_s1 fs 2.022 vs zs 1.856 — fewshot хуже zero-shot на 2/2 проверенных.
- RevIN 21.5→4.1: из stdout прогона X2 (proc_369ab67369e8), один сплит; сиды 2–3 не завершены (тайм-бюджет) — в статье помечено как незавершённая проба, не как результат.
- «Порог 1.2 внутри CI у 3/4 GO» — принято из отчёта X2 (per-seed разброс виден в g0v3.json), отдельный bootstrap родителя не прогонялся; формулировка в статье осторожная.

## Что применено к P2-draft v0.3

- Заголовок: «artifact-fixed rerun» → «criterion-change reclassification».
- Abstract/intro/вклад: причинная атрибуция sign flip исправлена.
- Новый §3.6 (таблица сырых G0v2 eq/sp), §3.7 (4 оговорки к scoped GO), §4.5 (честные baselines).
- §4.4: п.2–3 переписаны (oracle-знаменатель, in-sample ceiling).
- §5, §7.3: методологический урок — фиксация критерия вердикта.
- Limitations: 8 → 11 пунктов (in-sample specialist, NL-DGP confound, незавершённые пробы X2).
- Аннотация родителя: v0.2 + v0.3.

Формальные вердикты протоколов не изменены: G0v3 scoped GO (ts/irr) / INCONCLUSIVE (tabular); p2_tabular INCONCLUSIVE.

СТАТУС: ЗАВЕРШЁН (ревизия родителя 2026-11-18)
