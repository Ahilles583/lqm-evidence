# P2-tabular artifact check (предрегистрация)

Зафиксирован: 2026-11-17, ДО прогонов. Основание: `06-…Publication-Plan.md` §2 P2 gap «пересчёт tabular-MASE (naive=mean)».

## Гипотеза артефакта
G0v3 tabular NO-GO (joint_eq MASE 1.3–16.9 ≫ 1) может быть артефактом знаменателя: naive = y.mean() на eval-выборке (n=400). Для NL-семейства Y = tanh(1.2z) − 0.2z² + noise: E[Y] < 0 из-за −0.2z², var(Y) велика → naive_mse = var(Y) большой, но **модель может предсказывать лучше mean по MSE и всё равно иметь MASE > 1, если знаменатель мал относительно ошибки модели**. Гипотеза E06/F: «низкий знаменатель» — проверить, не является ли NO-GO следствием того, что mean-baseline слишком силён/слаб в абсолюте.

## Дизайн ($0, локально)
1. Регенерировать tabular-данные всех 9 конфигураций G0v3 (3 сплита × 3 сида, seed*100+gidx, n=400, n_feat=16) — тот же `make_family_data`.
2. Для held-out семейства C каждой конфигурации вычислить:
   - naive_mse = mean((Y − mean(Y))²) (знаменатель G0v3);
   - **ridge-baseline MSE** (OLS на train-данных семейства C? НЕТ — held-out, train недоступен; вместо: ridge на eval X,Y — это oracle-baseline, помечается; и **zero-baseline** MSE = mean(Y²));
   - абс. MSE моделей из g0v3.json нельзя восстановить без весов → **пересчёт только знаменателей и baseline-структуры**, не моделей.
3. Проверка: если naive_mse ≈ var(Y) и Y-распределение сильно skewed (NL), то MASE > 1 у моделей с MSE > var(Y) — тривиально; вопрос: **насколько MSE моделей превышает var(Y)** — из g0v3.json MASE × naive_mse восстанавливаем абс. MSE моделей!
4. **Ключевой пересчёт:** abs_MSE(model) = MASE × naive_mse. Сравнить с: (а) var(Y), (б) MSE ridge-oracle (нижняя граница линейного fit), (в) MSE константы E[Y] из train-распределения (теоретический mean). Если abs_MSE(joint_eq) ≫ ridge-oracle MSE → модель реально плоха, NO-GO не артефакт. Если abs_MSE ≈ var(Y) ≈ ridge-oracle → NO-GO может быть артефактом знаменателя/потолка.
5. Дополнительно: **MASE с naive = train-mean** (mean Y по train-выборке того же семейства, регенерированной с тем же seed) vs eval-mean — проверить чувствительность к выбору знаменателя.

## Пороги (предрегистрированы)
- **ARTIFACT-CONFIRMED:** для ≥2/3 сплитов NL-tabular: MASE(joint_eq) > 1 при eval-mean, но MASE'(joint_eq) < 1 при train-mean знаменателе И abs_MSE(joint_eq) ≤ 1.2 × ridge_oracle_MSE.
- **ARTIFACT-REFUTED:** abs_MSE(joint_eq) > 2 × ridge_oracle_MSE на ≥2/3 сплитов NL → модель реально хуже линейного потолка, NO-GO substantively.
- **INCONCLUSIVE:** иначе.
- Ridge-oracle: OLS на eval (X,Y) с lam=1 — oracle (видит Y), нижняя граница линейного класса; помечается как oracle, не как честный baseline.

## Артефакты
`results/p2_tabular/{run_check.py, p2_tabular.json, RESULTS.md}`.

## Deviations-лог
- [пусто]