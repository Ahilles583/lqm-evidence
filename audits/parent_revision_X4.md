# Родительская независимая ревизия находок X4 (2026-11-18)

Проверка load-bearing claims агента X4 (deepseek-v4-pro-0813) родителем — без переиспользования кода ребёнка, кроме запуска его скрипта перекрытия как witness.

## X4-01: D1 train/eval перекрытие окон — ПОДТВЕРЖДЕНО, влияние МАЛОЕ
- Скрипт `audits/x4_scripts/x4_d1_overlap.py` перезапущен родителем: 76/280 eval-окон (27.1%) пересекаются с train-окнами того же актива/сида; max 97.9% окна. Логика выбора стартов в `p1_collect_real.py` действительно не запрещает пересечение (train/eval RNG независимы, окна 48 дней из runs длиной ~180–400).
- Родительский impact-тест `audits/parent_x4_d1_overlap_impact.py`: реконструкция стартов по живым свечам, матчинг shipped eval-задач по sy (42–45/53 на сид; остальные не сматчились из-за обновления свечей 53→56 активов), переобучение V_learn (та же архитектура MLP 64-64, 400 эпох, тот же feature-set 8+5+3+5=21) на всех eval vs только непересекающихся:
  - per-seed Δr (nonoverlap − all): −0.031, −0.036, −0.018, −0.026, +0.030 → **mean −0.017**.
  - Вывод: перекрытие инфлирует V_learn D1 примерно на **+0.02 r** — реально, но headline +0.589 остаётся положительным и после очистки (~+0.57 в моей реконструкции). Инверсия V_old_real от обучения не зависит вообще.
  - Оговорка: моя реконструкция r_all (0.623) отличается от shipped (0.589) на ~0.03 из-за device/nondeterminism MPS и несовпадения 8–11 задач/сид; это шум реконструкции, не дефект shipped.
- Статус: дефект дизайна подтверждён; для публикации нужен либо пересбор D1 с непересекающимися окнами, либо явная оговорка + оценка эффекта (эта).

## X4-02: specialist_C in-sample — ПОДТВЕРЖДЕНО по коду
- `src/train_g0v3.py`: `train_specialist(model, data[C], steps=SP_STEPS)` (строка ~101) и `eval_mase(model, data[C], key=C)` (строка ~110) — один и тот же массив, без holdout внутри семейства.
- Следствие для P2-draft: claim «specialist_C лучше ridge-oracle 9/9» — сравнение in-sample NN vs in-sample OLS на одних точках; это НЕ генерализация. Ridge-oracle тоже in-sample (`fit_predict(data[C], data[C])`), т.е. обе стороны in-sample, но NN с 400 шагами Adam memorize-ит сильнее линейной модели. Claim должен быть переформулирован как «in-sample fit advantage», не «specialist beats oracle».
- Статус: требует правки P2-draft (формулировка) и/или holdout-пересчёта. Вердикт G0v3 scoped GO по joint_eq не зависит от specialist_C (joint_eq оценивается на held-out D), но таблица «specialist 9/9» в текущем виде misleading.

## X4-03 / C7: протокол mtime > preds mtime — ПОДТВЕРЖДЕНО, допуск +600с маскирует
- `protocols/p1_replication-protocol.md` mtime 2026-11-17 21:23:42 > `results/p1/preds_real.json` mtime 21:18:14 (разница +328с).
- `src/p1_build_claim_ledger.py` C7: `getmtime(protocol) < getmtime(preds) + 600` → passes despite protocol edited AFTER data. Допуск +600с не задокументирован в протоколе как предрегистрированный.
- Git: оба файла впервые закоммичены в fda4674 (2026-11-18 01:01), т.е. git-история не даёт более раннего среза протокола; mtime — единственное свидетельство. Правка протокола после сбора данных (deviations-лог?) не опровергнута, но и не доказана как безобидная.
- Статус: C7 recheck должен быть строгим (`<` без +600) либо допуск должен быть предрегистрирован и обоснован. Claim «pre-registration before collection» в текущем ledger —_overstated.

## Итог родителя по X4
- Все три критических находки воспроизведены/подтверждены независимо.
- P0-блокеров для verdicts нет (инверсия V_old не зависит от обучения; D2 чистый; joint_eq held-out).
- Required fixes before publication: (1) D1 non-overlapping windows или explicit caveat + impact estimate; (2) specialist_C → in-sample framing или holdout; (3) C7 strict mtime check / pre-registered tolerance; (4) P2-draft «9/9» переформулировать.
- Артефакты родителя: `audits/parent_x4_d1_overlap_impact.py`, `.log`, `.json`.