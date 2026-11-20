# Pre-registration: M1-v2 — native-target verifier + cross-fitted full eval panel

Status: **FROZEN 2026-11-20 до вычислений**. Base: `6f47d5b`. Исправляет ДВА задокументированных дефекта M1 full (planning/M1-full-result.md): (1) рассогласование нормированного train-таргета и native eval; (2) вырожденная test-панель. Пороги и правило ≥3/6 НЕ меняются — это исправление измерения, не подгонка. Старые verdict codes P1 не пересматриваются.

## Исправления относительно v1

1. **Train-таргет = log1p(native MSE)** тула на eval-окне (без нормировки на scale²). Selection = argmin предсказанного log-MSE среди не-failed тулов; log монотонен, поэтому selection согласован с native-метрикой.
2. **Test-панель = ВСЕ eval-окна** (как в dev-gate), оценка через **3-fold cross-fitting по сериям**: 18 eval-серий сортируются по id, fold = позиция mod 3 (6 серий/fold). Верификатор обучается на окнах двух других folds, выбирает на окнах held-out fold. Каждое eval-окно получает ровно один out-of-fold выбор. Leakage eval y в features запрещён (features только из ctx и pseudo-horizon refit на ctx[:36]).

## Estimand (primary)

Per-window **log-ratio** ℓ_w = log( MSE_fixed(w) / MSE_verifier(w) ) — scale-free, устойчив к native-взрывам (log 1e14 ≈ 32).
Δ_ds,seed = mean ℓ_w по eval-окнам; Δ_ds = mean по 5 seeds; **Δ_M1 = mean по 6 датасетам** (равновесно).

- Окна, где fixed-тул failed или MSE не finite, ИСКЛЮЧАЮТСЯ и считаются (excluded_w).
- **M1V2-POSITIVE**: LCB 95% CI для Δ_M1 > 0 И Δ_ds ≥ log(1.03) ≈ 0.0296 на ≥3/6 датасетов.
- **M1V2-INCONCLUSIVE**: CI содержит 0.
- **M1V2-NEGATIVE**: UCB < 0.
- Placebo «выигрывает» (Δ_placebo > 0 существенно) → INVALID (дефект пайплайна).

## Arms (одинаковые окна)

1. `fixed_dev`: лучший тул по aggregate native MSE на support-окнах (пересчёт run_tool, полный support pool).
2. `raw_pseudo`: argmin pseudo-MASE raw (ctx[:36]→ctx[36:48], без обучения).
3. `scaled_pseudo`: то же после нормировки (алгебраически ≡ raw, контроль).
4. `verifier`: ridge (lam=1.0, стандартизованные features) на log1p(native MSE), cross-fit (primary).
5. `placebo_verifier`: та же ridge, таргеты перемешаны ВНУТРИ серии в train-folds.
6. `oracle`: argmin истинного eval-MSE (upper bound).

Features per (window, tool): pseudo-MASE raw, pseudo-MASE scaled, log1p|ctx mean|, ctx std/|mean|, trend, tool one-hot(6) — идентичны v1.

## Инференция

Series-clustered bootstrap (кластеры = eval-серии, окна зависимы), B=2000, seed 20261120+seed, per dataset×seed по per-window ℓ. Primary CI: dataset-cluster bootstrap (6 кластеров) по seed-mean Δ_ds — консервативно, как v1. Seeds 20261118..22.

## Secondary (descriptive)

- Native MSE ratio с winsorization: per-window MSE каждого арма каппится на Q99 per-window fixed MSE данного dataset×seed (документировано, не primary).
- changed_frac verifier vs fixed; regret vs oracle; excluded_w counts.

## Стоимость и stops

CPU-only, ≤1 h wall hard stop, RSS >10 GB → INCOMPLETE. $0 API, без новых данных.

## Verdict codes

M1V2-POSITIVE / M1V2-INCONCLUSIVE / M1V2-NEGATIVE / INVALID / INCOMPLETE. Deviations — в код-лог до метрик.