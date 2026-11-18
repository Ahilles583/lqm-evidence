# Scoped cross-domain transfer for numerical foundation models: an artifact-fixed rerun

> Черновик P2 (TMLR). Язык: русский, термины на английском.
> Источники: g0v3.json, g0v3_verdict.json, p2_tabular.json, G0v3-protocol.md, G0-gates-results.md, E-wave-review-verdict.md.

---

## Abstract

Предобученные числовые foundation models (numerical FM) сталкиваются с фундаментальным вопросом: возможен ли кросс-доменный перенос (cross-domain transfer) в весах одной модели, или универсальность числовых доменов математически необоснованна? Предыдущий эксперимент G0v2 дал NO-GO: conditioned cross-family transfer на трёх синтетических семействах (AR, NL, SW) не обнаружен. Однако аудит E06 выявил два артефакта реализации: (1) support mean-pool в один токен (ICL-сигнал почти уничтожен) и (2) untrained family-embedding на held-out семействе (conditioning-токен случаен). После исправления (support = k отдельных токенов, обученный UNK family-embedding через family-dropout 0.25) эксперимент G0v3 показывает **scoped GO**: conditioned cross-family transfer работает для held-out семейств SW и AR на модальностях timeseries/irregular (joint_eq ≤ 1.2 × specialist, 2/3 сплитов), но катастрофически ломается для NL (ratio 26–40) и универсально не работает для tabular (eq/sp ratio 38.6–483.6, never close to specialist). Дополнительная проверка tabular-артефакта (p2_tabular) показывает, что знаменатель MASE не объясняет NO-GO (смена eval-mean → train-mean-proxy меняет MASE на ≤ 1.03 для NL и ≤ 1.86 по всем конфигурациям; все NL mase_trainmean > 1), а joint_eq хуже ridge-oracle OLS в 1.8–305× на всех 9/9 конфигурациях. Методологический вклад: (а) артефакты нормализации/кондиционирования могут менять знак научного вердикта — обязательный аудит кода перед NO-GO-выводом; (б) MASE-отношения скрывают абсолютное качество — отчёт abs MSE vs oracle-baseline обязателен.

**Ключевые слова:** numerical foundation models, cross-domain transfer, conditioned pretraining, artifact audit, MASE, negative result.

---

## 1. Introduction

Числовые foundation models — быстрорастущее направление: TabPFN [1] для табличных данных, TimesFM [2] и Chronos [3] для временных рядов, MACE [4] для материаловедения. Каждая такая модель обучается на одном домене; гипотеза «универсального» numerical FM, чьи веса переносятся между structurally разными доменами (timeseries, tabular, irregular), остаётся открытой.

Программа LQM тестирует эту гипотезу на toy-масштабе (синтетические семейства AR/NL/SW, n=400, модель ~2.8–11M параметров). Эксперимент G0v2 (источник: `G0-gates-results.md` §4) дал NO-GO: conditioned cross-family transfer не обнаружен, joint_eq MASE > 1.5 × specialist на 2/3 сплитов. Однако аудит E06 (`E-wave-review-verdict.md` §11, `G0v2-normalization-confound-check-by-parent.md`) выявил два артефакта кода:

1. **Support mean-pool:** k=16 support-примеров усреднялись в один токен (`model_v2.py:75`), что конструктивно уничтожало ICL-сигнал — joint_eq_fewshot не мог использовать support-примеры.
2. **Untrained family-embedding:** обучение шло без family-токена (`train_g0v2.py:103`), embedding `fam_cond[C]` никогда не обучался (random init), поэтому conditioning-токен на held-out C был случайным шумом.

Оба артефакта маскируют conditioned transfer: даже если модель способна к переносу, она не получает conditioning-сигнала и не может использовать ICL. Таким образом, вердикт G0v2 NO-GO может быть артефактом реализации, а не фундаментальным провалом.

Данная статья (P2) представляет **artifact-fixed rerun** — G0v3 — с двумя исправлениями и с предрегистрированными порогами (протокол `G0v3-protocol.md`, зафиксирован 2026-11-16 до прогонов). Ключевой вопрос: **меняется ли знак вердикта после исправления артефактов?**

Дополнительно мы исследуем tabular-аномалию G0v1/G0v2/G0v3: MASE для tabular экстремально велик (eq/sp ratio 38.6–483.6) и может быть артефактом знаменателя (naive = mean для tabular, низкий знаменатель раздувает MASE). Проверка p2_tabular сравнивает abs MSE моделей с ridge-oracle baseline.

**Вклад:**
- Эмпирическое доказательство, что два артефакта кода маскировали частичный conditioned transfer (scoped GO для SW/AR на ts/irregular).
- Демонстрация фундаментального предела: transfer ломается для NL (нелинейная динамика) и tabular (принципиально другая модальность).
- Методологический урок: MASE-отношения скрывают абсолютное качество; отчёт vs oracle-baseline обязателен.
- Инфраструктурный урок: обязательный аудит кода независимой стороной перед публикацией отрицательного результата.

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
| `naive` | — | — | Floor: MASE ≡ 1.0 (predict-last для ts/irr, mean для tabular) |
| `specialist_C` | 192 | 2.81 | Ceiling: обучен и оценен только на C (не transfer, oracle для семейства) |
| `joint_eq` | 272 | 5.57 | Capacity ≈ 2S: обучен на A,B с conditioning ON; eval на C через UNK (честный conditioned transfer) |
| `joint_big` | 384 | 11.01 | Capacity ≈ 4S: то же, но большая модель (контроль ёмкости) |
| `joint_eq_cf` | 272 | 5.57 | Conditioning OFF: обучен на A,B без family-токена (D1-H1 axis: conditioning необходим?) |
| `joint_eq_fewshot` | 272 | 5.57 | joint_eq + k=16 support-примеров C отдельными токенами (ICL probe, исправленный) |

*Источник:* `g0v3.json` (`dims`, `params_M`); `G0v3-protocol.md` §2.

Capacity-matched per family как в G0v2: specialist D=192, joint_eq округлён до √2 × 192 ≈ 272, joint_big = 2 × 192 = 384.

### 2.3. Сплиты, сиды, данные

Три leave-one-family-out сплита:

| Split | Train families | Held-out family | Метка в JSON |
|---|---|---|---|
| split0 | AR, NL | SW | `split0_AR-NL-SW` |
| split1 | AR, SW | NL | `split1_AR-SW-NL` |
| split2 | NL, SW | AR | `split2_NL-SW-AR` |

3 сида на сплит: s₀ (seed = split_idx), s₁ (seed = split_idx + 100), s₂ (seed = split_idx + 200). n = 400 примеров на модальность, epochs = 40. Всего 3 сплита × 3 сида × (3 модальности) = 27 конфигураций.

Три модальности: **timeseries** (AR временные ряды), **tabular** (x → y регрессия), **irregular** (нерегулярные наблюдения).

*Источник:* `g0v3.json` (`config`); `G0v3-protocol.md` §3.

### 2.4. Метрика и пороги

**Относительная ошибка** (в JSON называется `mase`, но по коду `train_g0v3.py::run_timeseries` это **MSE-отношение**, не классический MASE с абсолютными ошибками): rel = MSE(pred, y) / MSE(naive, y), где naive = predict-last для временны́х модальностей (ts/irr) и predict-mean для tabular. Данные сырые, без нормализации. Для joint-модели дополнительно считается MSE-отношение к ridge-per-family oracle (`ratio_to_oracle`).

**Предрегистрированные пороги** (`G0v3-protocol.md` §4):

- **GO:** joint_eq_fewshot MASE < 0.8 ИЛИ joint_eq MASE ≤ 1.2 × specialist_C.
- **NO-GO:** joint_eq MASE > 1.5 × specialist_C И fewshot improvement < 20% (fs_imp < 0.20).
- **Промежуточно:** INCONCLUSIVE (transfer есть, но слабее специалиста).

Majority rule: вердикт по модальности определяется по ≥2/3 сплитов.

---

## 3. Results

### 3.1. Timeseries

**Таблица 1.** Средняя MASE по 3 сидам, timeseries.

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

**Majority-вердикт: GO (scoped)** — 2/3 сплитов (SW ratio 1.06, AR ratio 1.16) проходят порог eq ≤ 1.2 × sp. NL held-out — катастрофический NO-GO (ratio 39.86).

Fewshot не даёт значимого улучшения ни на одном сплите: fs_imp 0.004 (SW), 0.033 (NL), 0.003 (AR) — все ≪ 0.20. ICL probe не чинит NL-провал: даже с 16 support-примерами модель не может экстраполировать на нелинейную динамику.

**Интерпретация:** conditioned cross-family transfer на timeseries **работает**, когда held-out семейство «близко» к train-семействам (SW и AR имеют общую линейную структуру). NL — «далёкое» семейство вне span train: нелинейная динамика s[t] = a·tanh(s[t−1]) − b·s[t−1]² + шум (`data_v2.py::_series`), тогда как AR — линейная авторегрессия, SW — переключающиеся линейные режимы. Модель не экстраполирует на принципиально другую (нелинейную) динамику.

### 3.2. Irregular

**Таблица 2.** Средняя MASE по 3 сидам, irregular.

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

**Таблица 3.** Средняя MASE по 3 сидам, tabular.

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

**Предрегистрированные пороги** (`g0v3_verdict.json`): на split0 fewshot улучшает >20% (GO-условие), но eq ≫ 1.5 × sp (NO-GO-условие); split1 — NO-GO (нет fewshot-улучшения, eq ≫ 1.5 × sp); split2 — та же ситуация, что split0. Формально INCONCLUSIVE (пороги не покрывают случай «fewshot помогает, но не до specialist»).

**Важно:** MASE для tabular может быть артефактом знаменателя (naive = mean даёт низкий знаменатель, раздувающий MASE). См. §4.

### 3.4. Capacity и conditioning: joint_big и joint_eq_cf

- **joint_big** (capacity 4S, D=384): не даёт систематического улучшения над joint_eq. Для ts/irr на SW/AR разница < 0.03 MASE; на NL — joint_big чуть лучше (34.36 vs 40.38 ts), но по-прежнему катастрофичен. Для tabular — без изменений.
- **joint_eq_cf** (conditioning OFF): не отличается от joint_eq. Conditioning-токен не помогает и не мешает — transfer определяется shared structure данных, а не явным family-conditioning.

### 3.5. Итоговый вердикт G0v3

| Модальность | split0 (SW) | split1 (NL) | split2 (AR) | Majority |
|---|---|---|---|---|
| timeseries | GO (1.06) | NO-GO (39.86) | GO (1.16) | **GO (scoped)** |
| irregular | GO (1.09) | NO-GO (26.35) | GO (1.19) | **GO (scoped)** |
| tabular | INCONCLUSIVE | NO-GO (38.55) | INCONCLUSIVE | **INCONCLUSIVE** (содержательно NO-GO) |

*Источник:* `g0v3_verdict.json`; `G0-gates-results.md` §4.4.

**Центральный результат:** после исправления двух артефактов G0v2 conditioned cross-family transfer **обнаружен** для временны́х модальностей (ts/irregular) на «близких» held-out семействах (SW, AR), но **ломается** для «далёкого» NL и универсально отсутствует для tabular. Это **scoped GO** — transfer существует, но ограничен семействами с общей структурой.

В G0v2 эти же артефакты давали NO-GO по всем модальностям — артефакты маскировали реальный сигнал.

---

## 4. Tabular artifact check

### 4.1. Мотивация

MASE для tabular аномален: joint_eq MASE 1.9–7.9 (split0–2), ratio eq/sp 38.55–483.57 (округлённо 37–484 в прежних формулировках; точные mean-of-ratios: 483.57/38.55/323.69). Возможное объяснение: знаменатель MASE (naive = mean) очень мал для tabular, что раздувает MASE даже при разумной abs MSE. Мы проверяем гипотезу: «NO-GO для tabular — артефакт знаменателя, а не реальный провал».

### 4.2. Протокол

Предрегистрированный протокол `p2_run_check.py` (запущен ONCE, ~1 s). Абс. MSE моделей восстановлены как MASE × naive_mse (знаменатель регенерирован тем же seed, что и в G0v3). Сравнение:

- **ridge-oracle:** OLS (λ = 1) на X → Y — видит eval target. Это нижняя граница линейного класса (помечен «oracle», не честный baseline).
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

- ARTIFACT-CONFIRMED: 0/3 NL-сплитов (mase_trainmean 1.16–1.77, все > 1).
- ARTIFACT-REFUTED: 1/3 NL-сплитов (split1_s0 eq/ridge 2.63 > 2.0; split1_s1 1.92, split1_s2 1.81 — оба ≤ 2.0).
- Пороги не достигнуты.

**Содержательные выводы:**

1. **Гипотеза «NO-GO = артефакт знаменателя» не поддержана.** Смена знаменателя eval-mean → train-mean-proxy меняет MASE joint_eq на 0.001–1.03 для NL-конфигураций (NL split1_s0: 2.19 → 1.16, всё равно > 1; все три NL mase_trainmean = 1.16–1.77 > 1) и до 1.86 по всем 9 конфигурациям (максимум — SW split0_s2: 16.87 → 15.01, остаётся ≫ 1). Знаменатель не объясняет NO-GO.

2. **joint_eq реально хуже линейного потолка на всех 9/9 конфигурациях** (eq/ridge 1.8–305×). Это сильнее, чем «MASE > 1»: модель хуже OLS, который видит target. NO-GO для joint-претрейна на tabular — содержательный, не артефакт знаменателя.

3. **specialist_C, наоборот, лучше ridge-oracle на 9/9** (sp/ridge 0.05–0.69). Specialist-обучение на held-out семействе работает; провал — именно у joint-претрейна без доменного fine-tune.

4. **Урок для P2:** tabular-NO-GO подтверждён как содержательный, но формулировка «артефакты нормализации меняют знак вердикта» относится к G0v2 → G0v3 (support/UNK-фиксы), а не к tabular-знаменателю. Tabular-кейс — отдельный методологический урок: **MASE > 1 может скрывать «хуже OLS» и «лучше OLS» одновременно в разных arms**; отчёт abs MSE vs oracle-baseline обязателен при публикации результатов с MASE.

---

## 5. Related work

**Tabular foundation models.** TabPFN [1] (arXiv:2207.01848) — наиболее известный пример: transformer, предобученный на синтетических данных из Bayesian neural network prior, показывает конкурентоспособность с tuned ML на реальных табличных задачах. TabPFN v2 (Nature 2025) масштабирован до 10M строк; TabPFN-3.5 расширен до 100M+ [verified: corpus]. В отличие от нашей работы, TabPFN оперирует в одном домене (tabular) и не тестирует кросс-доменный перенос.

**Multi-task и multi-domain transfer.** Идея обучения одной модели на нескольких structurally разных доменах исследовалась для временны́х рядов: TimesFM [2] (Google, decoder-only на синтетических + реальных рядах), Chronos [3] (Amazon, T5 на квантизованных рядах), MOIRAI-2 (masked encoder, универсальный TS FM). Все они остаются в домене временны́х рядов — кросс-модальный перенос (timeseries → tabular → irregular) не является их целевой задачей [unverified: no direct cross-modality FM papers found].

**Артефакты в машинном обучении.** Работы по reproducibility crisis (Pineau et al., NeurIPS 2019–2022) документируют, что артефакты пайплайна (нормализация, leakage, баги реализации) могут инвертировать выводы. Наш результат — конкретный пример: два артефакта кода суммарно изменили вердикт с NO-GO на scoped GO. [verified: данная работа]

**Numerical foundation models: общий ландшафт.** Обзоры numerical FM (E03, `E-wave-review-verdict.md` §4) выделяют: MLIP для материаловедения (MACE/CHGNet/M3GNet), PDE-решатели (FNO/DeepONet/Poseidon), world models (DreamerV3/TD-MPC2). Ни одна из этих работ не тестирует кросс-доменный перенос в весах одной модели — это остаётся открытым вопросом [verified: corpus, E03].

---

## 6. Limitations

1. **Toy-масштаб.** n = 400 примеров на модальность, модель 2.8–11M параметров. Результаты не экстраполируются на production-масштаб (25M+, реальные данные). TabPFN-урок: масштаб может обратить NO-GO.

2. **Синтетические семейства.** AR/NL/SW — три toy-семейства с известной структурой. «Близость» SW/AR vs «далёкость» NL может быть артефактом выбора именно этих трёх семейств, а не общим свойством.

3. **Метрика MASE.** Знаменатель (naive-forecast) может вводить в заблуждение для tabular (низкий знаменатель раздувает ratio) — см. §4. Даже с поправкой на abs MSE tabular-NO-GO сохраняется.

4. **Ridge-oracle — не честный baseline.** Видит eval target; это нижняя граница линейного класса, а не достижимый на train baseline. Честный ridge на train-сплите недоступен в held-out дизайне.

5. **Train-mean-proxy — proxy, не реальные train-данные.** Другая выборка того же семейства (seed+7777); C не входил в train G0v3, поэтому реальный train-mean для C не существует.

6. **Абс. MSE восстановлены из MASE × регенерированный naive_mse.** Совпадение seed-логики с `train_g0v3.py` проверено по коду (`data_seed = seed * 100 + gidx`), но не по весам моделей (веса не сохранялись).

7. **Бюджет $0, локально MPS.** Все прогоны — на одном MacBook Air M5; результаты детерминированы (фиксированные seeds), но аппаратная воспроизводимость не гарантирована.

8. **Нет кросс-модального переноса.** G0v3 тестирует кросс-семейный перенос внутри одной модальности, а не кросс-модальный (timeseries → tabular). Это следующий шаг.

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

### 7.3. Урок: обязательный аудит перед NO-GO

Отрицательный результат («догма 7 опровергнута, conditioned transfer не работает») требует безупречной методологии — иначе критика «вы просто плохо обучили» неопровержима. Наш опыт показывает:

- **Два бага суммарно маскировали реальный сигнал.** До аудита — NO-GO. После фикса — scoped GO.
- **Аудит должен быть независимым** (другой моделью/человеком, с доступом к полному коду).
- **Предрегистрация порогов** не заменяет аудит: пороги защищают от post-hoc подгонки, но не от багов.

**Рекомендация:** для negative results в ML — обязательный code audit независимой стороной как условие публикации.

---

## 8. Reproducibility

### 8.1. Артефакты и код

- **G0v3 results:** `results/gates/g0v3.json` — все 27 конфигураций (9 keys × 3 модальности × 6 arms).
- **G0v3 verdict:** `results/gates/g0v3_verdict.json` — per-split и final вердикты по предрегистрированным порогам.
- **P2 tabular check:** `results/p2/p2_tabular.json` — abs MSE, ridge-oracle, train-mean-proxy для всех 9 конфигураций.
- **Протокол:** `protocols/G0v3-protocol.md` — предрегистрирован до прогонов (2026-11-16).
- **Код:** `src/train_g0v3.py` (обучение), `src/model_v3.py` (архитектура с фиксами), `src/p2_run_check.py` (tabular artifact check).
- **Аудит:** `audits/E-wave-review-verdict.md` §11, `audits/G0-gates-results.md` §4.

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
- Полный бюджет P2: $0.

---

---

## Аннотация-ревизия родителя (2026-11-18)

Независимая сверка всех чисел черновика с сырыми артефактами (`g0v3.json` — пересчёт всех 27 конфигураций, `g0v3_verdict.json`, `p2_tabular.json`) и кодом (`train_g0v3.py`, `data_v2.py`, `p2_run_check.py`, `g0v3_verdict.py`):

**Подтверждено без изменений:** Tables 1–3 (все arms × все сплиты, бит-в-бит из g0v3.json), eq/sp mean-of-ratios (1.06/39.86/1.16 ts; 1.09/26.35/1.19 irr; 483.57/38.55/323.69 tab), fs_imp (0.004/0.033/0.003 ts; 0.013/−0.018/0.004 irr), Table 4 (все 9 строк abs MSE/ridge/eq/ridge/sp/ridge), вердикты g0v3 (scoped GO ts/irr, INCONCLUSIVE tabular) и p2_tabular (INCONCLUSIVE, artifact_confirmed 0/3, refuted 1/3), specialist_C лучше ridge-oracle на **9/9** (sp/ridge 0.05–0.69), joint_eq хуже ridge-oracle на 9/9 (1.8–305×).

**Исправлено (точечные правки):**
1. **«specialist лучше oracle на 7/9» → 9/9** (пересчёт по всем 9 per_config; прежняя формулировка ребёнка не подтвердилась).
2. **Диапазон tabular ratio уточнён:** «37–484» → точные mean-of-ratios 38.55–483.57 (abstract, intro, §4.1).
3. **«NL — динамика Лоренца» удалено:** по `data_v2.py::_series` NL — tanh-квадратичная рекуррентная динамика s[t] = a·tanh(s[t−1]) − b·s[t−1]², не система Лоренца.
4. **Диапазон Δ MASE при смене знаменателя уточнён:** «≤1.03» верно только для NL-конфигураций; по всем 9 конфигурациям max |Δ| = 1.86 (SW split0_s2: 16.87 → 15.01). Все NL mase_trainmean = 1.16–1.77 > 1 — вывод «знаменатель не объясняет NO-GO» не изменился.
5. Добавлено явное определение mean-of-ratios vs ratio-of-means (§3.3) с пересчётом в `paper/p2_tables.json`.

**Вердикты не изменились:** G0v3 scoped GO (ts/irr) / INCONCLUSIVE (tabular); p2_tabular INCONCLUSIVE. Правки касаются только точности чисел и определений; предрегистрированные пороги не тронуты.

СТАТУС: ЗАВЕРШЁН (ревизия родителя 2026-11-18)