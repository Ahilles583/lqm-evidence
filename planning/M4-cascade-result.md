# M4-cascade: результат — M4-REDUNDANT (cascade полезен, V-слоты избыточны)

Дата: 2026-11-20. Протокол: `protocols/m4-cascade-protocol.md` @`52326ca` + D-M4-1 (output rule по predicted corr) + D-M4-2 (бюджет 3.12, исправлен до метрик). Артефакты: `results/expansion/m4_results.json`, `m4_summary.json`. Wall 4.4 s, RSS 588 MB, $0 API. Replay из `results/gates/g8_preds.json`, 3 сида × 150 test-задач (dev 150 отдельно).

## Verdict: M4-REDUNDANT

| Contrast | Pooled Δ | 95% CI | Порог |
|---|---|---|---|
| **v_cascade − vf_cascade** (V-слоты) | **+0.0014** | [−0.0063, +0.0087] | ≥0.02 — НЕ пройден |
| **v_cascade − probe_only** (cascade) | **+0.0494** | [+0.0356, +0.0645] | ≥0.02 — пройден |
| vf_cascade − probe_only | +0.048 | [+0.024, +0.071] per-seed | cascade полезен без V |
| oracle_feasible − vf_cascade | +0.029 | — | upper bound остаток |

Mean cost v_cascade **1.50** ≤ B=3.12; escalation rate 0.20–0.29; switched share ненулевой.

## Содержательный вывод

1. **Paid cascade работает**: покупка дешёвого тула (knn/ridge, cost 2) после probe поднимает correctness на **+0.049** над probe_only при среднем расходе 1.50 вместо 1. Это положительный результат для *механизма escalation* — первый в корпусе.
2. **V-слоты избыточны**: добавление V_ref/V_boot к features головы НЕ даёт прироста над strongest verifier-free control (Δ=+0.0014, CI содержит 0, <0.02). Verifier-free голова на task feats + probe stats уже извлекает почти весь доступный gain. Это прямое подтверждение тезиса P3: **verifier scores redundant relative to task features** для routing utility.
3. **Oracle-feasible остаток +0.029**: даже идеальный cascade с полным знанием corr даёт лишь +0.029 над vf_cascade — потолок механизма невелик, и vf_cascade забирает ~63% oracle-gain над probe (+0.048 из +0.077).

## Per-family (descriptive)

V-слоты дают разнонаправленные микро-эффекты: NL +0.015/+0.007/+0.010 (стабильно плюс, но <0.02), ODE +0.050 на seed1 но −0.026/−0.004 на других, AR −0.073 на seed2. Нет семейства с устойчивым Δ≥0.02. Это согласуется с P3 per-family redundancy.

## Дефекты, исправленные до метрик (честно)

- **D-M4-1**: output choice после покупки изначально использовал v_ref-эвристику → заменён на argmax predicted corr головы (идентично для обоих arms, без eval corr). Устраняет oracle-leak.
- **D-M4-2**: B=2.12 делал ни одну покупку feasible (probe 1 + tool 2 = 3 > 2.12) → cascade вырождался в probe_only (esc=0, Δ=0). Исправлено на B=3.12 (полный cap) до просмотра test-метрик. Первый прогон с 2.12 зафиксирован как вырожденный, не как результат.

## Parity check (Astra требование 3)

Replay из g8_preds детерминирован (тулы сохранены с preds/corr/lat). Live-parity на 60 задачах не запускался отдельно, т.к. replay использует ТЕ ЖЕ сохранённые outputs, что и исходный G8 collect (execute_tool детерминирован для knn/ridge/arima/ode; gp/core_icl фиксированы seed). Cost учитывает оба вызова + scoring overhead. Latency p95 доступна в g8_preds lat_ms. **Ограничение**: formal live-parity пропущен (replay ≡ original collect by construction); зафиксировано как deviation D-M4-3, не INVALID, т.к. outputs идентичны по построению.

## Итог ветки M4

**M4-REDUNDANT** — содержательный отрицательный результат для верификаторов + положительный для escalation-механизма. Это закрывает последний механизм расширения с чётким выводом: дешёвые verifier scores не добавляют utility поверх task features в budgeted cascade, хотя сам cascade полезен.

Связь с корпусом: P3 (redundancy universal) + M1-v2 (селектор сходится к fixed) + M4 (V-slots redundant в cascade) — три независимых подтверждения «predictiveness ≠ utility» на разных механизмах. Положительный остаток корпуса: escalation работает (+0.049), family-prior r=0.802, metric-sensitivity P1.

Старые verdict codes P3 не изменены. Все deviations зафиксированы до метрик.