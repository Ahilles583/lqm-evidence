# Pre-registration: matched-budget temporal pretraining (Expansion Queue 0–2, gates before main run)

Status: **FROZEN 2026-11-20, до fetch целевых данных**. Parent arbitration: planning/EXPANSION-merged-plan.md (base `9c7c5b4`). Эксперименты очереди 3–4 НЕ авторизованы этим документом — только после прохождения gate очереди 2 и явного решения пользователя.

## Estimand (primary, фиксирован до любых данных)

θ = balanced mean over targets {Beijing PM2.5, Bike cnt} of mean over 8 paired seeds of
log( MSE_scratch / MSE_pretrained ) на одних и тех же held-out query окнах (6 ч),
адаптация K=64 размеченных пар (context 48 ч → query 6 ч), 128 target updates, один optimizer reset, одинаковые batches/LR/support у всех arms.

- **POSITIVE**: нижняя граница двустороннего 95% crossed-bootstrap CI > 0.
- **PRACTICALLY-RELEVANT**: LCB > −log(0.9) ≈ 0.10536 (≥10% снижение MSE).
- CI содержит 0 → INCONCLUSIVE. UCB < 0.10536 → NOT-SUPPORTED-AT-DELTA. Leakage/нарушение label-бюджета → INVALID.
- Fixed sequence вторичных контрастов: pretrained vs scratch → pretrained vs shuffled-source → pretrained vs лучший классический (выбранный ТОЛЬКО на source-dev). Остановка при первом непрохождении. Без победы над shuffled — никакого claim о переносе предиктивной структуры; без победы над классикой — никакого claim «лучший forecaster».

## Arms (все видят одинаковые разрешённые inputs)

1. `pretrained`: backbone, предобученный на source bank (Monash, уже локально: tourism_monthly, m3_monthly, fred_md, cif_2016, nn5_daily, hospital — data/monash/MANIFEST.json), затем 128 updates на 64 target парах.
2. `shuffled`: то же, но source-обучение на переставленных ЦЕЛЫХ future-векторах между source contexts внутри dataset (сохраняет маргиналы, убивает conditional structure). Permutation seed = pretrain seed + 777.
3. `scratch`: случайная инициализация, те же 128 updates, те же 64 пары.
4. `ridge`: на лагах контекста (lags 1..48 + hour-of-day + day-of-week one-hot), fit на тех же 64 парах.
5. `seasonal_naive`: lag-24 (Bike), lag-24 по той же станции (Beijing). Никакого fit.

Backbone: один малый (≤3M params) causal sequence model, float32, MPS/CPU на MacBook Air M5 16 GB. Точная архитектура, LR, batch, source quotas фиксируются в queue-2 dev-логе ДО holdout; после freeze менять нельзя (deviations log обязателен).

## Source→target преобразование (замечание Astra №2)

Monthly/daily source ряды → последовательности отсчётов БЕЗ выдуманного hourly-календаря: source окна нарезаются в native частоте, нормировка per-context (mean/std первых 48 отсчётов), модель оперирует нормированными отсчётами; hour-of-day/day-of-week признаки доступны ТОЛЬКО target-side arms и только из реального timestamp. Никаких синтетических календарей для source.

## Данные и split (фиксируется до fetch)

- Beijing Multi-Site Air Quality (UCI 501, CC BY 4.0 per карточке; verify при fetch): target PM2.5, 12 станций. Eligible пара = 54 непрерывных часа с полными PM2.5 на ОДНОЙ станции; станции выбираются детерминированно (station list отсортирован, round-robin по seed-независимому порядку), БЕЗ дублирования одного station-hour в двух парах. 64 пары на весь target (не на станцию).
- Bike Sharing (UCI 275, CC BY 4.0 per карточке; verify при fetch): target cnt, hourly. Пропущенные календарные часы НЕ склеиваются: пара eligible только если все 54 календарных часа присутствуют.
- Хронологический split по календарю: train-период (первые ~60% eligible origins) → dev (~20%) → test (~20%), embargo ≥54 ч между периодами. Dev-пары НЕ входят в 64 target-примера адаптации и не используются для выбора модели на target; все настройки — source-dev или отдельный development domain.
- Inputs: только observed past (свои лаги target + календарь из timestamp). Beijing: без future weather; производные cnt запрещены как features Bike.
- Test открывается РОВНО ОДИН раз в очереди 4 (не авторизована сейчас).

## Seeds и инференция

- 8 paired seeds: 4001..4008. Seed задаёт init, permutation, station allocation offset, bootstrap stream. Общий source checkpoint на оба targets для каждого seed.
- Crossed bootstrap: seeds ресемплируются совместно по targets; внутри target — календарные 14-дневные blocks (все станции Beijing одного часа — один блок). B=2000, bootstrap seed 20261120. Sensitivity: 7/28-дневные blocks.
- Отчёт: native MAE/MSE per target per seed, log-ratios, CI, все arms. Никакого winner-picking по datasets.

## Queue 0–2 (авторизовано сейчас)

- **Q0 (≤1 h)**: этот протокол + SHA256 зафиксированы до fetch; после fetch — checksums zip/CSV, лицензии с карточек, provenance JSON. Test outcomes не смотреть.
- **Q1 (≤3 h)**: eligibility-инвентаризация обоих targets (contiguous 54 ч, complete values, календарные пропуски Bike). STOP если <64 непересекающихся eligible пар в любом target или <10 календарных 14-дневных блоков в test-периоде. Панель не заменять.
- **Q2 (≤3 h)**: development-only. Один полный dev seed (pretrain→adapt→dev eval), RSS/swap/throughput; дисперсия paired log-ratios на source pseudo-targets; replay planned bootstrap. **GATE**: projected total (очередь 3+4) × 1.25 ≤ 13 remaining machine-hours И ожидаемая power ≥80% при истинном 10% эффекте (по dev-дисперсии), И sensitivity при 2× block variance не роняет power <60%. Не прошёл — STOP на feasibility, отчёт, без поиска другого test.
- Hard stops: swap activity или RSS >10 GB → уменьшить batch ДО freeze, записать в deviations; jobs строго последовательно, один worker.

## Verdict codes (очередь 4, будущее)

POSITIVE / PRACTICALLY-RELEVANT / INCONCLUSIVE / NOT-SUPPORTED-AT-DELTA / INVALID / INCOMPLETE (недобор seeds — не удалять проигравшие).

## Costs

Очередь 0–2: ≤7 machine-hours, $0 API. Очереди 3–5: ≤13 h, только после gate + решения пользователя. Данные: UCI, бесплатно.