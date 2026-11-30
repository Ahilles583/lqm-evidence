# R1-protocol — независимая репликация A-канала на реальных доменах (FROZEN)

Статус: **ЗАМОРОЖЕН ДО скачивания данных и до любых вычислений исходов** (Q0).
Дата freeze: 2026-12-01. База: git `2e27285`. План-обоснование: `planning/R1-data-requirements.md` (домены и NC-вариант (a) утверждены пользователем 2026-12-01).
sha256 этого файла фиксируется в `data/r1/provenance.json` и в коммите freeze; любое изменение после freeze — только через append-only `audits/r1_scripts/deviations.log` с обоснованием ДО затронутых вычислений.

## 0. Цель и границы claim

- Primary claim: переносимость **A-канала** (buy-all → reranking с learned V как входом) на реальные временные ряды вне синтетики G8. PASS на G8 репликацией не является.
- B-канал (reward/shortlist) в R1 НЕ реплицируется (был INCONCLUSIVE; scope = A).
- Secondary: per-domain репликационные вердикты D-B/D-C/D-F и якоря metric-sensitivity. D-D (Beijing/Bike) — только exploratory, отдельная маркировка, в primary/pooled тесты не входит.
- **No-utility оговорка обязательна в любом тексте**: correctness прогноза ≠ PnL; P3-экономика (cost 24 vs 2.12) не отменяется и не пересматривается этим протоколом.

## 1. Домены, ряды, периоды (frequency strata)

| Стратум | Домен | Частота | Ряды (registry) | train | dev | eval (один раз) |
|---|---|---|---|---|---|---|
| S1 | D-A крипто | 1h | top-40 Binance spot USDT (§2) | 2020-01-01→2021-06-30 | 2021-07-01→2021-12-31 | 2022-01-01→2026-11-30 |
| S2 | D-B макро | daily (business) | VIXCLS, DGS10, DCOILWTICO, DTWEXBGS (fredgraph) | 2006-01-01→2019-12-31 | 2020-01-01→2021-12-31 | 2022-01-01→2026-11-30 |
| S3 | D-C energy | 1h (агрегация 15-мин) | top-40 клиентов UCI 321 (§2) | 2011-01-01→2012-06-30 | 2012-07-01→2012-12-31 | 2013-01-01→2014-12-31 |
| S4 | D-F onchain | daily (calendar) | 12 активов × метрики (§2) | листинг→2020-12-31 | 2021-01-01→2021-12-31 | 2022-01-01→2026-11-30 |

Кластеры: S1/S3 — календарная ISO-неделя; S2/S4 — календарный месяц. Кластеры синхронны по рядам внутри домена (общий фактор). Ожидаемое число eval-кластеров: S1 ≈ 256 недель, S2/S4 ≈ 59 месяцев, S3 ≈ 104 недели. Окна разных стратумов НЕ пулятся на уровне задач.

## 2. Registry (фиксирован ДО eval, без исходов)

- **S1**: Binance spot USDT-пары, листинг ≤ 2020-01-01 (первый monthly zip на vision), ранжирование по медианному quote-volume за 2020-01→2021-12 (pre-eval), top-40. Exclude: стейблкоины (USDC, FDUSD, TUSD, USDP, DAI, EURS, USDS и др. с привязкой), leveraged-токены (суффиксы UP/DOWN/BULL/BEAR), обёртки (WBTC, WBETH). Источник сырых данных: `data.binance.vision` monthly 1h zips + обязательная sha256-проверка `.CHECKSUM`. Timestamps с 2025-01 — µs, нормализовать в ms.
- **S2**: 4 серии зафиксированы выше; BAMLH0A0HYM2 исключён (обрезанная история). Пропуски ('.') не заполняются.
- **S3**: UCI 321 (CC BY 4.0), клиенты с ненулевой историей, top-40 по медианной нагрузке 2011–2012 (pre-eval). 15-мин → hourly суммированием (kW→kWh /4 перед агрегацией). DST-переходные дни (март/октябрь) исключаются целиком.
- **S4**: активы btc, eth, ltc, doge, xrp, dash, xmr, zec, etc, bch, ada, trx (CoinMetrics Community API). Метрики: TxCnt, AdrActCnt для всех; HashRate для PoW (btc, ltc, doge, dash, xmr, zec, etc, bch). Метрика eligible iff community-тир отдаёт ≥90% daily-покрытия train+dev; 403/недоступные исключаются на Q1 с записью в log (это eligibility, не исход). GitHub-архив coinmetrics/data (заморожен 2026-05-24) — только cross-check на перекрытии; Blockchain.com BTC (`sampled=false`) — локальный data-quality cross-check, НЕ редистрибутировать.
- Любое отклонение фактического registry от правила (делистинг, дыры) фиксируется в Q1-инвентаре ДО вскрытия eval.

## 3. Задачи и correctness

- Окно: контекст L → прогноз H. S1/S3: L=48, H=6, stride 54 (непересекающиеся пары). S2/S4: L=60, H=5, stride 5 (таргет-блоки не пересекаются, контекст может overlap).
- Eligible окно: все L+H наблюдений присутствуют (без сплайсинга/интерполяции); std(support) > 0; для S2 — business days без пропусков.
- Стандартизация: z = (v − mean(support)) / std_pop(support); все инструменты предсказывают в z-пространстве.
- **correctness = clip(1 − MASE, 0, 1)**, MASE = mean|pred − qz| / (mean|qz − mean(sz)| + 1e-6) — зеркало `src/train_b2.py::correctness`.
- sx = индекс времени 0..L−1 (один столбец), sy = sz, qx = L..L+H−1.

## 4. Инструменты и cost-карты (frozen)

Порядок TOOLS = `[naive, snaive, ar3, ridge_lags, knn_lags, gp_lags]`.

| tool | определение | cost |
|---|---|---|
| naive | последнее значение support, константа на H | 1 |
| snaive | сезонный naive: период 24 (S1/S3), 5 (S2), 7 (S4) | 1 |
| ar3 | AR(3) lstsq на support, рекурсивный прогноз (`b2_tools.arima_predict`, p=3) | 5 |
| ridge_lags | ridge λ=1 на лаг-векторах p=6, рекурсивно (`b2_tools.ridge_predict`) | 2 |
| knn_lags | k=5 ближайших лаг-векторов p=6, среднее следующего, рекурсивно (`b2_tools.knn_predict`) | 2 |
| gp_lags | GP RBF ls=1.0, jitter 1e-2, на лаг-векторах p=6, рекурсивно (`b2_tools.gp_predict`) | 6 |

**Spend = 17 единиц/задачу, одинаков во всех arms (buy-all).** `ode_solver` и `core_icl` исключены (нет ODE-структуры; перенос ICL — отдельный вопрос, не смешивать). Лаг-инструменты строят лаг-матрицу из support (p=6), рекурсия использует собственные предсказания; при len(support) ≤ p инструмент возвращает mean(support) (как в b2_tools).

## 5. Признаки V и learned verifier (зеркало G8, адаптация зафиксирована)

Строка на (task, tool), порядок task-major × TOOLS. d = 9 + 6 + 3 + 5 = 23:
- **task feats (9)** = `train_b2.task_features(sx, sz, qx, core_pred)` (mean/std/skew, autocorr lag1, ridge-residual, core mean/std, input dim, support size), где core_pred = прогноз **snaive** (замена core_icl; зафиксировано, не подгоняется).
- **one-hot (6)** по TOOLS.
- **signals (3)**: sr = −mean|pred − ref| / (std(sz)+1e-6), ref = AR(3) на support (все домены time-indexed); sb = −std/ scale bootstrap-неопределённости knn_lags (B=8, seed = индекс задачи внутри split); so = V1 (все pred в [min−3sd, max+3sd] support и |pred|<1e3) + V2 (доля других 5 инструментов с mean|pred−other|<0.5), 0.5·V1+0.5·V2 — зеркало `g8_verifiers.v_old_real_scores`.
- **pred stats (5)**: mean, std, mean|pred−ref|, доля > max(support), доля < min(support).
- Признаки НИКОГДА не содержат correctness/исходы. Builder получает dummy-zero corr (как run_a).
- **Learned V**: per-tool MLP head G8 (`train_learned_verifier`: 64-64 ReLU, sigmoid, BCE на correctness, Adam 1e-3, 400 epochs, MPS если доступен), стандартизация по fit-строкам.
- **OOF-фолды — ВРЕМЕННЫЕ блоки** (отличие от G8, обусловлено автокорреляцией): fold = индекс календарного месяца train-периода mod 5, синхронно по всем рядам домена; все задачи месяца — один fold. V_train — OOF (fit на других месяцах), V_eval — refit на полном train. Eval-месяцы в фолды не входят.

## 6. Arms, голова, выбор

- Arms = `[XV, X, placebo]`; controls = `[X, placebo]`.
- Per-tool ridge-голова λ=1 (`common.ridge_fit`, intercept unpenalized, стандартизация по fit-строкам): XV на [X, V_t], X на [X], placebo на [X, V_placebo_t]. Без interactions.
- **Placebo**: перестановка целых task×tools V-векторов внутри блока (домен, календарный месяц таргета) — сохраняет временную структуру; stream = PCG64(SeedSequence(7103).spawn), отдельно train/eval, на каждый seed.
- Выбор: argmax по 6 скорам, ties → меньший индекс TOOLS.
- **Choices записываются в JSON ДО вскрытия eval-исходов**; rewards join — отдельный шаг с записью OPEN-EVAL в deviations.log (механика run_a).
- Seeds = {0, 1, 2} — только init MLP и placebo-streams (данные реальные, не пересэмплируются). Итоговые Δ — равное среднее по seeds.

## 7. Estimand, bootstrap, пороги (frozen, не подгоняются)

- Парная разность d_i = correctness(choice_XV) − correctness(choice_control) на eval-задаче i.
- **Estimand Δ = равновесное среднее по eval-кластерам** (неделя/месяц) от средних d внутри кластера; каждый кластер — один голос (единица bootstrap = единица estimand).
- Bootstrap: N=10 000, PCG64(7103), resample кластеров с возвращением внутри домен-стратума, одинаковые индексы для обоих controls; percentile one-sided Bonferroni α/m.
- **Primary (S1, D-A)**: m=2; PASS iff Δ_X ≥ 0.010 И Δ_placebo ≥ 0.010 И L_X > 0 И L_placebo > 0 (квантили 2.5/97.5). Иначе INCONCLUSIVE. Один проход, без повторов.
- **Secondary per-domain (S2, S3, S4)**: тот же критерий, но Bonferroni **m=8** (4 домена × 2 controls; S1 включён в семейство для консервативности), маркировка replication-descriptor. Pooled Δ (равное среднее 4 доменных Δ) — описательно, без отдельного PASS.
- Eval вскрывается ОДИН раз; повторные прогоны на eval запрещены (кроме независимого recheck тех же зафиксированных choices).

## 8. Гейты и staged-исполнение

1. **Q0 (этот файл)**: freeze + sha256 + коммит ДО fetch.
2. **Fetch**: `src/r1_fetch.py` → `data/r1/` + `provenance.json` (url, sha256, fetched_at, license). Binance .CHECKSUM обязателен; CM API ответы хешируются как получены; rate-limit: CM 10 req/6s, vision — паузы, backoff при сбоях. Бюджет API $0.
3. **Q1**: eligibility-инвентарь БЕЗ исходов (`results/r1/q1_inventory.json`): покрытие, пропуски, registry-отклонения, число окон/кластеров на стратум.
4. **Q2-пилот (dev only)**: головы обучаются на train, скорятся на dev; sd кластерных средних парных разностей → проекция **MDE_80 = (z_{1−α/2} + z_{0.8}) · sd_cluster / √N_eval_clusters**, α=0.05, m=2 (z=1.96+0.8416=2.8016), N = фактические eval-кластеры S1 из Q1. **Гейт: max(MDE_X, MDE_placebo) ≤ 0.010 (эквивалент power ≥ 0.8 при Δ=0.010). Не прошёл → STOP + feasibility report, пороги не меняются.** Результат: `results/r1/q2_power.json`.
5. **Main**: только после явного «да» пользователя по итогам Q2. Choices → freeze → OPEN-EVAL → Δ/L/U → вердикт. Независимый `recheck.py` пересчитывает spend, все парные разности и bootstrap из зафиксированных choices.
- Wall-time cap: проекция ≤ 14 400 s на seed (измерение первого seed, как run_a); превышение → STOP-запись, без молчаливого продолжения.
- Deviations: `audits/r1_scripts/deviations.log`, append-only, формат common.log_dev; любая правка кода после freeze — запись ДО перезапуска.

## 9. Лицензии и релиз (утверждено пользователем: вариант (a))

- Binance raw + производные (предсказания/лейблы из Binance-данных) — **CC BY-NC-SA 4.0**, attribution Binance Vision; отдельный NC-компонент (HF dataset + Zenodo), НЕ в основном CC-BY компоненте.
- CoinMetrics raw + производные — **CC BY-NC 4.0**, attribution Coin Metrics; отдельная подпапка NC-компонента.
- Blockchain.com — никогда не редистрибутировать; в provenance только url+sha256.
- UCI 321 — CC BY 4.0, attribution по DATA-SOURCES.md; FRED — per-series аудит до релиза (VIX © CBOE).
- Fetch-скрипты + checksums — в релизе всегда. TMLR supplementary ≤100 MB: скрипты + checksums + downsampling-подвыборка под NC; полный компонент — Zenodo/HF по утверждённому порядку релиза.
- NC-данные и производные не используются в коммерческой торговой деятельности; код и модели — Apache-2.0.

## 10. Артефакты

`data/r1/{raw,provenance.json}` · `results/r1/{q1_inventory.json,q2_power.json,r1_choices_seed{0,1,2}.json,r1_result.json}` · `audits/r1_scripts/{common.py,fetch-лог,run_r1.py,recheck.py,deviations.log}` · отчёт RU в `review/R1-results.md` (только числа из shipped JSON). Все числа в статьях — из этих JSON; фигуры — детерминированный matplotlib, check_range без clamp.