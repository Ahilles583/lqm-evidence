# ASTRA full-review wave — арбитраж родителя (2026-11-20)

Волна `deleg_e338ad8d`, 6 критиков gpt-6.2-astra, все отчёты на диске (1734–2660 слов, CJK=0, футеры есть). Родитель независимо пересчитал load-bearing числа из raw JSON/кода ДО арбитража. Self-reports детей не принимались на веру.

## Независимая верификация родителя (scratch/astra_recheck*.txt, astra_p2check*.txt, astra_tecator3.txt, astra_p3check.txt)

| Claim критика | Пересчёт родителя | Итог |
|---|---|---|
| M4 vf−probe = +0.0480, v−probe = +0.04936, v−vf = +0.00136 | из `_test_corr_*` (450 задач): 0.048 / 0.04936 / 0.00136 | confirmed |
| M4 seed-level t-CI v−vf [−0.02012, +0.02283] | scipy t, ddof=1, 3 сида: идентично | confirmed |
| M4 leakage: v_slots читает preds неоплаченных тулов | код `m4_cascade_run.py:48-52` → `v_ref_score(rec,tool,ref)` читает `rec["preds"][tool]` для ВСЕХ tool до buy | confirmed (critical) |
| M4 cost vf 1.462 vs probe 1.0 | seed0/1/2 vf cost 1.4947/1.3816/1.5088 → mean 1.4617 | confirmed |
| P3 baseline wv=0 = 0.4452 (не 0.4454) | aggregate.pooled.arms['0.0'].mean_corr = 0.44521608 | confirmed |
| P3 λ=0.05 delta vs wv0 = +0.0145 | 0.45973012 − 0.44521608 = 0.01451404 | confirmed |
| P3 family-prior greedy 0.4471 vs V greedy 0.4684 | diagnostic 0.468353; family_prior_check 0.44714812 → prior даёт (0.4471−0.4452)/(0.4684−0.4452) ≈ 8–13% прибавки, не «почти всю» | confirmed |
| M1-v2 placebo winsorized 1.52–5.39× | per-ds mean winsorized ratio: 1.525/5.238/3.517/3.944/5.391/3.502 | confirmed (native estimand) |
| M1-v2 log-ratio placebo exp → 15–454× | другой estimand (log доминируется окнами fixed≈0); НЕ противоречие, а разные метрики | clarif |
| P2 AR oracle ratio 0.0085/0.0139/0.0100 | ridge_oracle_mse/naive_mse_evalmean по held_out=AR: идентично | confirmed |
| P2 joint_eq ratio_to_ridge 1.813–305.55 | per_config min/max: 1.813/305.551 | confirmed |
| P2 Tecator row-clustered Δ −0.416 CI включает 0 | свой bootstrap rng(20261118) 2000: Δ −0.4163, row-CI [−0.767,+0.207], naive [−0.649,−0.106] | confirmed (upper bound слегка отличается из-за RNG-order, вывод идентичен) |
| P1 D1 −0.306 / D2 −0.362 | критик воспроизвёл из preds_real.json; родитель сверил с ledger | confirmed |
| P1-11 evidence-note H как инвариант r+0.188 | note §2 всё ещё так; ledger C5 refuted/withdrawn, true integral −0.0074±0.0366 | confirmed (stale) |

## Арбитраж догм

- **D1** (predictiveness≠utility подтверждён 3 механизмами): **MODIFY→limited**. P1-07 refuted как «независимые подтверждения»: P1 меняет метрику на фиксированных прогнозах, M1-v2 меняет способ выбора, M4 меняет бюджетное решение — разные контрасты, не репликации одного эффекта. Тезис P1 остаётся, но расширение подавать как ОДНУ границу вывода (§5.7), не как triple confirmation.
- **D2** (cheap ctx-only selection закрыт): **ACCEPT (stands для проверенной политики)**. Δ=0, changed_frac=0 на 30/30. НО statistics: это ноль конкретной ridge, не доказательство недостижимости любым дешёвым сигналом (D6 limited). Формулировку сузить до «проверенный селектор».
- **D3** (escalation +4.9 — публикуемый остаток): **MODIFY→limited**. Правильное число для cascade БЕЗ V = **+0.0480** (не +0.0494, это V-arm). Cost 1→1.462 (+46%). Без matched-cost сравнения — контрольный результат для P3, не отдельная method paper.
- **D4** (v2 корректно заменяет full): **MODIFY→limited**. v2 исправляет инженерию, но меняет estimand (native MSE reduction → mean log-ratio). Порог ≥3/6 сохранён, но критерий иной. Full невалиден как наука — сохраняется; v2 — отдельный корректный тест другой гипотезы.
- **D5** (deviations легитимны): **MODIFY**. D-M4-2 stands по арифметике (3.12 минимален). D-M4-1 limited: predicted-corr rule без outcome leak, НО V-arm читает unpaid outputs → граница pre-buy features нарушена. D-M4-3 refuted как замена live-parity. Намеренная подгонка не установлена, но M4-REDUNDANT — архивный replay-verdict, не независимое подтверждение бюджетной верификации.
- **D6** (headroom недостижим дешёвыми сигналами): **MODIFY→limited**. Headroom 0.0578–0.2894 воспроизведён. Недостижимость НЕ доказана — только ноль одного селектора. MDE другой политики из этих нулей не оценить.
- **D7** (расширение исчерпано, корпус закрывать): **MODIFY**. Закрыть ТЕКУЩУЮ очередь — stands. «Пространство механизмов исчерпано» — refuted: не проверены expensive verifier с реальным compute, online adaptation, ensemble disagreement, learned acquisition. Возобновление только отдельным протоколом.

## Критические находки (применить обязательно)

1. **M4 leakage (AM-06 / P3-06, critical)**: V-arm видит unpaid outputs до покупки. M4-REDUNDANT сохранить как архивный replay; бюджетную интерпретацию V-слотов ОТЛОЖИТЬ до hidden-output проверки. В статьях не подавать M4 как доказательство «верификаторы бесполезны при честном бюджете».
2. **Attribution +0.0480 vs +0.0494 (P1-09/P3-07/S-04)**: везде, где говорится о cascade без верификатора, использовать +0.0480; +0.04936 — только V-arm. CI не переносить между arms.
3. **P3 baseline 0.4452 (P3-04)**: исправить 0.4454→0.4452, delta +0.0143→+0.0145 в EN+RU. Вывод о непрохождении +0.02 не меняется.
4. **P3 family-prior (P3-03)**: убрать «почти весь выигрыш воспроизводится family-prior» — prior даёт ~8–13% прибавки.
5. **P2 AR oracle units (P2-06)**: «MASE 0.09–0.12 на AR» → ratio ridge_oracle_mse/naive_mse_evalmean 0.0085/0.0139/0.0100. Развести honest cross-family ridge (1.01–1.99×) и oracle ridge (1.8–305×) как разные baseline.
6. **P2 Tecator (P2-09)**: row-clustered bootstrap включает ноль; naive pooled исключал. Пометить post-hoc, conditional on fitted seeds; убрать pooled interval из основного текста или дать оба с оговоркой.
7. **P2 fewshot RU (P2-05)**: >20% improvement блокирует NO-GO ветвь, не условие GO. Исправить RU §3.3.
8. **P1 evidence-note (P1-11)**: отозвать H-as-invariant boundary (C5 withdrawn); note пометить историческим.
9. **P1 framing (P1-01/07)**: Pearson на фиксированных прогнозах ≠ ranking loss выбора инструмента; расширение — одна граница вывода, не triple confirmation.

## MODIFY (применить с оговорками)

- P2 capacity-matching (P2-03): matched по суммарному бюджету 2 специалистов, не по target specialist params/compute. Уточнить формулировку.
- P2 «zero-shot» (P2-08): → «no target gradient updates; target-train scaling»; ridge в P2-A обучен на target table (не disjoint-label budget).
- P2 AR(2) «indistinguishable» (P2-04): → «отношения пересекают единицу, до 1.164; преимущества не установлено».
- P3 oracle/MDE (P3-05): перенос только на исходные estimands, не на matched-budget cascade.
- M1 dev-gate (AM-02): измеряет достижимость (oracle), не способность селектора.
- M1 full (AM-03/04): не общий отрицательный результат; estimand changed.

## ACCEPT (stands, без правок по существу)

- Q2 STOP (AM-01/S-01): power 0.417/0.117 < 0.80 — решение о мощности, не отрицательный transfer.
- P1 D1/D2 числа (P1-02), INVERSION-NOT-REPLICATED 2/6 (P1-05).
- P2 GO point-cutoff (P2-04), 0/4 P2-A (P2-08).
- P3 0/6 gate (P3-01), within-task r статистика (P3-02).
- M1-v2 Δ=0 (S-03), dev headroom 0.137 (S-02).

## REJECT / не применять

- «M4 доказывает бесполезность верификаторов при честном бюджете» — leakage, отложить.
- «escalation — отдельная method paper» — без matched-cost comparator не обосновано.
- «пространство механизмов исчерпано» — не проверенные альтернативы не получают отрицательный исход.
- Причинные объяснения (P2-02 fixes→decision, P3-02 within-r→policy) — статистика stands, причинность не установлена.

## План применения (родитель)

1. P1: §5.7 граница вывода (M1/M4 как один абзац, +0.0480 attribution), framing Pearson vs ranking, evidence-note historical mark. Version bump.
2. P2 EN+RU: AR oracle units, honest-vs-oracle columns, fewshot RU fix, Tecator row-clustered, capacity/zero-shot wording, AR(2) wording. Version bump.
3. P3 EN+RU: baseline 0.4452/delta 0.0145, family-prior fix, M4 reanalysis block (архивный replay, leakage disclosed, +0.0480, cost 1→1.462), oracle/MDE scoping. Version bump.
4. M4-cascade-result.md: parent annotation-revision (leakage, attribution, archival status) — НЕ переписывать детский/собственный отчёт, append block.
5. Rebuild claim ledger + MANIFEST, vault sync.
6. Сводная картина пользователю.

Бюджет волны: 6 Astra × ~13-19 api_calls, ~207s total. $0 локальных пересчётов родителя.