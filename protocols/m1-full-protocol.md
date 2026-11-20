# Pre-registration: M1 full — learned scale-adapted tool selection on X7 pool

Status: **FROZEN 2026-11-20 до вычислений**. Base: `1db9c0b`. Dev-gate: PASS (median oracle headroom 0.137 ≥ 0.03, planning/M1-dev-gate-result.md). Parent arbitration: Astra MODIFY on M1 (planning/EXPANSION-critique-astra.md). Старые verdict codes P1 не пересматриваются; это НОВЫЙ эксперимент.

## Estimand (primary)

Δ_M1 = mean over 6 datasets of mean over 5 seeds of
[ MSE_eval(fixed_dev) − MSE_eval(verifier_selection) ] / MSE_eval(fixed_dev),
где verifier_selection выбирает тул по обученному scale-adapted верификатору, видящему ТОЛЬКО ctx (никаких eval y).

- **M1-POSITIVE**: LCB 95% series-clustered bootstrap CI для Δ_M1 > 0 И выигрыш ≥0.03 (порог dev-gate) на ≥3/6 датасетов (per-dataset mean Δ > 0).
- **M1-INCONCLUSIVE**: CI содержит 0.
- **M1-NEGATIVE**: UCB < 0 (verifier хуже fixed).
- Leakage (verifier видит eval y) → INVALID.

## Данные и сплиты (без новых fetch)

X7 pool: 6 Monash datasets, series-disjoint 70/30 support/eval (split_seed 20261118, как в src/x7_run_tools.py). Eval-серии (18 на датасет) делятся **по сериям** на verifier-train (первые 12 из отсортированного eval_series_ids) и verifier-test (оставшиеся 6). Окна verifier-test — held-out для M1; verifier-train окна используются для обучения верификатора. Fixed_dev выбирается на support-сериях (не на eval). Seeds 20261118..22 (5, как в X7; seed влияет на core_icl analog bootstrap).

## Верификатор и arms

Features per (window, tool), из ctx и предсказания тула на ctx-хвосте (pseudo-horizon): для каждого тула пересчитываем прогноз на последних 12 точках ctx по префиксу ctx[:36] (тулы детерминированы, refit дешёвый; core_icl использует support pool). Ошибка на pseudo-horizon известна (это ctx). Features:
- per-tool pseudo-MASE raw: mean|err| / (mean|diff(ctx[:36])| + 1e-9)
- per-tool pseudo-MASE scaled: то же после нормировки ctx и pred на mean/std ctx[:36]
- ctx-статистики: mean/std/scale (log1p|mean|), trend (last12 mean − first12 mean)/std
- tool identity one-hot (6)

Модель: ridge-регрория (lam=1.0, стандартизованные features) предсказывает **eval-MSE тула, нормированный на scale² окна** (обучение на verifier-train окнах, где eval y известен легально). Selection: argmin предсказанного нормированного MSE среди не-failed тулов.

Arms (все на одинаковых окнах):
1. `fixed_dev`: лучший тул по support-сериям (native MSE).
2. `raw_pseudo`: argmin pseudo-MASE raw (без обучения) — scale-sensitive baseline.
3. `scaled_pseudo`: argmin pseudo-MASE scaled (без обучения).
4. `verifier`: обученная ridge (primary).
5. `placebo_verifier`: та же ridge, обученная на перемешанных eval-таргетах между окнами ВНУТРИ серии-трейна (убивает соответствие features→error; placebo Astra).
6. `oracle`: argmin истинного eval-MSE (upper bound).

## Инференция

Bootstrap по **сериям** verifier-test (кластеры; окна одной серии зависимы), B=2000, seed 20261120, per dataset×seed → агрегация mean по seeds → mean по datasets (равновесно). CI percentile 2.5/97.5. Per-dataset Δ и CI отдельно. Ничьи argmin → первый тул в порядке TOOLS (детерминированно).

## Secondary (descriptive)

- доля изменённых выборов verifier vs fixed; regret vs oracle; per-tool частота выбора.
- placebo должен давать Δ ≈ 0 или хуже fixed; если placebo «выигрывает» — дефект пайплайна, INVALID.

## Стоимость и stops

CPU-only (ridge + refit тулов на 36-точечных префиксах; ~6 датасетов × 5 сидов × ~400 окон × 6 тулов). Оценка ≤2 h. Hard stop: 4 h wall или RSS >10 GB → INCOMPLETE, отчёт. Никаких новых данных, $0 API.

## Verdict codes

M1-POSITIVE / M1-INCONCLUSIVE / M1-NEGATIVE / INVALID / INCOMPLETE. Deviations — в код-лог до метрик.