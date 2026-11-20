# Pre-registration: M4-cascade — paid escalation vs strongest verifier-free baseline

Status: **FROZEN 2026-11-20 до вычислений**. Base: `64c7860`. Карточка M4 ACCEPT (planning/EXPANSION-critique-astra.md) с тремя обязательными проверками Astra: (1) feasible oracle относительно strongest verifier-free baseline; (2) dev held-out gain; (3) end-to-end latency с оплатой обоих вызовов + replay parity. Данные: `results/gates/g8_preds.json` (3 сида × 600 train / 300 eval, 6 семейств × 50 eval). $0 API. Старые verdict codes P3 не пересматриваются.

## Постановка

Старт **core_icl** (cost 1, probe). После probe — решение **stop** (вернуть core_pred, cost 1) либо **buy** один дополнительный тул t ∈ {knn, ridge, gp, arima, ode_solver} (cost 1 + COSTS[t] + scoring overhead 0.12, как B=2.12 в карточке). После покупки выбор только из выполненных outputs {core_icl, t}. Неиспользованные outputs скрыты до оплаты (replay-запись, не live).

## Arms (одинаковые eval-задачи, одинаковый бюджет B=2.12 primary)

1. `probe_only`: всегда stop (cost 1). Нижний baseline.
2. `vf_cascade` (**strongest verifier-free control**, primary comparator): head на train outcomes прогнозирует net marginal gain escalation по **task feats + probe output stats** (БЕЗ V-слотов). Тот же class (MLP 64×64), тот же objective (BCE на correctness-исход выбранного тула − λ·cost), тот же dev-tuned cutoff. Выбирает stop либо (t, use_t/use_core) по argmax predicted net gain среди feasible.
3. `v_cascade` (**primary treatment**): идентичен vf_cascade, но features ДОПОЛНительно включают V_ref, V_boot, V_learn для каждого candidate-тула (computed on probe+support, без qy). Единственное отличие — V-слоты.
4. `family_tool`: эвристика — escalation в лучший тул семейства по train aggregate correctness (без per-task head). Diagnostic.
5. `random_fixed_rate`: fixed escalation rate (dev-tuned частота vf_cascade), random tool order внутри feasible. Diagnostic.
6. `oracle_feasible`: per-task argmax correctness среди {core_icl} ∪ {лучший купленный тул} с полным знанием eval corr — upper bound cascade (НЕ free all-six oracle).

**Ключевой contrast Astra**: Δ = v_cascade − vf_cascade (не vs probe_only). Если vf_cascade съедает весь gain — V-слоты redundant.

## Objective и обучение

Per (task, action) таргет на train: correctness выбранного output − λ·cost(action), λ=0.05 (как P3 w4). Head: MLP 64×64 ReLU, BCE-with-logits на бинаризованный net gain > median(train) (proxy для «escalation окупается»), 400 epochs, seed=seed_idx. Альтернативно regression на net gain — выбирается ОДИН вариант (regression MSE) до вычислений и фиксируется. **Решение: regression на net gain (MSE), т.к. correctness непрерывна.** Selection на eval: argmax predicted net gain среди feasible actions с учётом бюджета (stop всегда feasible; buy feasible если cost ≤ B).

## Dev/test split и заморозка

Eval 300 задач/сид делятся **по задачам** (seed 20261120): первые 150 = dev (tuning cutoff/λ/rate), последние 150 = test (held-out, открывается один раз). Train 600 — обучение heads. Cutoff и escalation rate замораживаются на dev ДО test. Test outcomes не смотрятся до финального прогона.

## Метрики и решение (primary B=2.12)

- **Δ_correctness = mean corr(v_cascade) − mean corr(vf_cascade)** на test, pooled по 6 семействам × 3 сида.
- **M4-POSITIVE**: LCB 95% task-clustered bootstrap CI для Δ > 0 И Δ ≥ 0.02 (порог карточки) И mean cost(v_cascade) ≤ B И Δ vs probe_only ≥ 0.02.
- **M4-INCONCLUSIVE**: CI содержит 0.
- **M4-NEGATIVE**: UCB < 0.
- **M4-REDUNDANT**: Δ vs vf_cascade < 0.02, но Δ vs probe_only ≥ 0.02 (cascade полезен, V-слоты — нет). Это содержательный отрицательный результат для верификаторов.
- Secondary frontier: B ∈ {1.5, 3, 6} — correctness–cost, escalation rate, share switched, p95 latency (сумма lat_ms оплаченных тулов + scoring).

## Parity check (Astra требование 3)

Первые 60 test-задач (по hash seed+idx): явный live-запуск только купленных тулов через `execute_tool`, сверка correctness и cost с replay. Детерминированные тулы → tolerance 1e-6; иначе freeze stochastic seeds. Parity fail → INVALID.

## Output rule после покупки (уточнение до вычислений, deviation D-M4-1)

После покупки тула t выбор между {core_icl, t} делается по **predicted correctness головы** (отдельные строки use_core / use_t с теми же features + V-слоты bought tool), НЕ по realized eval corr и НЕ по v_ref-эвристике. Правило идентично для v_cascade и vf_cascade (отличие только в V-слотах). Train-таргет для buy-действия = max(net gain use_core, net gain use_t) с full-info corr (легально на train). Это устраняет oracle-leak в output selection и делает contrast чистым.

## Бюджет (уточнение до вычислений, deviation D-M4-2)

B_PRIMARY — **полный** cost cap на задачу. probe(1) + cheapest tool knn/ridge(2) + scoring(0.12) = **3.12**. Исходные 2.12 делали ни одну покупку feasible (вырождение в probe_only); исправлено на 3.12 до просмотра test-метрик. Frontier B ∈ {1.5, 3.12, 6, 9} покрывает stop-only / cheapest / mid / all-feasible.

## Стоимость и stops

CPU/MPS, ≤2 h wall hard stop, RSS >10 GB → INCOMPLETE. Replay из g8_preds (без новых сборов). Parity ≤120 solver calls. $0 API.

## Verdict codes

M4-POSITIVE / M4-INCONCLUSIVE / M4-NEGATIVE / M4-REDUNDANT / INVALID / INCOMPLETE. Deviations — в код-лог до метрик.