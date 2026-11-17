# $0-гейты: результаты (G8, B2-бейзлайны F2; G0v3 — в работе)

> Владелец: родитель. Дата: 2026-11-16. Предрегистрация: `~/lqm-prototype/results/{G0v3,G8}-protocol.md` (записаны ДО прогонов).
> Все прогоны локальные ($0, MPS). Код: `src/{model_v3,train_g0v3,g8_collect,g8_verifiers,g8_audit,b2_baselines_f2}.py`.

## 1. G8 — новый класс верификатора: **GO (V_learn), 3/3 сида**

**Дизайн:** 4 класса на РЕАЛЬНЫХ предсказаниях (без циклических прокси от correctness — фикс `train_b3.py:168–176`). Данные: 6 семейств × 6 tools, train 600 / eval 300 на сид, 3 сида (`g8_preds.json`, сбор 63s).

| Класс | pooled r (mean±std) | GO seeds | positive families | Вердикт |
|---|---|---|---|---|
| **V_learn** (learned verifier) | **+0.908 ± 0.008** | **3/3** | **6/6** | **GO** |
| V_ref (reference-model residual) | +0.158 ± 0.006 | 0/3 | 5/6 | промежуточно (слабый +) |
| V_boot (bootstrap uncertainty) | +0.072 ± 0.013 | 0/3 | 4/6 | промежуточно (слабый +) |
| V_old_real (старый класс, честно) | **−0.158 ± 0.029** | 0/3 | 3/6 | NO-GO (инвертирован) |

**Предрегистрированный порог GO:** pooled r > +0.2 (p<0.05) И r>0 на ≥4/6 семейств → V_learn проходит с огромным запасом.

### 1.1. Аудит утечки (родитель, адверсариальная оптика к своему эксперименту)

**Независимая верификация чисел (родитель, 2026-11-16):** V_old_real пересчитан ТОЧНО по коду (`g8_verifiers.py:69–81`, 0.5·V1_bounded+0.5·V2_agreement) из сырых `g8_preds.json` → r = −0.1172/−0.1764/−0.1798 (mean −0.1578), **совпадает с сохранённым бит-в-бит** (p=6e-7…1e-14). V_learn aggregate +0.9079±0.0082, GO 3/3 (p≈0, 6/6 семейств каждый сид) — подтверждено из JSON. Числа G8 НЕ self-report, а independently verified.

r=+0.908 подозрительно высок → проверено (`g8_audit.py`, `g8_leakage_audit.json`):
- **По построению:** признаки = task_features(support) + tool one-hot + signals(V_ref/V_boot/V_old) + pred-vs-support stats. **Correctness/qy НЕ входят** (аудит кода + данных).
- **Within-tool r** (контроль tool-identity): mean **+0.73** (core_icl 0.85–0.91, knn 0.72–0.78, ridge 0.81–0.83, gp 0.81–0.86, arima 0.97–0.99; ode_solver 0.06–0.29 — слабый). Верификатор ранжирует задачи ВНУТРИ tool, не только «какой tool хорош».
- **Ablation без one-hot:** r=+0.824 (сохраняется). **Signals-only:** r=+0.795. → сигнал не сводится к запоминанию tool-identity.
- **Оговорка:** ode_solver within-tool r≈0.1 — верификатор почти не различает качество ODE-решений (бинарный успех интеграции). Для ODE нужен отдельный сигнал (residual ODE-fit).

### 1.2. Интерпретация

- **Старый класс (range/agreement) сломан СТРУКТУРНО** — инвертирован даже при честном пересчёте на реальных предсказаниях (−0.158). Диагноз F3/F4 подтверждён и усилен: проблема не в циклических прокси, а в самом классе.
- **Learned verifier на нециклических признаках РАБОТАЕТ** (r=+0.91, robust 3/3, ablation-устойчив). Экзистенциальный gate F4/F5/F6 («без верификатора LQM=commodity») **снят на toy**.
- **Ограничения (честно):** (1) toy-масштаб, 6 синтетических семейств — не proof для production; (2) V_learn обучен на correctness-метках train-набора → это supervised verifier, не zero-shot; в production нужны метки или self-supervised proxy; (3) ode_solver — слепая зона; (4) usefulness-тест (сдвиг фронта defer policy) — следующий шаг.
- **Следствие для B1:** условие «новый дизайн верификатора ДО аренды» **выполнено на toy** (G8 GO). Осталось: usefulness-тест + G0v3 + demand.

## 2. B2-бейзлайны F2 (отсутствовавшие): **частичное подтверждение F2**

Источник: `g8_preds.json` (реальные per-tool correctness + latency), `b2_baselines_f2.json`. Learned reference: **0.4463@2.053** (b2.json w4=0.05).

| Baseline | correctness | cost | vs learned |
|---|---|---|---|
| **type_based router** (family→best tool) | **0.4471 ± 0.011** | **3.33** | accuracy ПАРИТЕТ, cost +62% |
| ensemble_all (mean всех 6) | 0.2406 ± 0.003 | 24 | ХУЖЕ core alone — угроза опровергнута |
| ensemble_cheap (core+knn+ridge) | 0.3241 ± 0.009 | 5 | хуже learned |
| oracle_best (ceiling) | 0.5103 ± 0.011 | — | learned закрывает ~87% gap |
| always_core | 0.2509 ± 0.012 | 1 | floor |

**Latency (mean/p95 ms):** core_icl ~0 (MPS batch), knn 0.04/0.06, ridge 0.02/0.02, gp 0.08/0.10, arima 0.06/0.08, **ode_solver 3.97/10.85** (100× разброс → cost-aware routing оправдан).

### 2.1. Интерпретация (F2 прав частично)

- **F2 подтверждён:** type-based routing (тривиальный, без обучения) достигает ТОЙ ЖЕ accuracy (0.447 vs 0.446). **Accuracy-moat у learned router НЕТ.**
- **F2 скорректирован:** преимущество learned — **cost-efficiency**: та же accuracy при cost 2.05 vs 3.33 (**−38%**). Это реальный, но узкий вклад: «cost-aware learning-to-defer экономит 38% стоимости при паритете качества с type-based routing».
- **Ensemble-all угроза опровергнута:** усреднение всех tools ХУЖЕ core alone (плохие tools тянут вниз). Ансамбль не является бесплатной альтернативой routing.
- **Следствие для B2-claim (уже сужен F3):** итоговая честная формулировка = «детекция временных рядов + cost-aware делегирование: −38% cost vs type-based при паритете accuracy, 70% эффекта в AR+ODE». Не «универсальный routing», не accuracy-прорыв.

## 3. G8-usefulness — **NO-GO (верификатор предсказывает, но не улучшает routing)**

Предрегистрация: GO если +≥0.02 correctness при cost ≤2.2 vs B2 learned (0.4463@2.053). Reward = correctness − 0.05·cost + wv·V_learn, wv ∈ {0, 0.05, 0.1, 0.2}, 3 сида (`g8_usefulness.json`).

| wv | corr | cost |
|---|---|---|
| 0.0 | 0.4452 | 2.120 |
| 0.05 | 0.4454 | 2.120 |
| 0.1 | **0.4456** | 2.116 |
| 0.2 | 0.4454 | 2.120 |

**Δ max = +0.0004 ≪ 0.02 → NO-GO.** Добавление верификатора в defer-reward НЕ сдвигает фронт.

### 3.1. Интерпретация (честная, адверсариальная)

- **Верификатор существует (G8 GO, r=+0.91), но НЕ полезен для routing на toy.** Причина: correctness-сигнал УЖЕ доступен policy при обучении (Ctr) — верификатор лишь предсказывает то, что policy и так выучила. V_learn добавляет информацию только там, где correctness неизвестна (production, online), а на toy с oracle-метками он избыточен.
- **Это НЕ опровергает G8** (верификатор работает как предиктор), но **опровергает наивный тезис «верификатор улучшит routing»**. Ценность верификатора — в production-сценарии без oracle-меток (online confidence, abstention, RLVR reward), не в toy defer-policy.
- **Следствие для F5/F6:** «верификатор = экзистенциальный gate» уточняется: gate снят в смысле «верификатор возможен», но его **коммерческая ценность на toy не доказана** (usefulness NO-GO). Это усиливает F2 («routing — commodity»): даже с верификатором toy-routing не улучшается.
- **Oговорка:** тест проверял только additive reward. Альтернативные интеграции (abstention threshold, verify-gated delegation, online learning без меток) не тестированы — возможный следующий $0-шаг, но не предрегистрирован здесь.

## 4. G0v3 — artifact-fixed rerun (В РАБОТЕ)

Запущен 13:08 (`proc_c13af1629571`), 3 сплита × 3 сида × 40 эпох. Фиксы: support=k отдельных токенов + trained UNK family-embedding (dropout p=0.25). Предрегистрация §4: GO если fewshot MASE<0.8 ИЛИ joint_eq ≤1.2×specialist; NO-GO если joint_eq>1.5×specialist И fewshot не даёт >20%.

**Интерпретация проверена по коду** (`train_g0v3.py:98–116`): joint_eq обучен на [A,B], eval на held-out C через **UNK** (обученный dropout'ом) — честный conditioned transfer без oracle family-id; specialist_C обучен+eval на C (ceiling, не transfer); fewshot = joint_eq + 16 support-примеров C отдельными токенами. Метрика MASE=MSE/naive (last-value ts/irr, mean tabular), нормализации нет.

### 4.1. Промежуточный результат — split0 (SW held-out), 3 сида (РОБАСТЕН внутри сплита, НЕ финальный)

| Модальность | joint_eq (mean) | specialist | ratio eq/sp | fewshot | Вердикт split0 |
|---|---|---|---|---|---|
| **timeseries** | 0.853 | 0.807 | **1.06** | 0.850 | **GO** (eq≤1.2·sp) |
| **irregular** | 0.820 | 0.753 | **1.09** | 0.810 | **GO** (eq≤1.2·sp) |
| **tabular** | 7.93 | 0.013 | **~600** | 2.0 (улучш. >20%, но eq≫1.5·sp) | **INCONCLUSIVE→NO-GO** (катастрофа) |

**Ключевой промежуточный вывод (в пользу F1):** ПОСЛЕ фикса двух артефактов conditioned cross-family transfer на timeseries/irregular **догнал специалиста** (ratio 1.06–1.09 ≤ 1.2) — в G0v2 это был NO-GO. Артефакты (mean-pool support + untrained family-embedding) **маскировали реальный сигнал**. Догма 7 на toy для ts/irr **опровергается после фикса**.
**Tabular — катастрофический NO-GO** (ratio ~600): joint-модельсовершенно не переносит табличную модальность; fewshot частично чинит (7.93→2.0), но не до специалиста (0.013). Это модальность-специфичный провал, не универсальный.
**Оговорка:** это ОДИН сплит (SW held-out). Финальный вердикт требует всех 3 сплитов (majority rule). Tabular-катастрофа может быть артефактом naive=mean для tabular (низкий знаменатель → раздутый MASE) — проверить на финальных данных.

### 4.2. ⚠ split1 (NL held-out), seed0 — КАТАСТРОФИЧЕСКАЯ НЕУДАЧА (сигнал сплит-зависим)

| Модальность | joint_eq | specialist | ratio | fewshot |
|---|---|---|---|---|
| timeseries | **70.74** | 1.01 | **~70** | 64.71 |
| irregular | **38.02** | 0.88 | **~43** | 39.30 |
| tabular | 2.19 | 0.04 | ~55 | 2.28 |

**Промежуточный вывод пересмотрен:** split0 GO (ts/irr ratio 1.06–1.09) **НЕ робастен** — на NL held-out joint-модель катастрофически проваливается (ratio 43–70). Это означает: conditioned cross-family transfer **силён только когда held-out семейство «близко» к train-семействам** (SW interpolates AR/NL?), но **ломается на NL** (нелинейная динамика вне span train). Догма 7 **НЕ опровергнута робастно** — скорее «transfer существует для близких семейств, но не для далёких» (scoped, modality×family-dependent). Жду split1 s1/s2 + split2 для финального majority-вердикта. **Не объявлять GO преждевременно** (адверсариальная оптика: split0 мог быть lucky).

### 4.3. split1 (NL held-out) ЗАВЕРШЁН, 3 сида — NO-GO по всем модальностям

| Модальность | joint_eq (mean) | specialist | ratio | fewshot | fs_imp | Вердикт split1 |
|---|---|---|---|---|---|---|
| timeseries | 40.38 | 0.971 | **41.6** | 38.13 | +0.06 | **NO-GO** |
| tabular | 1.90 | 0.051 | **37.2** | 1.83 | +0.03 | **NO-GO** |
| irregular | 23.01 | 0.865 | **26.6** | 23.57 | −0.02 | **NO-GO** |

**Итог 2/3 сплитов:** split0 (SW) — ts/irr GO, tabular INCONCLUSIVE; split1 (NL) — **все NO-GO**. Паттерн подтверждён: **transfer работает только для SW held-out (близкое к AR/NL семейство), катастрофически ломается для NL (далёкое, нелинейное)**. Fewshot почти не чинит NL (fs_imp +0.03…0.06 ≪ 0.20). Догма 7 на toy **НЕ опровергнута робастно** — финальный вердикт зависит от split2 (AR held-out). Если split2 NO-GO → majority NO-GO (2/3), догма 7 устоит даже после фикса артефактов (P2 negative result усилен). Если split2 GO → 2/3 GO по ts/irr, но scoped (family-dependent).

**Финальный результат будет добавлен по завершении (~15:10), анализатор `src/g0v3_verdict.py` готов (точно по §4 протокола).**

### 4.4. ФИНАЛЬНЫЙ ВЕРДИКТ G0v3 (9/9 конфигураций, 8141s, `g0v3_verdict.json`)

| Модальность | split0 (SW) | split1 (NL) | split2 (AR) | Majority | Вердикт |
|---|---|---|---|---|---|
| **timeseries** | GO (1.06) | NO-GO (41.6) | GO (1.16) | 2/3 GO | 🟢 **GO (scoped)** |
| **irregular** | GO (1.09) | NO-GO (26.6) | GO (1.19) | 2/3 GO | 🟢 **GO (scoped)** |
| **tabular** | INCONCLUSIVE (537) | NO-GO (37.2) | INCONCLUSIVE (285) | 0/3 GO | 🔴 **INCONCLUSIVE→NO-GO** |

**Предрегистрированный §4 вердикт:** timeseries/irregular — **GO** (joint_eq ≤1.2×specialist на 2/3 сплитов: SW ratio 1.06/1.09, AR ratio 1.16/1.19). Tabular — INCONCLUSIVE (fewshot улучшает >20% на split0/2, но eq≫1.5×sp; split1 NO-GO) → фактически NO-GO (никогда не близко к специалисту).

### 4.5. Интерпретация финального вердикта (честная, адверсариальная)

**Догма 7 на toy: ЧАСТИЧНО ОПРОВЕРГНУТА после фикса артефактов, но SCOPED (family×modality-dependent).**
- **Conditioned cross-family transfer РАБОТАЕТ для timeseries/irregular когда held-out ∈ {SW, AR}** (ratio 1.06–1.19 ≤ 1.2, 2/3 сплитов, робастно по 3 сидам). В G0v2 это был NO-GO — **два артефакта F1 (mean-pool support + untrained family-embedding) маскировали реальный сигнал.** F1 прав: артефакты, не фундаментальный провал.
- **Transfer КАТАСТРОФИЧЕСКИ ЛОМАЕТСЯ для NL held-out** (ratio 26–42, все модальности, 3/3 сида). NL (нелинейная динамика) — «далёкое» семейство вне span train {AR,SW}. Fewshot почти не чинит (fs_imp +0.03…0.06). Это **не артефакт, а реальный предел conditioned transfer**: модель не экстраполирует на нелинейную динамику, не виденную при обучении.
- **Tabular — универсальный NO-GO** (ratio 37–537): joint-модель не переносит табличную модальность ни на одном сплите. Fewshot частично чинит (split0 7.93→1.98, split2 1.95→1.29), но не до специалиста (0.007–0.051). Возможный артефакт naive=mean (низкий знаменатель раздувает MASE) — но даже с поправкой joint≫specialist.

**Итоговая формулировка догмы 7 (после G0v3):** «Conditioned cross-family transfer существует на toy для временных модальностей (ts/irregular) при held-out семействах, близких к train (SW/AR), но НЕ для далёких нелинейных (NL) и НЕ для tabular. Универсальность в весах — scoped, не универсальная; артефакты G0v2 маскировали частичный сигнал.» Это **смягчение догмы 7 до scoped-claim**, не полное опровержение и не подтверждение.

**Следствия:**
- **P2 (научный) усилен и уточнён:** «artifact-fixed conditioned transfer: partial success (ts/irr, close families) + fundamental limit (NL extrapolation, tabular)». Более сильный и нюансированный negative/positive result для TMLR/ICBINB, чем G0v2 «просто NO-GO».
- **Трек A reconsider (условно):** сигнал есть для ts/irr close-family → масштабирование A1 может быть оправдано ТОЛЬКО для этого scoped-случая, не для «универсальности». Но F1: 0 кросс-модальных прецедентов на масштабе → toy ≠ production. **Аренда B1 по-прежнему НЕ разрешена** (G0v3 scoped GO не снимает demand-блокер и usefulness NO-GO).
- **joint_big/joint_eq_cf arms** (в JSON): проверить, даёт ли capacity↑ или conditioning-off эффект — для полноты P2 (не влияет на majority-вердикт по joint_eq).

## 5. Статус $0-гейтов (дорожная карта F)

| Гейт | Статус | Результат |
|---|---|---|
| G8 новый верификатор | ✅ **GO** | V_learn r=+0.91, 3/3, ablation-устойчив; старый класс структурно сломан |
| G8 usefulness | ❌ **NO-GO** | Δcorr +0.0004 ≪ 0.02: верификатор предсказывает, но не улучшает toy-routing |
| B2-бейзлайны F2 | ✅ **готово** | type-based паритет accuracy, learned −38% cost; ensemble-all опровергнут; latency измерен |
| G0v3 artifact-fixed | ✅ **ГОТОВО (scoped GO)** | ts/irr GO 2/3 сплитов (SW/AR ratio 1.06–1.19), NL катастрофа NO-GO, tabular NO-GO. Догма 7 смягчена до scoped-claim. P2 усилен. |
| Demand-валидация | 🔜 действие пользователя | интервью, доля числовых шагов в агентных траекториях (не автоматизируется локально) |

**Решение об аренде B1:** пока НЕ разрешено. Все автоматизируемые $0-гейты выполнены: G8 GO (верификатор возможен) + usefulness NO-GO (не улучшает toy-routing) + G0v3 scoped GO (transfer есть для ts/irr close-family, нет для NL/tabular) + B2-бейзлайны (type-based паритет, learned −38% cost). **Остался единственный блокер — demand-валидация (действие пользователя, не автоматизируется локально).** Бюджет ≤$600 до product decision.

**Научный итог $0-этапа (финальный):** три публикуемых results — **P1** (B3-инверсия старого верификатора, подтверждён F3 + G8 V_old_real −0.158 independently verified), **P2** (G0v2→G0v3 artifact-fixed conditioned transfer: partial success ts/irr close-family + fundamental limit NL/tabular —scoped, нюансированный negative/positive result), **P3** (learned verifier предсказывает correctness r=0.91, но не улучшает cost-aware routing при oracle-метках — verifier-routing redundancy). Все три не зависят от B1 GO. Программа имеет прочный научный выход даже при NO-GO по продуктовому треку.