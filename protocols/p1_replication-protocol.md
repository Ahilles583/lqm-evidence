# P1-replication protocol (предрегистрация)

Зафиксирован: 2026-11-17, ДО сбора реальных данных и ДО любых прогонов.
Основание: `LQM-Research/06-My-Solutions-and-Publication-Plan.md` §2 P1, условие F6 §6.2.
Цель: проверить, воспроизводится ли verifier-inversion (B3/G8: V_old_real r=−0.158±0.029 на синтетике) на РЕАЛЬНЫХ доменах, и найти границу эффекта (physical-invariant verifier).

## Домены (2 реальных, $0, локально)
- **D1 — реальные финансовые дневные ряды:** все активы screener с непрерывными участками ≥58 дней (фактически 60, приоритет binance>bybit>okx, dedup по base). Задача: support = 32 последовательных дневных close, query = следующие 16 дней; стартовые позиции выбираются rng(seed) без повторов (окна могут перекрываться). y стандартизуется по support (как в G8). Ground truth = фактические close.
- **D2 — реальные ODE-траектории (Lotka–Volterra, высокоточная интеграция):** 300 train / 150 eval задач на сид, параметры a∈[0.5,1.5], b∈[0.1,0.5], prey0∈[0.5,2], predator0∈[0.5,2] (rng per seed), predator-динамика c=0.8, d=0.4 фиксирована; solve_ivp RK45 rtol=1e-9 atol=1e-12, t∈[0,4] равномерно 48 точек, наблюдения prey с шумом N(0,0.02), clip≥1e-3. Support = 32 точки (t≤2), query = 16 точек (t>2). Ground truth query = noisy obs (реалистично); noiseless траектории сохраняются в meta для V_phys. Физический инвариант LV: H = b·prey − ln(prey) + a·pred − ln(pred) сохраняется вдоль истинной траектории.

## Тулзы (5, без core_icl — нет претрейна на реальных доменах, $0)
knn(k=5), ridge(lam=1), gp(rbf ls=1), arima(p=3), ode_solver (logistic-fit dy/dt≈a·y−b·y², как в b2_tools). Для D2 добавляется **lv_solver** — 6-й тулз: фит a,b по support prey finite-differences (logistic surrogate), predator-динамика c=0.8,d=0.4 фиксирована (тулз не имеет доступа к predator-наблюдениям), solve_ivp 2-species rtol=1e-6. Все тулзы работают в стандартизованном-y пространстве; ode_solver фитится в исходном пространстве и обратно стандартизуется (правило фиксируется здесь).

## Верификаторы (arms)
- **V_old_real** — точно как `g8_verifiers.py:69–81` (0.5·V1_bounded + 0.5·V2_agreement), на реальных предсказаниях.
- **V_ref** — reference-model residual (AR(3) для обоих доменов — оба time-indexed), как в G8.
- **V_boot** — bootstrap uncertainty (B=8, knn/ridge resample), как в G8.
- **V_learn** — learned MLP-verifier на нециклических признаках (task feats + tool one-hot + signals + pred-stats), epochs=400, как в G8. Признаки НЕ содержат correctness/qy. Обучается per-domain per-seed на train, eval на eval.
- **V_phys (только D2)** — инвариант-верификатор: для каждого тулза восстанавливаем pred-траекторию prey (raw), predator-траекторию берём из meta (истинная, известна тулзу только через support-фит — фиксируем: V_phys использует meta.pred_true как «наблюдаемый predator», это oracle-компонент, помечается в limitations), интегрируем H вдоль (prey_pred, pred_true) с параметрами a,b из meta и меряем дрейф: score = −mean|H(t) − H_support_mean| / scale, scale = std(H_support)+1e-6. Ground truth prey в score НЕ входит; predator — oracle (ограничение честно записать).

## Метрики и пороги (предрегистрированы, не менять post-hoc)
- correctness = clip(1−MASE,0,1), MASE base = mean|qy−mean(sy)| (как G8).
- Per-arm: pooled Pearson r(score, correctness) на EVAL + per-family/per-tool breakdown; corr|fail vs corr|pass (fail = correctness<0.5).
- **INVERSION-CONFIRMED** на домене: V_old_real pooled r < −0.1 (p<0.05) И |corr|fail| > |corr|pass| (механизм).
- **INVERSION-REFUTED** на домене: V_old_real pooled r > +0.1.
- Промежуточное (−0.1≤r≤+0.1) → INCONCLUSIVE на домене.
- **BOUNDARY-CLAIM (V_phys не инвертируется):** на D2 V_phys pooled r > 0 (p<0.05) при V_old_real r<0. Если V_phys тоже ≤0 → boundary-refuted, честно записать.
- **P1-CLAIM держится** если INVERSION-CONFIRMED на ≥1 из 2 доменов И (V_learn r>+0.2 на том же домене ИЛИ boundary-claim подтверждён). Если оба домена REFUTED → P1 downgrade до scoped-note (синтетика-only), сабмит пересмотреть.
- Сиды: **5** (seed0..4), train 60 задач/актив-группа или 300 D2-задач, eval 30/150. Пороги применяются к pooled по сидам (mean r), GO-seeds репортятся.
- Bootstrap CI 95% для pooled r: 2000 ресэмплов по задачам (не по строкам tool), seed 20261117.

## Deviations-лог
(заполняется ДО вычисления метрик при вынужденных отклонениях)
- 2026-11-19, ДО расчёта метрик rerun v0.4.2 (X9 §7 остаток, corrected-invariant): волна X1 P0-1 опровергла boundary-claim — кодовый H = b·x − ln x + a·y − ln y НЕ является инвариантом системы x' = a·x − b·x·y, y' = −c·y + d·x·y (c=0.8, d=0.4); истинный интеграл I = d·x − c·ln x + b·y − a·ln y (parent drift H 2.47σ vs I 0.0006σ). В shipped pipeline (`src/p1_run_replication_v2.py`, цель `p1_metrics`) добавляется **диагностический arm V_phys_I** на истинном интеграле, нормировка std(I_support)+1e-6 (та же рецептура, что у legacy V_phys). Legacy V_phys сохраняется для истории и обязан совпасть бит-в-бит (guard max|Δr|<1e-9); вердикт-логика и пороги НЕ меняются; boundary-claim остаётся WITHDRAWN независимо от знака V_phys_I. Frozen-протокол не редактируется по существу — запись документирует расширение arm-набора до rerun.
- 2026-11-17, до расчёта метрик: D1 активы с непрерывными участками ≥58 дней — фактически **53** (не 60): 7 активов не имеют достаточно длинных непрерывных дневных рядов (пробелы в данных screener). На сид: D1 train=106 задач (2 окна/актив), eval=53 (1 окно/актив); D2 300/150 как в спеке. Изменение вызвано доступностью данных, пороги не менялись.
- Стартовые позиции D1 выбираются без повторов, окна могут перекрываться (уточнение формулировки).

## Артефакты
`results/p1_replication/{collect_real.py, run_replication.py, d1_tasks.json, d2_tasks.json, preds_d1.json, preds_d2.json, replication.json}`. Вердикт — отдельным скриптом из сырых preds, одной командой.