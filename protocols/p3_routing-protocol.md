# P3-protocol: когда верификация окупается для routing (предрегистрация)

Зафиксирован: 2026-11-17, ДО любых прогонов. Основание: `06-My-Solutions-and-Publication-Plan.md` §2 P3; G8-usefulness NO-GO (Δ+0.0004 при пороге +0.02, pooled 6 семейств).

## Claim P3 (формальный критерий + положительный случай)
Verifier-routing redundancy: полезность верификатора для routing определяется не его predictiveness (corr с correctness), а **избыточностью тулз-пула**: если лучшие тулзы задач различимы по признакам задачи (task-features), верификатор не добавляет routing-utility; если пул вырожден (один тулз доминирует или различимость низкая), верификатор может помочь только при наличии **уникальной информации о correctness, не содержащейся в task-features**.

**Формальный критерий (предрегистрирован):**
-Routing-utility верификатора Δ = corr(policy with V) − corr(policy without V) на eval.
- Δ > 0 ожидается только если **residual predictiveness** верификатора после контроля task-features > 0: r_resid = corr(V_score, correctness | task-features) (частичная корреляция через линейный резидуал обоих по feats).
- Порог: Δ ≥ +0.02 (как G8) при r_resid ≥ 0.1 → «верификация окупается»; r_resid < 0.1 → redundancy предсказывается независимо от pooled r верификатора.

## Дизайн ($0, локально, существующие g8_preds.json — НОВЫХ данных не собираем)
1. **Pooled (репликация G8):** все 6 семейств, wv ∈ {0, 0.05, 0.1, 0.2}, w4=0.05, 3 сида → ожидаем Δ≈0 (redundancy).
2. **Per-family routing (НОВОЕ, положительный случай):** для каждого семейства отдельно (ODE, AR, SW, GP, NL, SCM) обучаем policy на train-задачах этого семейства, eval на eval-задачах этого семейства, wv ∈ {0, 0.1}. V_learn обучается на train-строках ВСЕХ семейств (как G8), но policy — per-family. Ожидание: на ODE/AR (где V_old_real сильно инвертирован, а learned verifier силён) Δ может быть > 0, если task-features не различают тулзы внутри семейства.
3. **Residual predictiveness:** для каждого семейства и pooled: r_resid(V_learn, correctness | feats) через резидуалы OLS. Сопоставляем с Δ.
4. **Oracle upper bound:** policy с V = correctness (oracle) per-family → потолок routing-utility; если oracle Δ ≈ 0, то никакой верификатор не поможет (пул вырожден по структуре задачи).

## Пороги и вердикт (не менять post-hoc)
- **P3-CRITERION-CONFIRMED:** pooled Δ < 0.02 AND существует ≥1 семейство с Δ ≥ +0.02 при r_resid ≥ 0.1 AND oracle Δ этого семейства ≥ +0.02.
- **P3-REDUNDANCY-UNIVERSAL:** pooled Δ < 0.02 AND все per-family Δ < 0.02 AND oracle Δ < 0.02 везде → верификация не окупается нигде в этом пуле (сильный negative result).
- **P3-INCONCLUSIVE:** иначе.
- Bootstrap CI для Δ: task-level bootstrap 2000 реп per family (seed 20261117).

## Артефакты
`results/p3_routing/{run_p3.py, p3_results.json, RESULTS.md}`. Вердикт из сырых per-seed чисел одной командой.

## Deviations-лог
(заполняется ДО метрик при вынужденных отклонениях)
- [пусто]