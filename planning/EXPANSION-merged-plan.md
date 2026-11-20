# LQM Expansion: сведённый план (родительский арбитраж)

Дата: 2026-11-20. База: `126107c`. Inputs: EXPANSION-mechanisms.md (Sol6.2), EXPANSION-data.md (Sol6.2), EXPANSION-critique-astra.md (Astra6.2). Статус: **проект, ждёт решения пользователя; ничего не запускалось**. Старые verdict codes неизменны.

## Арбитраж

| Пункт | Astra | Родитель | Обоснование |
|---|---|---|---|
| M1 dimensionless selection | MODIFY | **ПРИНЯТО (defer)** | Placebo-дыра реальна (выбор одного плохого tool проходит scale-consistency). Dev-gate «oracle gain над fixed ≥0.03» — дешёвый и правильный фильтр. Вторичная диагностика на готовом pool, не отдельный прогон. |
| M2 matched pretraining | MODIFY | **ПРИНЯТО (ядро ставки)** | Перенос primary на реальные temporal targets (Beijing/Bike) вместо synthetic strata — согласовано с целью «положительный публикуемый результат». Synthetic M2 остаётся fallback-механизмом. |
| M3 distilled pre-action score | MODIFY | **ПРИНЯТО (defer, dev-only)** | Ключевая критика верна: surrogate — функция тех же support features, вклад = inductive bias, не новая информация. Matched task-only control обязателен. Только dev feasibility на существующих predictions. |
| M4 paid cascade | ACCEPT (дизайн) | **ПРИНЯТО (следующий протокол)** | Единственный канал, покупающий новое наблюдение. Но same-feature verifier-free cascade может съесть gain — три проверки Astra до запуска. |
| M5 dynamic policy | REJECT | **ПРИНЯТО частично** | Аргумент верен для одношагового stop/buy (backward induction ≡ правильный marginal gain). Fixture + permutation + constrained oracle сохраняем как plumbing-контроль будущего P3, не primary. |
| План данных | MODIFY | **ПРИНЯТО** | Appliances-арифметика независимо подтверждена: 19 735 строк → 3 289 полных часов → max 60 непересекающихся пар 48+6 < требуемых 64 (нужно 3 456 ч). Beijing+Bike — фиксированная панель; OpenML/irregular/P1-clipping-primary отложены. |
| Слитый запуск (очередь 0–5, cap 20 h) | предложено | **ПРИНЯТО с двумя оговорками** | (1) Bike max 322 непересекающихся пар при 17 389 ч — вместимость есть, но 14-дневных блоков всего ~52: мощностный gate очереди 2 обязателен, не формальность. (2) Источник pretraining — Monash monthly/daily → hourly targets: преобразование в последовательность отсчётов без выдуманного календаря зафиксировать до freeze (замечание Astra №2 принято). |

Родительская верификация фактов критики: `p3_results.json` pooled Δ wv=0.1 = 0.00038014 ✓; Appliances 3289/60/3456 ✓; Bike 322 ✓.

## Ставка

**Одна гипотеза:** pretraining на реальных source рядах (Monash bank) снижает ошибку прогноза на Beijing PM2.5 и Bike cnt относительно scratch при одинаковых K=64 размеченных примерах и бюджете адаптации (128 updates), с честными бейзлайнами (seasonal naive lag-24, ridge на лагах) и shuffled-source placebo.

- Positive: LCB 95% paired CI log(MSE_scratch/MSE_pre) > 0; practically relevant: LCB > −log(0.9) ≈ 0.105.
- Fixed sequence: scratch → shuffled → classical; остановка при первом непрохождении.
- Без победы над shuffled — нет claim о переносе структуры; без победы над классикой — нет claim «лучший forecaster».
- CI пересекает ноль → INCONCLUSIVE; UCB < порога → эффект такого размера не поддержан; leakage → INVALID.

## Очередь (cap 20 machine-hours, $0 API)

0. (1 h) Freeze протокола до fetch: hashes, split rules, seeds, station balance, primary, stops.
1. (3 h) Eligibility-инвентаризация Beijing/Bike: contiguous 48+6, complete targets, embargo ≥54 ч; stop при недоборе.
2. (3 h) Dev-only: один полный seed, RSS/swap/throughput, дисперсия на source pseudo-targets; gate projected ≤ cap×0.75 и power ≥80% при 10% эффекте; sensitivity к 2× block variance.
3. (6 h) 8 paired seeds × {true pretrain, shuffled, scratch} + ridge + seasonal naive; общий checkpoint на оба targets per seed.
4. (3 h) Единственное открытие holdout; crossed bootstrap (seeds × 14-дневные blocks, станции Beijing вместе); 7/28 дней — sensitivity.
5. (4 h) Резерв: thermal, raw preservation, независимый пересчёт, ledger, make reproduce.

## Отложено (не потеряно)

- M1 dev-gate на готовом X7 pool (бесплатно, CPU-минуты) — можно сделать в очереди 1.
- M3 dev feasibility на существующих g8_preds — только если очередь 2 покажет резерв.
- M4 — следующий самостоятельный протокол после verdict этой ставки.
- Appliances — вернуть при пересмотре определения K (непересекающиеся только query) отдельным протоколом, не задним числом.
- Positive-control fixture из M5 — в plumbing P3-протокола.

## Что решает пользователь

1. Запускать слитую ставку (очередь 0–2 сначала, ~7 h, gate перед основными прогонами)?
2. Или сначала бесплатные dev-gates M1/M3 на существующих данных, потом решение?
3. Публикационный трек при положительном исходе: расширение P2 (pretraining benefit) — venue решать после результата.