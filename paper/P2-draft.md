# A change of decision criterion reclassifies held-out-family performance in a toy numerical model

> Черновик P2 (TMLR). Язык: русский, термины на английском. **v0.4.5 (2026-11-28): волна W2 (мультидисциплинарный пересмотр, `review/W2-*.md`, арбитраж `review/W2-arbitration.md`) — honest-ridge формулировка: ridge обучается на train-split целевой таблицы (disjoint от test), не на eval-ответах; g0v2 split-файлы доshipped (`results/g0v2/`); ratio_of_means 537.43/285.08 подтверждены из `paper/p2_tables.json` (finding критика отклонён); LLM-usage disclosure добавлен (EN §7.2); EN-abstract сжат до 261 слова; EN-вёрстка: 15 matplotlib-фигур из shipped JSON (PDF-конвейер), abstract в TMLR-окружении. Вердикт-коды не изменены.** **v0.4.4 (2026-11-20): волна Astra full-review (`deleg_e338ad8d`, отчёт `review/ASTRA-P2.md`), правки после независимой родительской верификации — метрика единообразно rel-MSE (не классический MASE); «математически необоснованна универсальность» снята (дизайн = held-out family, без cross-modality); capacity matched по суммарным параметрам 2 специалистов (2S/4S), не «per family»; AR(2): преимущество не установлено (eq/AR(2) 0.97–1.16), comparator ≠ AR(2); ridge-oracle = диагностический fit на eval-targets, не нижняя граница класса; знаменатель сокращается в eq/sp внутри сида; eq/honest_ridge 1.012–1.988 против diagnostic oracle 1.813–305.540; Monte Carlo floor ≠ Bayes floor (floor rel 0.934–1.108 / 1.027–2.203); Tecator row-clustered bootstrap проведён родителем: Δ −0.4163 CI [−0.765, +0.232] (B=2000, seed 20261118; воспроизводит расчёт критика [−0.767, +0.207] с точностью до Monte Carlo шума), включает ноль; Tecator min = ridge, не specialist; fewshot ≥20% блокирует только NO-GO-ветку; scope = текущая панель. Вердикт-коды не изменены.** v0.4.3 (2026-11-20): волна OpenAI Sol6.2/Astra6.2 (adversarial + counter-review), правки после независимой родительской верификации — GO (scoped) = прохождение cutoff по mean-of-per-seed-ratios против in-sample specialist (не «неразличимость»); CI = 95% Student t по 3 seed-отношениям, не row-bootstrap (§3.3, §3.7); знак Δ раскрыт (`joint_minus_sp` = specialist − joint); P2-A: 4/4 по направлению средних, 3/4 по seed-0 Holm, 0/4 побед H_transfer; pooled Tecator CI — только описательная чувствительность (108 записей = 36 строк × 3 сида); P2-A — отдельный эксперимент, не буквальная репликация synthetic INCONCLUSIVE; «modality matters» снят как причинный вывод (конфаунд с данными/задачей/протоколом; G0v3 не тестирует cross-modality). Вердикт-коды не изменены. Отчёты: `review/SOL62-P2-adversarial.md`, `review/SOL62-P2-counter.md`.** v0.4.2 (2026-11-20): правки волны GLM5.3 (G53-4) после независимой родительской перепроверки (`audits/parent_g534_check.json`) — GO (scoped) переформулирован как tolerance-вердикт, per-seed CI и доля порогов внутри CI (§3.3); честный ridge-on-train350: sp/ridge 1.59 вместо 1.89 (§4.4; X2-проба обучала ridge на самих test-50 — oracle-стиль); cf/eq ≈ 1 в GO-ячейках (§3.3); NL ratio: арифметическое 39.86 / геосреднее 28.38 (§3.3); P2-A: row-level bootstrap + Holm disclosure (§4.6). v0.4.1 (2026-11-19): завершены ts-хвосты X2 (X9 §7 п.6) — RevIN на 4 сидах + lr-sweep ts ($0, parent-check PASS); NL-провал частично сконфундирован масштабом (RevIN снижает 3.1–27.6×, но MASE>1), НЕ артефакт недообучения (выше lr/эпох хуже). Диагностика, frozen-вердикты G0v3 не пересмотрены. v0.4 (2026-11-18): добавлена §4.6 — валидация на РЕАЛЬНЫХ табличных данных OpenML (P2-A, LODO, parent-verified max |Δ|=0.0): TRANSFER-NOT-REPLICATED, toy-tabular NO-GO подтверждён на реальных данных. v0.3: правки по адверсариальной препроверке X2 (`review/X2-P2-critic-glm.md`) + независимая сверка родителя (`audits/parent_revision_X2.md`). Центральный нарратив «sign flip после фиксов» снят — см. §3.6.
> Источники: g0v3.json, g0v3_verdict.json, p2_tabular.json, G0v3-protocol.md, G0-gates-results.md, E-wave-review-verdict.md, p2a_results.json, parent_p2a_check.json, x2_ts_sensitivity.json, parent_x2_ts_check.py.

---

## Abstract

Предобученные числовые foundation models (numerical FM) ставят вопрос: возможен ли перенос в весах одной модели между structurally разными числовыми доменами? Мы hold-out-им семейство across modalities и оцениваем каждую модальность отдельно (без cross-modality теста); дизайн не разрешает вопрос математической универсальности. Мы переигрываем эксперимент G0v2 (NO-GO по критерию значимости) с двумя исправленными артефактами реализации (support mean-pool → k отдельных токенов; untrained family-embedding → learned UNK через family-dropout 0.25) — G0v3 — и получаем **scoped GO в tolerance-смысле** для held-out семейств SW и AR на timeseries/irregular (прохождение cutoff joint_eq ≤ 1.2 × specialist по mean-of-per-seed-ratios, 2/3 сплитов; это прохождение порога против **in-sample** specialist, а не доказанная эквивалентность — интервалы неопределённости = 95% Student t-CI по трём seed-отношениям (не row-bootstrap), у 3/4 GO-ячеек порог 1.2 внутри t-CI; joint_eq хуже specialist во всех 4 GO-ячейках на 5.6–19.2%; conditioning в этих ячейках не даёт измеримой пользы, cf/eq ∈ [0.948, 1.043]), катастрофический провал для NL (NL-ts: арифметическое среднее по сидам 39.86, геосреднее 28.38, разброс 7.8–70.1; irregular 26.35, tabular 38.55) и отсутствие transfer для tabular на текущей панели. **Ключевая честная оговорка:** смена вердикта G0v2 NO-GO → G0v3 GO на ts/irr вызвана **сменой критерия вердикта** (paired z-значимость vs specialist → ratio ≤ 1.2), а не фиксами: сырые G0v2-числа на тех же сплитах уже давали eq/sp = 1.03–1.21, практически идентичные G0v3 (§3.6). Кроме того, «specialist лучше ridge-oracle 9/9» частично in-sample-артефакт (specialist обучается и оценивается на одних 400 примерах; честный сплит 350/50 даёт sp/ridge 1.59 на AR — ridge, обученный на train-350 и оценённый на test-50; прежние 1.89 — X2-проба обучала ridge на самих test-50, oracle-стиль; §4.4), а «joint_eq хуже ridge 1.8–305×» использует диагностический oracle-знаменатель, fitted на eval-targets; против честного cross-family ridge с тем же доступом к меткам провал составляет лишь 1.01–1.99×. Внешняя проверка на четырёх реальных OpenML-датасетах (P2-A — отдельный эксперимент, не буквальная репликация synthetic tabular INCONCLUSIVE) даёт **TRANSFER-NOT-REPLICATED**: joint_eq хуже per-dataset specialist по среднему rel-MSE на 4/4 и хуже target-trained ridge на 4/4, побед по предрегистрированным H_transfer — 0/4; row-clustered bootstrap на Tecator не исключает ноль. Synthetic и real эксперименты различаются данными, задачей и протоколом; различие исходов нельзя приписать одной модальности, и сам G0v3 не тестирует cross-modality перенос. Методологический вклад: (а) критерий вердикта сам может менять знак вывода — фиксация критерия до сравнения версий обязательна; (б) rel-MSE-отношения скрывают и знаменатель, и in-sample-статус baseline — отчёт abs MSE vs честные baselines обязателен; (в) на этом toy-масштабе tolerance-прохождения held-out family видны только для SW/AR внутри temporal-модальностей, без предрегистрированного критерия «близости», предсказывающего следующее проходящее семейство.

**Ключевые слова:** numerical foundation models, cross-domain transfer, conditioned pretraining, artifact audit, rel-MSE, negative result.

---

## 1. Introduction

Числовые foundation models — быстрорастущее направление: TabPFN [1] для табличных данных, TimesFM [2] и Chronos [3] для временных рядов, MACE [4] для материаловедения. Каждая такая модель обучается на одном домене; гипотеза «универсального» numerical FM, чьи веса переносятся между structurally разными доменами (timeseries, tabular, irregular), остаётся открытой.

Программа LQM проверяет held-out-family generalization на toy-масштабе (синтетические семейства AR/NL/SW, n=400, модель ~2.8–11M параметров); дизайн hold-out-ит семейство across modalities и оценивает модальности отдельно — cross-modality перенос не тестируется. Эксперимент G0v2 (источник: `G0-gates-results.md` §4) дал NO-GO по критерию значимости: joint_eq rel-MSE > 1.5 × specialist на 2/3 сплитов. Однако аудит E06 (`E-wave-review-verdict.md` §11, `G0v2-normalization-confound-check-by-parent.md`) выявил два артефакта кода:

1. **Support mean-pool:** k=16 support-примеров усреднялись в один токен (`model_v2.py:75`), что конструктивно уничтожало ICL-сигнал — joint_eq_fewshot не мог использовать support-примеры.
2. **Untrained family-embedding:** обучение шло без family-токена (`train_g0v2.py:103`), embedding `fam_cond[C]` никогда не обучался (random init), поэтому conditioning-токен на held-out C был случайным шумом.

Оба артефакта ослабляют fewshot-канал и conditioning. **Оговорка v0.3 (§3.6):** они не являются причиной NO-GO в G0v2 на ts/irr — сырые G0v2-числа уже показывали eq/sp ≈ 1.03–1.21; NO-GO был вынесен по критерию значимости, а не ratio-порогу.

Данная статья (P2) представляет **artifact-fixed rerun** — G0v3 — с двумя исправлениями и с предрегистрированными порогами (протокол `G0v3-protocol.md`, зафиксирован 2026-11-16 до прогонов). Ключевой вопрос (v0.3): **что именно изменилось между G0v2 и G0v3 — сигнал в данных или критерий вердикта?** Ответ (§3.6): на ts/irr — критерий.

Дополнительно мы исследуем tabular-аномалию G0v1/G0v2/G0v3: rel-MSE для tabular экстремально велик (eq/sp ratio 38.6–483.6); малый naive-знаменатель может раздувать уровни rel-MSE, но сокращается в eq/sp внутри одного сида (§4.1). Проверка p2_tabular сравнивает abs MSE моделей с диагностическим ridge-oracle fit.

**Вклад (v0.3, пересобран после X2):**
- Эмпирическая картина conditioned cross-family transfer на toy-масштабе: scoped GO для SW/AR на ts/irr, провал для NL и tabular — **но знак вердикта ts/irr относительно G0v2 объясняется сменой критерия, не фиксами** (§3.6).
- Демонстрация того, что критерий вердикта (значимость vs ratio-порог) сам является конфаундером при сравнении версий эксперимента.
- Методологический урок: in-sample ceiling и oracle-знаменатель завышают разрыв joint vs baselines; честные baselines сужают «1.8–305×» до 1.01–1.99× (§4.5).
- Инфраструктурный урок: обязательный аудит кода независимой стороной перед публикацией отрицательного результата — и перед публикацией положительного тоже.

---

## 2. Setup

### 2.1. Артефакты G0v2 и их исправления в G0v3

| # | Артефакт G0v2 | Локация в коде | Влияние | Исправление G0v3 |
|---|---|---|---|---|
| 1 | Support mean-pool в один токен | `model_v2.py:75` | ICL-сигнал почти уничтожен, fewshot-arm неработоспособен | k=16 support-примеров → k отдельных токенов (x-embedding + y-embedding) |
| 2 | Untrained family-embedding на held-out C | `train_g0v2.py:103` | Conditioning-токен — случайный шум, модель не различает семейства на eval | Обучение с family-token + random family-dropout p=0.25 (заменяем на learned UNK); eval на C — через UNK |

*Источник:* `G0v3-protocol.md` §1; `E-wave-review-verdict.md` §11 п.4; родительская верификация `G0v2-normalization-confound-check-by-parent.md`.

**Важно:** нормализация target'а в G0v2 **отсутствует** во всей цепочке (`data_v2.py`, `train_g0v2.py::tensors()`, `lossf`) — проверено родителем по коду. G0v2 NO-GO не является артефактом нормализации target'а (в отличие от B0/B2, где support-стандартизация реальна). Источник: `E-wave-review-verdict.md` §3.1, §11 п.4.

### 2.2. Arms

| Arm | Ёмкость (D) | Параметры (M) | Описание |
|---|---|---|---|
| `naive` | — | — | Floor: rel-MSE ≡ 1.0 (predict-last для ts/irr, mean для tabular) |
| `specialist_C` | 192 | 2.81 | Ceiling: обучен и оценен только на C (не transfer, oracle для семейства) |
| `joint_eq` | 272 | 5.57 | Capacity ≈ 2S: обучен на A,B с conditioning ON; eval на C через UNK (честный conditioned transfer) |
| `joint_big` | 384 | 11.01 | Capacity ≈ 4S: то же, но большая модель (контроль ёмкости) |
| `joint_eq_cf` | 272 | 5.57 | Conditioning OFF: обучен на A,B без family-токена (D1-H1 axis: conditioning необходим?) |
| `joint_eq_fewshot` | 272 | 5.57 | joint_eq + k=16 support-примеров C отдельными токенами (ICL probe, исправленный) |

*Источник:* `g0v3.json` (`dims`, `params_M`); `G0v3-protocol.md` §2.

joint_eq примерно сопоставим с **суммарными параметрами двух source-специалистов** (D=192 каждый; joint_eq D=272 ≈ √2 × 192, joint_big = 2 × 192 = 384), а не с одним специалистом на семейство. Это aggregate-capacity matching (2S/4S); per-family capacity не matched.

### 2.3. Сплиты, сиды, данные

Три leave-one-family-out сплита:

| Split | Train families | Held-out family | Метка в JSON |
|---|---|---|---|
| split0 | AR, NL | SW | `split0_AR-NL-SW` |
| split1 | AR, SW | NL | `split1_AR-SW-NL` |
| split2 | NL, SW | AR | `split2_NL-SW-AR` |

3 сида на сплит: s₀ (seed = split_idx), s₁ (seed = split_idx + 100), s₂ (seed = split_idx + 200). n = 400 примеров на модальность, epochs = 40. **Семейство hold-out-ится across modalities сразу; каждая модальность оценивается отдельно** (cross-modality теста нет). Всего 3 сплита × 3 сида × (3 модальности) = 27 конфигураций.

Три модальности: **timeseries** (AR временные ряды), **tabular** (x → y регрессия), **irregular** (нерегулярные наблюдения).

*Источник:* `g0v3.json` (`config`); `G0v3-protocol.md` §3.

### 2.4. Метрика и пороги

**Относительная ошибка** (в JSON называется `mase`, но по коду `train_g0v3.py::run_timeseries` это **MSE-отношение**, не классический MASE с абсолютными ошибками; далее единообразно **rel-MSE**, `mase` — только имя поля JSON): rel = MSE(pred, y) / MSE(naive, y), где naive = predict-last для временны́х модальностей (ts/irr) и predict-mean для tabular. Данные сырые, без нормализации. Для joint-модели дополнительно считается MSE-отношение к per-family ridge oracle (`ratio_to_oracle`).

**Предрегистрированные пороги** (`G0v3-protocol.md` §4):

- **GO:** joint_eq_fewshot rel-MSE < 0.8 ИЛИ joint_eq rel-MSE ≤ 1.2 × specialist_C.
- **NO-GO:** joint_eq rel-MSE > 1.5 × specialist_C И fewshot improvement < 20% (fs_imp < 0.20). Fewshot-улучшение ≥20% поэтому только **блокирует NO-GO-ветку**; само по себе оно не является GO-критерием.
- **Промежуточно:** INCONCLUSIVE.

Majority rule: вердикт по модальности определяется по ≥2/3 сплитов.

---

## 3. Results

### 3.1. Timeseries

**Таблица 1.** Средний rel-MSE по 3 сидам, timeseries.

| Arm | split0 (SW) | split1 (NL) | split2 (AR) |
|---|---|---|---|
| naive | 1.000 | 1.000 | 1.000 |
| specialist_C | 0.806 | 0.971 | 0.780 |
| joint_eq | 0.851 | 40.376 | 0.903 |
| joint_big | 0.869 | 34.358 | 0.901 |
| joint_eq_cf | 0.864 | 35.778 | 0.900 |
| joint_eq_fewshot | 0.848 | 38.127 | 0.900 |
| **eq/sp ratio** | **1.06** | **39.86** | **1.16** |
| **Вердикт** | **GO** | **NO-GO** | **GO** |

*Источник:* `g0v3.json`; средние по 3 сидам.

**Majority-вердикт: GO (scoped)** — 2/3 сплитов (SW ratio 1.06, AR ratio 1.16) проходят порог eq ≤ 1.2 × sp. NL held-out — катастрофический NO-GO (ratio 39.86). **Природа вердикта (v0.4.2, аудит финальной волны критиков):** это tolerance-verdict («не хуже specialist более чем в 1.2×»), а не superiority — joint_eq хуже specialist на всех 4 GO-ячейках (5.6–19.2%). Per-seed ratios и 95% Student t-CI по трём seed-отношениям (mean-of-ratios; t-интервал, не row-bootstrap; `audits/parent_g534_check.json`): ts SW 1.040/1.036/1.091, mean 1.056, t-CI [0.980, 1.131]; ts AR 1.137/1.193/1.141, mean 1.157, t-CI [1.080, 1.234]; irr SW 1.146/1.085/1.036, mean 1.089, t-CI [0.952, 1.225]; irr AR 1.160/1.210/1.206, mean 1.192, t-CI [1.123, 1.261]. **У 3 из 4 GO-ячеек порог 1.2 лежит внутри t-CI** — прохождение cutoff статистически не отделено от границы, а comparator (specialist) обучен in-sample (§3.7 п.4). **Knife-edge (W3):** GO хрупок к произволу порога — при 1.15 проходят 2/4 ячеек, при 1.20 — 4/4 (irr AR mean 1.1922, в 0.008 от порога); verdict следует читать как «не отделён от границы», а не как устойчивый проход. NL-разброс между сидами: per-seed 70.1/41.7/7.8 (max/min 8.9×); арифметическое среднее 39.86 завышено одним сидом, геометрическое — **28.4**.

Fewshot не даёт значимого улучшения ни на одном сплите: fs_imp 0.004 (SW), 0.033 (NL), 0.003 (AR) — все ≪ 0.20. ICL probe не чинит NL-провал: даже с 16 support-примерами модель не может экстраполировать на нелинейную динамику.

**Интерпретация:** multi-family pretraining transfer на timeseries **работает в tolerance-смысле**, когда held-out семейство «близко» к train-семействам (SW и AR имеют общую линейную структуру): joint_eq не хуже specialist более чем в 1.2× и не лучше per-series AR(2) OLS (eq/AR(2) = 0.97–1.16, §3.7 п.1). Это не победа над честным baseline — «ниша foundation-подхода» в смысле TabPFN (pretraining beats baselines) здесь не продемонстрирована (v0.4.2, аудит финальной волны критиков). NL — «далёкое» семейство вне span train: нелинейная динамика s[t] = a·tanh(s[t−1]) − b·s[t−1]² + шум (`data_v2.py::_series`), тогда как AR — линейная авторегрессия, SW — переключающиеся линейные режимы. Модель не экстраполирует на принципиально другую (нелинейную) динамику.

### 3.2. Irregular

**Таблица 2.** Средний rel-MSE по 3 сидам, irregular.

| Arm | split0 (SW) | split1 (NL) | split2 (AR) |
|---|---|---|---|
| naive | 1.000 | 1.000 | 1.000 |
| specialist_C | 0.754 | 0.865 | 0.718 |
| joint_eq | 0.819 | 23.006 | 0.855 |
| joint_big | 0.800 | 21.410 | 0.856 |
| joint_eq_cf | 0.817 | 25.357 | 0.836 |
| joint_eq_fewshot | 0.808 | 23.572 | 0.852 |
| **eq/sp ratio** | **1.09** | **26.35** | **1.19** |
| **Вердикт** | **GO** | **NO-GO** | **GO** |

*Источник:* `g0v3.json`; средние по 3 сидам.

**Majority-вердикт: GO (scoped)** — идентичный паттерн: SW ratio 1.09, AR ratio 1.19 (GO), NL ratio 26.35 (NO-GO). Fewshot improvement: 0.013 (SW), −0.018 (NL), 0.004 (AR).

### 3.3. Tabular

**Таблица 3.** Средний rel-MSE по 3 сидам, tabular.

| Arm | split0 (SW) | split1 (NL) | split2 (AR) |
|---|---|---|---|
| naive | 1.000 | 1.000 | 1.000 |
| specialist_C | 0.015 | 0.051 | 0.007 |
| joint_eq | 7.931 | 1.896 | 1.947 |
| joint_big | 7.898 | 1.922 | 1.997 |
| joint_eq_cf | 8.066 | 1.969 | 2.093 |
| joint_eq_fewshot | 1.976 | 1.834 | 1.290 |
| **eq/sp ratio** | **483.57** | **38.55** | **323.69** |
| **Вердикт** | **INCONCLUSIVE** | **NO-GO** | **INCONCLUSIVE** |

*Источник:* `g0v3.json`; средние по 3 сидам.

**Определение ratio:** во всех таблицах eq/sp ratio и fs_imp — *среднее по сидам от per-seed отношений* (mean-of-ratios), как в `g0v3_verdict.json`. Отношение средних (ratio-of-means) даёт близкие, но иные значения (tabular split0: 537 vs 484; split2: 285 vs 324); вердикты от этого не меняются. Пересчёт: `paper/p2_tables.json` (оба варианта).

**Majority-вердикт: INCONCLUSIVE** (`g0v3_verdict.json` final; 0/3 сплитов GO). Содержательно — NO-GO: ни один arm не приближается к specialist, но формальный вердикт сохраняется (пороги не покрывают случай «fewshot помогает, но не до specialist»). Fewshot даёт улучшение на split0 (+63%) и split2 (+30%), но даже с ним joint_eq_fewshot никогда не приближается к specialist_C (0.007–0.051).

**Предрегистрированные пороги** (`g0v3_verdict.json`): на split0 fewshot-улучшение >20% **блокирует NO-GO-ветку** (но не является GO-критерием), при eq ≫ 1.5 × sp; split1 — NO-GO (нет fewshot-улучшения, eq ≫ 1.5 × sp); split2 — та же ситуация, что split0. Формально INCONCLUSIVE (пороги не покрывают случай «fewshot помогает, но не до specialist»).

**Важно:** rel-MSE для tabular может раздуваться малым знаменателем (naive = mean), но в eq/sp знаменатель сокращается внутри сида. См. §4.

### 3.4. Capacity и conditioning: joint_big и joint_eq_cf

- **joint_big** (capacity 4S, D=384): расширение модели не спасло провальные конфигурации. Для ts/irr на SW/AR разница < 0.03 rel-MSE; на NL — joint_big чуть лучше (34.36 vs 40.38 ts), но по-прежнему катастрофичен. Для tabular — без изменений.
- **joint_eq_cf** (conditioning OFF): не отличается от joint_eq. В 4 GO-ячейках cf/eq ∈ [0.948, 1.043] (12/12 per-seed ≈ 1, `audits/parent_g534_check.json`): удаление conditioning не приводило к последовательному росту loss — эффекты разнонаправленные и малые (v0.4.3). Наблюдаемый перенос в GO-ячейках поэтому связан с multi-family pretraining, а не с явным family-conditioning; это наблюдение абляции, а не доказанный механизм («transfer определяется shared structure данных» — гипотеза, совместимая с ним).

### 3.5. Итоговый вердикт G0v3

| Модальность | split0 (SW) | split1 (NL) | split2 (AR) | Majority |
|---|---|---|---|---|
| timeseries | GO (1.06) | NO-GO (39.86) | GO (1.16) | **GO (scoped)** |
| irregular | GO (1.09) | NO-GO (26.35) | GO (1.19) | **GO (scoped)** |
| tabular | INCONCLUSIVE | NO-GO (38.55) | INCONCLUSIVE | **INCONCLUSIVE** (содержательно NO-GO) |

*Источник:* `g0v3_verdict.json`; `G0-gates-results.md` §4.4.

**Центральный результат (v0.3):** conditioned cross-family transfer для временны́х модальностей на «близких» held-out семействах (SW, AR) даёт eq/sp ≤ 1.2, для «далёкого» NL ломается, для tabular отсутствует. Это **scoped GO по критерию G0v3**. **Однако сравнение с G0v2 требует §3.6:** сырые G0v2-числа на тех же сплитах уже проходили ratio-порог 1.2; NO-GO в G0v2 был вынесен по другому критерию (paired z-значимость). Фиксы артефактов улучшили fewshot-канал, но не являются причиной смены знака вердикта на ts/irr.

### 3.6. Откуда взялся sign flip: критерий, не фиксы (v0.3, X2 P0-A)

Аудит X2 нашёл сырые результаты G0v2 (`~/lqm-prototype/results/g0v2_split*.json`; родитель пересчитал независимо). На сплитах без NL в held-out:

| Split | eq/sp (ts) | eq/sp (irr) |
|---|---|---|
| split0 (SW) | 1.063 / 1.038 / 1.111 | 1.135 / 1.065 / 1.026 |
| split2 (AR) | 1.139 / 1.181 / 1.139 | 1.142 / 1.214 / 1.208 |

*(три сида на сплит; eq/naive = 0.795–0.931 — joint_eq уже бил naive.)*

Диапазон eq/sp в G0v2 на ts/irr (без NL): **1.03–1.21** — практически идентичен G0v3 (1.06–1.19). Порог G0v3 (eq ≤ 1.2 × sp) эти числа проходили бы и в G0v2. NO-GO в G0v2 был вынесен по критерию статистической значимости преимущества над specialist (paired z), который при ratio ≈ 1.05–1.2 на n=400 не срабатывает. **Следовательно:** «артефакты маскировали реальный сигнал, фиксы изменили знак вердикта» — неверная причинная атрибуция. Корректная формулировка: *сигнал частичного transfer присутствовал и в G0v2; смена критерия вердикта переклассифицировала его из NO-GO в GO; фиксы артефактов — отдельное улучшение (fewshot-канал), не причина sign flip.* Это ужесточает методологический вывод статьи: критерий вердикта должен фиксироваться до сравнения версий эксперимента.

### 3.7. Оговорки к scoped GO (v0.3, X2 P1)

1. **Преимущество над AR(2)-baseline не установлено.** Per-series AR(2) OLS на GO-сплитах даёт eq/AR(2) = 0.97–1.16 (ts) и 0.97–1.12 (irr); отношения пересекают 1 и доходят до 1.164 (`audits/x2_scripts/x2_ar_baselines.json`, родитель пересчитал). «Scoped GO» означает «не хуже in-sample specialist более чем в 1.2×» — другой comparator, не AR(2); превосходство над двухпараметровой авторегрессией не продемонстрировано.
2. **NL-провал сконфундирован с absorbing-state DGP.** ~45% таргетов NL сидят на клипе −5; RevIN-проба X2 **завершена на 4 сидах** (`audits/x2_scripts/x2_ts_sensitivity.json`, parent-check PASS): NL-ts rel-MSE raw → RevIN = 58.99→2.14 (s0), 21.46→4.12 (s1, бит-в-бит с исходной пробой), 39.28→6.76 (s2), 31.52→10.19 (s3) — снижение 3.1–27.6× на всех сидах (геометрическое среднее фактора **7.1×**, независимый пересчёт `audits/parent_g534_check.json`; остаточный диапазон rel-MSE **2.14–10.19**), **но rel-MSE остаётся >1** (joint всё ещё хуже naive). **GO-сплиты (SW/AR) RevIN-пробой не покрывались** — утверждение «нормализация не меняет GO» является решением о фризинге frozen-вердикта, а не проверенным фактом (v0.4.2, аудит финальной волны критиков). «Фундаментальный предел нелинейного transfer» не доказан — часть провала объясняется нормализацией входов при absorbing-state динамике, но не устраняется полностью. **Диагностика, не пересмотр frozen-вердикта G0v3.**
3. **Fewshot-зонд скомпрометирован.** Support берётся из eval-множества, канал не тренируется; честный ICL-trained probe X2 (`x2_probes.json`) даёт fs хуже zero-shot на 2/2 проверенных конфигурациях (2.02 vs 1.86; 1.75 vs 1.30). Fewshot-улучшения в Table 3 не свидетельствуют об ICL-способности.
4. **Порог внутри t-CI.** У 3 из 4 GO-решений порог 1.2 лежит внутри 95% Student t-CI среднего трёх per-seed отношений (mean-of-ratios; не row-bootstrap) — прохождение cutoff статистически не отделено от границы; comparator обучен in-sample. **Conditioning не является измеримым носителем эффекта в GO-ячейках (v0.4.2 G53-4, v0.4.3 уточнение):** cf-абляция на всех 4 GO-ячейках даёт joint_eq_cf/joint_eq ∈ [0.948, 1.043] (12/12 per-seed отношений ≈ 1, `audits/parent_g534_check.json`) — удаление conditioning не приводит к последовательному ухудшению joint на GO-сплитах. Наблюдаемый перенос в GO-ячейках поэтому связан с «multi-family pretraining», а не с «conditioned transfer»; это вывод абляции на 4 ячейках, а не доказанный общий механизм; conditioning может быть важен для NL/табличных конфигураций, но в GO-ячейках его польза не измерима.

---

## 4. Tabular artifact check

### 4.1. Мотивация

rel-MSE для tabular аномален: joint_eq rel-MSE 1.9–7.9 (split0–2), ratio eq/sp 38.55–483.57 (точные mean-of-ratios: 483.57/38.55/323.69). Нужно разделять два вопроса. (а) Раздувает ли малый naive-знаменатель (mean) *абсолютные уровни* rel-MSE даже при разумной abs MSE? Да, возможно. (б) Объясняет ли он *отношение eq/sp*? Нет: внутри одного сида naive-знаменатель сокращается в eq/sp = MSE_eq/MSE_sp, поэтому «NO-GO = артефакт знаменателя» для eq/sp не может быть верен по построению. Проверка p2_tabular работает с abs MSE и diagnostic ridge; гипотеза «уровни раздуты знаменателем» тестируется через train-mean-proxy (§4.4), а не через eq/sp.

### 4.2. Протокол

Предрегистрированный протокол `p2_run_check.py` (запущен ONCE, ~1 s). Абс. MSE моделей восстановлены как rel-MSE × naive_mse (знаменатель регенерирован тем же seed, что и в G0v3). Сравнение:

- **ridge-oracle:** ridge regression (λ = 1) на X → Y — fitted на самих eval-targets. Это диагностический fit к оценённым ответам, **не** нижняя граница линейного класса и не честный baseline (даже unpenalized минимизация empirical error не ограничивала бы ошибку будущего честного алгоритма).
- **train-mean-proxy:** знаменатель с mean другой выборки того же семейства (seed + 7777) — proxy, не реальные train-данные (C не входил в train).
- **Пороги:** ARTIFACT-CONFIRMED если ≥2/3 NL-сплитов имеют mase_trainmean < 1 И eq/ridge ≤ 1.2; ARTIFACT-REFUTED если ≥2/3 NL имеют eq/ridge > 2.0.

### 4.3. Результаты

**Таблица 4.** Tabular artifact check: abs MSE, ridge-oracle, и отношения.

| Конфигурация | Held-out | naive_mse | ridge-oracle | eq abs MSE | eq/ridge | sp/ridge |
|---|---|---|---|---|---|---|
| split0_s0 | SW | 6.52 | 0.71 | 19.91 | 28.2 | 0.13 |
| split0_s1 | SW | 6.14 | 0.75 | 23.76 | 31.7 | 0.07 |
| split0_s2 | SW | 1.76 | 0.27 | 29.70 | 111.2 | 0.14 |
| split1_s0 | NL | 9.33 | 7.78 | 20.45 | 2.63 | 0.05 |
| split1_s1 | NL | 18.83 | 17.35 | 33.38 | 1.92 | 0.05 |
| split1_s2 | NL | 14.84 | 14.12 | 25.60 | 1.81 | 0.06 |
| split2_s0 | AR | 10.03 | 0.085 | 26.01 | 305.5 | 0.56 |
| split2_s1 | AR | 6.78 | 0.094 | 9.14 | 97.1 | 0.64 |
| split2_s2 | AR | 8.78 | 0.088 | 16.70 | 190.7 | 0.69 |

*Источник:* `p2_tabular.json`; `RESULTS.md` (таблица).

### 4.4. Вердикт и интерпретация

**Формальный вердикт: INCONCLUSIVE** (`p2_tabular.json`, `verdict.final`; `RESULTS.md`).

- ARTIFACT-CONFIRMED: 0/3 NL-конфигураций (mase_trainmean 1.16–1.77, все > 1).
- ARTIFACT-REFUTED: 1/3 NL-конфигураций (split1_s0 eq/ridge 2.63 > 2.0; split1_s1 1.92, split1_s2 1.81 — оба ≤ 2.0).
- Пороги не достигнуты.

**Содержательные выводы:**

1. **Гипотеза «tabular-провал = артефакт знаменателя» не поддержана.** Смена знаменателя eval-mean → train-mean-proxy меняет rel-MSE joint_eq на 0.001–1.03 для NL-конфигураций (NL split1_s0: 2.19 → 1.16, всё равно > 1; все три NL mase_trainmean = 1.16–1.77 > 1) и до 1.86 по всем 9 конфигурациям (максимум — SW split0_s2: 16.87 → 15.01, остаётся ≫ 1). Знаменатель не объясняет уровни провала; eq/sp им не объясняется по построению (§4.1).

2. **joint_eq хуже diagnostic target-trained ridge на всех 9/9** (eq/ridge 1.8–305×) — но ridge обучен на eval-targets и не является честным baseline (см. §4.5: против честного cross-family ridge провал лишь 1.01–1.99×). Крайняя точка 305× — эффект знаменателя, не разрыв моделей: на split2_s0 (AR) ridge-oracle MSE = 0.085 при naive_mse = 10.03, т.е. ridge_oracle/naive = 0.0085 (s1: 0.0139, s2: 0.0100; родительский пересчёт `audits/parent_astra_p2_check.json`) — AR-таргеты почти идеально линейно предсказуемы, и любое отношение к этому почти нулевому знаменателю взрывается.

3. **specialist_C лучше ridge-oracle на 9/9 in-sample** (sp/ridge 0.05–0.69) — **оговорка v0.3 (X2 P0-B):** specialist обучается и оценивается на одних и тех же 400 примерах (`train_g0v3.py:101/110`); это in-sample fit, не генерализация. Честная проба X2 со сплитом 350/50 (`x2_probes.json`, родитель сверил): split2_s1 (AR) sp/ridge(test50) = **1.89** — специалист хуже ridge вне выборки; split1_s1 (NL) sp/ridge(test50) = 0.18 — преимущество сохраняется. «9/9» нельзя интерпретировать как «specialist-обучение генерализуется лучше OLS». **Поправка v0.4.2 (G53-4, независимый родительский пересчёт `audits/parent_g534_check.json`):** ridge в X2-пробе обучен на самих test-50 примерах — это ещё один oracle-стиль baseline. Честный ridge (train-350 → eval test-50) на AR даёт MSE 0.0719 против 0.0608 у probe-варианта, и **sp/ridge = 1.59 вместо 1.89**; на NL честное отношение **0.113 вместо 0.180**. Три ridge-сценария различаются явно: §4.2 diagnostic ridge (видит все 400 eval-targets), X2-проба (обучен на test-50), §4.5 честный cross-family ridge (train других семейств, 800 примеров). При held-out specialist и train-only conditioning-статистиках sp/ridge = **1.63–2.13** (AR s0–s2, `audits/x2_scripts/x2_heldout.json`).

4. **Урок для P2 (v0.3):** tabular-NO-GO сохраняется против честного baseline (§4.5), но его величина на порядок меньше заявленной. Формулировка «артефакты меняют знак вердикта» заменена на «критерий вердикта меняет знак» (§3.6).

### 4.5. Честные baselines (v0.3, X2 P0-C)

X2 построил честный cross-family ridge (обучен на A+B → eval на C, без доступа к eval target) и два Monte Carlo floor-предиктора (`audits/x2_scripts/x2_baselines.json`; родитель пересчитал отношения независимо). В отличие от oracle, честный ridge не видит целевые ответы C; но он обучен на 800 примерах других семейств против 400 in-sample у specialist — сравнение с specialist не capacity-matched.

| Метрика | Заявлено (target-trained ridge) | Честно (v0.3) |
|---|---|---|
| eq/ridge, 9 конфигураций | 1.8–305× | **1.01–1.99×** (все 9 > 1) |
| eq/floor_gC (MC-предиктор из истинной формулы C) | — | 1.35–15.3× |
| eq/floor_gAB (MC-предиктор из известных семейств) | — | см. `x2_baselines.json` |
| floor_gC сам по себе | — | rel-MSE ≈ 0.93–1.11 (задача почти не решаема лучше naive без знания семейства) |

**Интерпретация:** провал joint-претрейна на tabular реален (все 9 конфигураций хуже честного ridge), но «в 305 раз хуже линейного потолка» — артефакт target-trained ridge: ridge, видящий все eval-targets, на AR-сплитах достигает rel-MSE 0.09–0.12, что недостижимо ни для одной модели без утечки. Честный разрыв — до 2×, а MC-floor задачи сам ≈ 0.93–1.11 rel-MSE: значительная часть «провала» — нерешаемость задачи без family-знания, а не дефект претрейна.

### 4.6. Валидация на РЕАЛЬНЫХ табличных данных (v0.4, P2-A, OpenML LODO)

Toy-tabular NO-GO (§4.5) мог быть артефактом синтетического генератора `gen_tabular` (family-specific dynamics на латенте). Чтобы проверить, сохраняется ли провал joint-претрейна на реальных данных, мы провели **P2-A** — leave-one-dataset-out (LODO) на четырёх регрессионных датасетах OpenML (протокол `protocols/p2a_openml_tabular_protocol.md`, заморожен ДО прогона, коммит `19facf1`; $0, локальный MPS, 508.5s).

**Данные:** boston (OpenML 531, 506×11, MEDV), auto_price (195, 159×14, price), tecator (505, 240×124, fat), strikes (549, 625×6, strike_volume). Спектры tecator записаны на приборе Tecator Infratec Food and Feed Analyzer (Tecator AB); данные — public domain по оригинальной permission note (редистрибуция требует приложения note; см. `planning/LICENSE-audit.md`). Отбор a priori по правилу ≥6 numeric feats ∧ ≥150 rows ∧ numeric target (НЕ по исходу); sensory/pollen/cpu/election2000 отброшены (правила исключения — в протоколе). Preprocessing fit на train only: first-16 numeric feats (zero-pad до 16 под `tab_embed`), standardize по train-статистикам, split 70/15/15. Каждый датасет = «family»; joint обучается на трёх других, eval на held-out TEST.

**Таблица 6.** rel-MSE (mean over 3 seeds; naive=1; ниже = лучше; **bold = минимум строки**; ridge = target-trained ridge). Источник: `results/p2a/p2a_results.json`, родительский пересчёт `audits/parent_p2a_check.json` (max |Δ|=0.0 по сохранённым скалярам; parent-recheck читает сохранённый ridge-скаляр, не переобучает ridge построчно).

| dataset | specialist_C | joint_eq | joint_big | joint_eq_cf | fewshot | ridge |
|---|---|---|---|---|---|---|
| boston | **0.140** | 1.715 | 1.610 | 1.699 | 1.548 | 0.364 |
| auto_price | **0.253** | 2.768 | 2.775 | 2.381 | 2.759 | 0.301 |
| tecator | 0.976 | 1.392 | 1.339 | 1.371 | 1.295 | **0.871** |
| strikes | **0.969** | 1.281 | 1.330 | 1.445 | 1.149 | 0.986 |

**Вердикт: TRANSFER-NOT-REPLICATED.** Три слоя нужно разделять (v0.4.4, Astra full-review). (а) *Направление (средние по 3 сидам):* `joint_eq` хуже `specialist_C` на **4/4**, хуже target-trained `ridge` на **4/4**, хуже mean-naive (rel-MSE>1) на всех. (б) *Инференциальный тест на seed-0 строках (paired row-bootstrap, `audits/parent_p2a_check.json`; поле `joint_minus_sp` вычисляется как specialist − joint, поэтому отрицательные значения означают «joint хуже»):* Holm-значимы **3/4** — boston Δ −1.613 CI [−1.865, −1.422]; auto_price Δ −2.403 CI [−4.773, −1.342]; strikes Δ −0.328 CI [−0.845, −0.128]; tecator Δ −0.326 CI [−0.713, +0.293], Holm p ≈ 0.104 — ноль не исключён. (в) *Предрегистрированные гипотезы:* H_transfer (joint<specialist на ≥3/4 со значимым CI) → **0/4 побед**; H_classical (joint<ridge) → **0/4**. fewshot (16 support-строк из целевой таблицы) не спасает. **Row-clustered bootstrap по всем 3 сидам (v0.4.4, post hoc, conditional on fitted seeds; `audits/astra_tecator_rowclustered.json`, родительский пересчёт воспроизвёл расчёт критика):** при совместной перевыборке test-строк со всеми их seed-предсказаниями (estimand: Σ(se_sp−se_joint) по сидам / Σ ny; B=2000, seed 20261118) интервал на **tecator включает ноль**: Δ −0.416, CI [−0.765, +0.232]; boston [−1.820, −1.384], auto_price [−6.511, −1.540], strikes [−1.288, −0.156] ноль не включают. Наивный pooled-вариант (108 записей = те же 36 test-строк × 3 сида, `audits/parent_g534_check.json`: Δ −0.416, CI [−0.660, −0.106], Holm p = 0.008) **не сохраняет группировку по строке и снимается как инференциальное утверждение**; прежняя формулировка «4/4 значимы, вердикт устойчив к единице bootstrap» снята. Row-clustered интервалы — post hoc, не предрегистрированные и не simultaneous; они описывают неопределённость на этих таблицах при фиксированных сидах, не на новых таблицах. Итоговый вердикт опирается на слой (а) 4/4 по направлению + ridge 4/4 + mean-naive, при 0/4 побед по предрегистрации.

**Значение для P2.** На этих четырёх реальных датасетах toy-архитектура + LODO с 3 источниками **не даёт ни одной победы над target-trained specialist или target-trained ridge** (0/4 по обеим предрегистрированным гипотезам) — это не утверждение об отсутствии переносимой репрезентации вообще. Specialist на целевой таблице dramatically лучше там, где задача обучаема (boston 0.14 vs 1.72 — 12×). Synthetic ts/irr GO (scoped) и real-tabular провал получены в экспериментах, различающихся данными, задачей, бюджетом целевых меток и протоколом (LODO vs leave-one-family-out); **модальность сконфундирована со всеми этими факторами и не может быть выделена как причина** (v0.4.3; G0v3 также не проводит cross-modality тест). Ridge ≤0.99 на всех 4 (лучше naive), joint >1 — классический baseline не побеждён, согласуется с §4.5. P2-A — отдельный эксперимент на реальных данных, а не буквальная репликация synthetic tabular INCONCLUSIVE (§3.3): вердикты дополняют друг друга, но это не один и тот же тест, повторённый дважды.

**Оговорки P2-A.** (1) 4 датасета, 3 обучающих источника на LODO — мало для foundation-переноса; это НЕ опровержение LQM-концепции вообще, а фиксация: текущая toy-архитектура + 3-source LODO не даёт tabular-переноса. (2) n_feat=16 (tecator 124→16 first-schema теряет спектральную информацию). (3) Масштабирование (больше источников, pretrained backbone типа TabPFN) — future work; P2-A тестирует именно нашу toy-архитектуру, не SOTA tabular FM. (4) **Ridge в Таблице 6 — target-trained** (обучен на целевых ответах), не честный cross-family baseline; «joint хуже ridge 4/4» — сравнение с диагностическим fit, а не с честной линейной моделью. Честный cross-family ridge для P2-A не строился. (5) Row-clustered интервалы (§4.6) — post hoc, conditional on fitted seeds; tecator-интервал включает ноль, поэтому значимость на tecator не заявляется ни в одном варианте агрегации.

---

## 5. Related work

**Tabular foundation models.** TabPFN [1] (arXiv:2207.01848) — наиболее известный пример: transformer, предобученный на синтетических данных из Bayesian neural network prior, показывает конкурентоспособность с tuned ML на реальных табличных задачах. TabPFN v2 (Nature 2025) масштабирован до 10M строк; TabPFN-3.5 расширен до 100M+ [verified: corpus]. В отличие от нашей работы, TabPFN оперирует в одном домене (tabular) и не тестирует кросс-доменный перенос.

**Multi-task и multi-domain transfer.** Идея обучения одной модели на нескольких structurally разных доменах исследовалась для временны́х рядов: TimesFM [2] (Google, decoder-only на синтетических + реальных рядах), Chronos [3] (Amazon, T5 на квантизованных рядах), MOIRAI-2 (masked encoder, универсальный TS FM). Все они остаются в домене временны́х рядов — кросс-модальный перенос (timeseries → tabular → irregular) не является их целевой задачей [unverified: no direct cross-modality FM papers found].

**Артефакты и критерии в машинном обучении.** Работы по reproducibility crisis (Pineau et al., NeurIPS 2019–2022) документируют, что артефакты пайплайна (нормализация, leakage, баги реализации) могут инвертировать выводы. Наш кейс добавляет менее обсуждаемый конфаундер: **критерий вердикта** — при одних и тех же сырых числах смена «значимость vs ratio-порог» переклассифицировала NO-GO в GO (§3.6). [verified: данная работа]

**Numerical foundation models: общий ландшафт.** Обзоры numerical FM (E03, `E-wave-review-verdict.md` §4) выделяют: MLIP для материаловедения (MACE/CHGNet/M3GNet), PDE-решатели (FNO/DeepONet/Poseidon), world models (DreamerV3/TD-MPC2). Ни одна из этих работ не тестирует кросс-доменный перенос в весах одной модели — это остаётся открытым вопросом [verified: corpus, E03].

---

## 6. Limitations

1. **Toy-масштаб.** n = 400 примеров на модальность, модель 2.8–11M параметров. Результаты не экстраполируются на production-масштаб (25M+, реальные данные). TabPFN-урок: масштаб может обратить NO-GO.

2. **Синтетические семейства.** AR/NL/SW — три toy-семейства с известной структурой. «Близость» SW/AR vs «далёкость» NL может быть артефактом выбора именно этих трёх семейств, а не общим свойством.

3. **Метрика rel-MSE (поле JSON `mase`).** Знаменатель (naive-forecast) может раздувать абсолютные уровни для tabular — см. §4; в eq/sp он сокращается внутри сида. Даже с поправкой на abs MSE tabular-провал сохраняется.

4. **Ridge-oracle — диагностический fit, не честный baseline и не нижняя граница.** Обучен на eval-targets; это diagnostic fit к оценённым ответам, а не достижимый на train baseline и не нижняя граница линейного класса. Честный cross-family ridge добавлен в v0.3 (§4.5): разрыв joint_eq сужается с «1.8–305×» до 1.01–1.99×.

5. **specialist_C — in-sample ceiling.** Обучен и оценен на одних 400 примерах; честный сплит 350/50 на AR даёт sp/ridge 1.59 против честного ridge-on-train350 (1.89 в X2-пробе — ridge обучен на test-50; §4.4, v0.4.2). Полный re-run G0v3 с честным specialist-сплитом не проведён (future work).

6. **NL-провал частично объясняется DGP.** Absorbing-state клип −5 (≈45% таргетов) + отсутствие нормализации входов; RevIN-проба **завершена на 4 сидах** (снижение rel-MSE 3.1–27.6×, но >1 на всех; §3.7 п.2). lr-sweep ts (seed1): 3e-4→21.46, 1e-3→38.06, 3e-3→129.63, epochs120→50.83 — выше lr / дольше обучение = хуже; **недообучение не воспроизводится как объяснение в проверенных точках (lr 3e-4…3e-3, epochs 40/120, один сид)** — скан односидовый, более широкие утверждения данными не поддержаны (v0.4.2, аудит финальной волны критиков). «Фундаментальный предел» — сильная формулировка, не доказанная текущим дизайном; нормализация смягчает, но не устраняет провал.

7. **Train-mean-proxy — proxy, не реальные train-данные.** Другая выборка того же семейства (seed+7777); C не входил в train G0v3, поэтому реальный train-mean для C не существует.

8. **Абс. MSE восстановлены из rel-MSE × регенерированный naive_mse.** Совпадение seed-логики с `train_g0v3.py` проверено по коду (`data_seed = seed * 100 + gidx`), но не по весам моделей (веса не сохранялись). X2 независимо подтвердил регенерацию: naive_mse_regen_maxdiff = 0.0.

9. **Бюджет $0, локально MPS.** Все прогоны — на одном MacBook Air M5; результаты детерминированы (фиксированные seeds), но аппаратная воспроизводимость не гарантирована.

10. **Нет кросс-модального теста (v0.4.3 уточнение).** G0v3 тестирует кросс-семейный перенос внутри одной модальности, а не кросс-модальный (timeseries → tabular). Различие исходов synthetic vs real (§4.6) сконфундировано с данными, задачей и протоколом — «модальность решает» не является изолированным причинным выводом этого дизайна. Кросс-модальный тест — следующий шаг.

11. **Tabular-провал сохраняется на реальных данных, но на малом числе источников (v0.4, P2-A §4.6; v0.4.3 уточнение).** LODO на 4 датасетах OpenML (3 обучающих источника) даёт TRANSFER-NOT-REPLICATED: joint хуже specialist 4/4 и хуже ridge 4/4 **по направлению средних**; seed-0 Holm-значимость 3/4; побед по предрегистрированным H_transfer/H_classical — 0/4. Это отдельный эксперимент, не буквальная репликация synthetic INCONCLUSIVE; 3 источника — мало для foundation-переноса; результат не опровергает LQM-концепцию вообще и не тестирует SOTA tabular FM (TabPFN). Масштабирование числа источников и pretrained backbone — future work.

12. **Адверсариальная волна X2 — частично закрыта:** ~~lr-sweep для ts-модальности~~ **выполнен** (выше lr хуже, §3.7/limitations #6); ~~RevIN на сидах 2–3~~ **выполнен на 4 сидах** (parent-check PASS, `audits/parent_x2_ts_check.py`). **Осталось:** полный re-run G0v3 с честным specialist-сплитом, сравнение с TabPFN.

---

## 7. Adversarial appendix (аудит E06)

Данный раздел документирует найденные артефакты G0v2, без которых P2 не имеет смысла — это адверсариальная оптика к собственному эксперименту.

### 7.1. Обнаружение артефактов

Аудит E06 (`E-wave-review-verdict.md`; модель glm-5.3) проверил код G0v2 (`model_v2.py`, `train_g0v2.py`) и выявил два артефакта (подтверждены родителем):

1. **Support mean-pool** (`model_v2.py:72,75`): k=16 support-примеров усреднялись в один токен. Это конструктивно ослабляет ICL-зонд: модель получает 1 вектор вместо 16 отдельных примеров, каждый из которых несёт информацию о соответствии (x, y). Деталь: mean-pool применяется ПОСЛЕ проекции в embedding-пространство, поэтому информация о структуре support-батча теряется необратимо.

2. **Untrained family-embedding** (`train_g0v2.py:103`; `model_v2.py:40`): обучение шло без family-токена — `fam_cond` не участвовал в forward и не получал градиентов. На eval для held-out C embedding `fam_cond[C]` имел random init. Conditioning-токен был шумом → модель не могла conditioned-transfer даже при наличии сигнала в весах.

### 7.2. Что НЕ является артефактом G0v2

- **Нормализация target'а** — проверена родителем: отсутствует во всей цепочке. G0v2 NO-GO не является артефактом нормализации.
- **Нормализация support** — в G0v2 support-примеры НЕ стандартизируются (в отличие от B0/B2, где `b0_data.py:110` делает z-score standardisation). Это отдельный артефакт B0/B2, не G0v2.

### 7.3. Урок: обязательный аудит перед NO-GO — и фиксация критерия (v0.3)

Отрицательный результат требует безупречной методологии — иначе критика «вы просто плохо обучили» неопровержима. Наш опыт после адверсариальной препроверки X2 показывает более тонкую картину:

- **Два бага ослабляли fewshot-канал** (mean-pool, untrained embedding). Их фикс — реальное улучшение инфраструктуры.
- **Но sign flip вердикта на ts/irr вызван сменой критерия**, не фиксами (§3.6): сырые G0v2-числа уже проходили ratio-порог. Прежняя формулировка «баги маскировали сигнал» была причинной ошибкой — обнаружена только независимым критиком с доступом к сырым артефактам обеих версий.
- **Аудит должен быть независимым** (другой моделью/человеком, с доступом к полному коду и сырым результатам всех версий).
- **Предрегистрация порогов** не заменяет аудит: пороги защищают от post-hoc подгонки внутри версии, но не от смены критерия между версиями.

**Рекомендация:** для negative и positive results в ML — (1) обязательный code audit независимой стороной; (2) критерий вердикта фиксируется один раз и не меняется между версиями эксперимента без явной декларации.

---

**Раскрытие использования LLM.** Большие языковые модели использовались в исследовательском процессе, а не в измеряемой системе: (1) адверсариальная ревизия и арбитраж черновиков и claim'ов (мультимодельные волны критиков; каждая принятая правка независимо перепроверена против shipped JSON-артефактов); (2) помощь в написании английской версии. Ни одна LLM не участвовала в генерации данных, обучении моделей или вычислении метрик — все числа получены детерминированными скриптами по предрассчитанным артефактам. «Независимая верификация» в этой работе означает отдельно написанный детерминированный recompute-скрипт, а не человеческую или внешнелабораторную репликацию.

## 8. Reproducibility

### 8.1. Артефакты и код

- **G0v3 results:** `results/gates/g0v3.json` — все 27 конфигураций (9 keys × 3 модальности × 6 arms).
- **G0v3 verdict:** `results/gates/g0v3_verdict.json` — per-split и final вердикты по предрегистрированным порогам.
- **P2 tabular check:** `results/p2/p2_tabular.json` — abs MSE, ridge-oracle, train-mean-proxy для всех 9 конфигураций.
- **Протокол:** `protocols/G0v3-protocol.md` — предрегистрирован до прогонов (2026-11-16).
- **Код:** `src/train_g0v3.py` (обучение), `src/model_v3.py` (архитектура с фиксами), `src/p2_run_check.py` (tabular artifact check).
- **Аудит:** `audits/E-wave-review-verdict.md` §11, `audits/G0-gates-results.md` §4.
- **P2-A (real tabular, v0.4):** `results/p2a/preds.json` (per-row se/ny), `results/p2a/p2a_results.json` (relmse), `results/p2a/run.log` (508.5s); данные `data/p2a/dataset_{531,195,505,549}.pq` + `sources.json`; протокол `protocols/p2a_openml_tabular_protocol.md` (заморожен до прогона, коммит `19facf1`); код `src/p2a_openml.py`; родительская проверка `audits/parent_p2a_check.py` + `.json` (max |Δ|=0.0).
- **X2 ts-sensitivity (v0.4.1, диагностика NL-конфаунда):** `audits/x2_scripts/x2_ts_sensitivity.py` (RevIN 4 сида + lr-sweep ts, CPU, 6868s, $0), `results/x2_ts/x2_ts_sensitivity.json` + `run.log`; родительская проверка `audits/parent_x2_ts_check.py` + `results/x2_ts/parent_check.txt` (PASS: seed1 бит-в-бит с исходной пробой X2, RevIN снижает 3.1–27.6× но >1, lr-sweep исключает недообучение). Frozen-вердикты G0v3 не пересмотрены.

### 8.2. Воспроизведение

```bash
# G0v3 (требуется MPS, ~1–2 ч, $0)
cd ~/lqm-evidence
python3 src/train_g0v3.py

# Вычисление вердикта
python3 src/g0v3_verdict.py

# Tabular artifact check
make reproduce p2_check   # или python3 src/p2_run_check.py
```

Все seed'ы фиксированы: `config.seeds = 3`, `split_idx` и `seed * 100 + gidx` для генерации данных. Детерминированность проверена: три прогона дают идентичные результаты (воспроизводимость в пределах одной машины).

### 8.3. Вычислительный бюджет

- G0v3: ~8141 s (~2.3 ч) на MacBook Air M5, 16 GB, $0.
- Tabular artifact check: ~1 s, $0.
- P2-A (real OpenML LODO): ~508 s, CPU, $0.
- X2 ts-sensitivity (RevIN 4 сида + lr-sweep ts): ~6868 s (~1.9 ч), CPU, $0.
- Полный бюджет P2: $0.

---

---

## Аннотация-ревизия родителя (2026-11-18, v0.2 → v0.3)

### Ревизия v0.2 (до волны X)

Независимая сверка всех чисел черновика с сырыми артефактами (`g0v3.json` — пересчёт всех 27 конфигураций, `g0v3_verdict.json`, `p2_tabular.json`) и кодом (`train_g0v3.py`, `data_v2.py`, `p2_run_check.py`, `g0v3_verdict.py`):

**Подтверждено без изменений:** Tables 1–3 (все arms × все сплиты, бит-в-бит из g0v3.json), eq/sp mean-of-ratios (1.06/39.86/1.16 ts; 1.09/26.35/1.19 irr; 483.57/38.55/323.69 tab), fs_imp (0.004/0.033/0.003 ts; 0.013/−0.018/0.004 irr), Table 4 (все 9 строк abs MSE/ridge/eq/ridge/sp/ridge), вердикты g0v3 (scoped GO ts/irr, INCONCLUSIVE tabular) и p2_tabular (INCONCLUSIVE, artifact_confirmed 0/3, refuted 1/3).

**Исправлено в v0.2:** «7/9» → 9/9 (in-sample, см. v0.3); диапазон tabular ratio 38.55–483.57; «Лоренц» → tanh-квадратичная динамика; Δ rel-MSE ≤1.03 (NL) / ≤1.86 (все 9); определение mean-of-ratios (§3.3).

### Ревизия v0.3 (после адверсариальной препроверки X2, glm-5.3)

Родитель независимо пересчитал load-bearing находки X2 (без переиспользования скриптов ребёнка):

1. **P0-A подтверждён:** сырые `~/lqm-prototype/results/g0v2_split*.json` дают eq/sp на ts/irr (без NL) = 1.026–1.214, eq/naive = 0.795–0.931 — практически идентично G0v3. Sign flip = смена критерия. Нарратив «фиксы изменили знак» снят (abstract, intro, §3.5–3.6, §5, §7.3).
2. **P0-B подтверждён:** `train_g0v3.py:101/110` — specialist train==eval на 400 примерах; проба X2 со сплитом 350/50: sp/ridge(test50) = 1.885 (AR split2_s1), 0.180 (NL split1_s1) — `x2_probes.json` сверен. «9/9 лучше oracle» помечено как in-sample (§4.4, limitations).
3. **P0-C подтверждён:** отношения eq/ridge_cross из `x2_baselines.json` пересчитаны родителем: min 1.012, max 1.988, все 9 > 1; eq/floor_gC = 1.35–15.26. Добавлен §4.5.
4. **P1 подтверждены:** eq/AR(2) на GO-сплитах 0.968–1.164 (пересчёт из `x2_ar_baselines.json`); ICL-trained probe fs хуже zs на 2/2 (`x2_probes.json`); RevIN-проба 21.5→4.1 — из stdout прогона X2 (незавершённые сиды зафиксированы как ограничение).

**Формальные вердикты по протоколам не изменены** (дети не вправе их менять): G0v3 scoped GO (ts/irr) / INCONCLUSIVE (tabular); p2_tabular INCONCLUSIVE. Изменены причинная атрибуция sign flip, статус baselines и сила формулировок — в сторону ужесточения.

СТАТУС: ЗАВЕРШЁН (ревизия родителя v0.3, 2026-11-18)

### Ревизия v0.4.4 (2026-11-20, волна Astra full-review `deleg_e338ad8d`, отчёт `review/ASTRA-P2.md`)

Правки после независимого родительского пересчёта (`planning/ASTRA-arbitration.md`):
1. Заголовок сужен до toy-масштаба и смены критерия решения; «fundamental question / universality» убраны из abstract/intro.
2. Метрика единообразно **rel-MSE** (поле JSON `mase` сохранено как имя поля); capacity matching описан как aggregate (2S/4S), не per-family.
3. Hold-out семейства across modalities явно; cross-modality теста нет; fewshot >20% блокирует NO-GO-ветку, но не GO-критерий.
4. ridge-oracle — диагностический fit на eval-targets, не нижняя граница линейного класса; единицы AR oracle добавлены (ridge_oracle/naive = 0.0085/0.0139/0.0100, `audits/parent_astra_p2_check.json`) — 305× есть эффект знаменателя.
5. P2-A: ridge в Таблице 6 — target-trained; row-clustered bootstrap по 3 сидам выполнен (`audits/astra_tecator_rowclustered.json`, родитель воспроизвёл расчёт критика): tecator Δ −0.416 CI [−0.765, +0.232] включает ноль; наивный pooled [−0.660, −0.106] снят как инференциальное утверждение; «4/4 значимы» снято.
6. RevIN-проба завершена на 4 сидах (снижение rel-MSE 3.1–27.6×, остаток >1 на всех); формулировки «недообучение исключено» ограничены проверенными точками.

**Формальные вердикты не изменены:** G0v3 scoped GO (ts/irr) / INCONCLUSIVE (tabular); p2_tabular INCONCLUSIVE; P2-A TRANSFER-NOT-REPLICATED.

СТАТУС: ЗАВЕРШЁН (ревизия родителя v0.4.4, 2026-11-20)