# G0v3-протокол (предрегистрация, ДО прогонов) — artifact-fixed rerun + falsifiable-тест догмы 7

> Владелец: родитель. Дата: 2026-11-16. Основание: F1 §4 (два артефакта G0v2), F6 §3.2 (artifact-fixed rerun для P2).
> Статус: ПРЕДРЕГИСТРИРОВАН — пороги и arms зафиксированы до запуска. Менять после результатов ЗАПРЕЩЕНО (post-hoc = нарушение).

## 1. Что исправляем (артефакты F1, подтверждены родителем по коду)

1. **Support mean-pool → 1 токен** (`model_v2.py:72,75`): k=16 примеров усреднялись в ОДИН токен → ICL-сигнал почти уничтожен.
   **Фикс:** каждый support-пример = отдельный токен (x-embedding + y-embedding), k токенов в контексте.
2. **Untrained family-embedding** (`train_g0v2.py:103`): обучение шло БЕЗ family-token; на held-out C embedding `fam_cond[C]` никогда не обучался (random init).
   **Фикс:** обучение С conditioning + **random family-dropout** (p=0.25 заменяем family-токен на learned UNK) → модель учит conditioned-режим и обобщение через UNK; eval на C использует UNK (честный conditioned transfer без oracle family-id).

## 2. Arms (все на одинаковых данных/сидах)

| Arm | Описание |
|---|---|
| `specialist_C` | ceiling: обучен ТОЛЬКО на C (не transfer) |
| `joint_eq` | capacity 2S, train A,B, conditioning ON, eval C с UNK family-token |
| `joint_big` | capacity 4S, train A,B, conditioning ON, eval C с UNK |
| `joint_eq_cf` | capacity 2S, train A,B, conditioning OFF (D1-H1 axis) |
| `joint_eq_fewshot` | joint_eq + k=16 support C **отдельными токенами** (ICL probe, исправленный) |
| `naive` | floor (=1.0) |

Capacity-matched per family как в G0v2 (specialist D=192, joint_eq≈272, joint_big=384).

## 3. Метрика и сплиты

- **MASE** = MSE(pred,y) / MSE(naive,y); naive = predict-last (ts/irr) или mean (tabular). Как G0v2 (сырые данные, нормализации НЕТ — подтверждено родителем).
- Сплиты: {AR,NL}→SW, {AR,SW}→NL, {NL,SW}→AR. 3 сида. n=400/модальность, epochs=40 (как G0v2).
- Модальности: timeseries, tabular, irregular.

## 4. Предрегистрированные пороги (F1 §4)

- **GO (догма 7 опровергнута на toy):** joint_eq_fewshot MASE < 0.8 ИЛИ joint_eq MASE ≤ 1.2 × specialist_C (conditioned transfer сопоставим со специалистом).
- **NO-GO (догма 7 не опровергнута даже после фикса):** joint_eq MASE > 1.5 × specialist_C И fewshot не даёт улучшения > 20% над zero-shot joint_eq.
- **Промежуточно:** GO условный (transfer есть, но слабее специалиста) → scoped claim, не «универсальность доказана».

## 5. Решение

- GO → догма 7 смягчена до «опровергнута на toy после фикса артефактов», трек A reconsider (но масштаб — отдельный вопрос, F1: 0 кросс-модальных прецедентов).
- NO-GO → artifact-fixed P2 готов: «conditioned cross-family transfer не работает на toy ДАЖЕ после исправления артефактов» — более сильный negative result для TMLR/ICBINB.
- В любом случае: результат НЕ экstrapолируется на масштаб (toy ≠ production, F1/F3).

## 6. Бюджет

$0, локально MPS. ~9 trainings × 3 сплита × 3 сида = 81 обучение (specialist+joint_eq+joint_big+joint_eq_cf на каждый split/seed). Оценка ~30–60 мин.