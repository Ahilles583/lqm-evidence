# G8-протокол (предрегистрация, ДО прогонов) — новый класс верификатора B3

> Владелец: родитель. Дата: 2026-11-16. Основание: F3 (B3 ч.2 NO-GO фатально, воспроизведено), F4 (сломан КЛАСС range/agreement, нужен редизайн), F5/F6 (верификатор — экзистенциальный gate).
> Статус: ПРЕДРЕГИСТРИРОВАН. Пороги зафиксированы до запуска; post-hoc смена ЗАПРЕЩЕНА.

## 1. Диагноз старого класса (почему NO-GO фатально)

Старые V1 (range/boundedness) и V2 (cross-tool agreement fraction) на синтетике **структурно инвертированы**: корректные предсказания экстраполируют за пределы support-range (fail V1), а некорректные регрессируют к mean и «согласуются» друг с другом (pass V2). F3 rebuild: V1 r=−0.24…−0.29, V2 r=−0.09…−0.14; corr|fail 0.47 > corr|pass 0.17. additionally `train_b3.py:168–176` вычислял прокси ОТ correctness (циклично). G8 считает верификаторы на РЕАЛЬНЫХ предсказаниях, без доступа к ground truth в signals.

## 2. Новые классы верификаторов (arms)

Все signals вычисляются из (support, query, tool prediction) БЕЗ qy:

| Arm | Класс | Signal |
|---|---|---|
| `V_ref` | **reference-model residual** | дешёвая референсная модель, обученная на support (AR(p)-рекурсия для AR/ODE/SW по времени; ridge для SCM/GP/NL), предсказывает query; score = −|pred_tool − pred_ref| / scale. Идея: корректный tool согласуется с динамикой, выученной из support |
| `V_boot` | **bootstrap epistemic uncertainty** | B=8 bootstrap-подвыборок support → variance предсказаний дешёвого tool (knn/ridge) на query; score = −std_boot / scale. Идея: высокая эпистемическая неопределённость → предсказание ненадёжно |
| `V_learn` | **learned verifier** | MLP на (task features + tool one-hot + V_ref + V_boot + prediction-vs-support stats) → P(correct), обучен на train-наборе с реальными correctness-метками (не циклический прокси: features НЕ содержат correctness) |
| `V_old_real` | baseline старого класса | V1 range + V2 agreement, пересчитанные ЧЕСТНО на реальных предсказаниях (не на correctness) — контроль «старый класс инвертирован даже без цикличности» |

## 3. Данные

B2-инфраструктура: 6 семейств (SCM, GP, NL, SW, ODE, AR) × 6 tools (core_icl, knn, ridge, gp, arima, ode_solver). Train 100/семейство, eval 50/семейство, 3 сида (как B2/B3). Новый сбор `collect_preds.py` сохраняет РЕАЛЬНЫЕ предсказания + support/query + latency каждого tool.

## 4. Метрики и предрегистрированные пороги

- Pearson r и Spearman ρ между verify_score и correctness: per-family (6) и pooled, на EVAL (verifier обучен только на train).
- **GO:** хотя бы один класс (V_ref / V_boot / V_learn) даёт pooled r > +0.2 (p < 0.05, n=900 eval) И положительный r на ≥ 4/6 семейств.
- **NO-GO фатально для класса:** все новые классы pooled r ≤ 0 или инвертированы → верификация на toy не работает ни в каком классе; RLVR-контур закрыт, продукт = router без верификации (commodity risk по F5).
- **Промежуточно (GO условный):** r > 0 но < 0.2 или только на 2–3 семействах → scoped verifier (по семействам), не универсальный.
- Дополнительно: usefulness — добавление лучшего verify-signal в defer policy (reward + w·verify) сдвигает ли accuracy-cost фронт vs B2 w4=0.05 (0.445@2.08). Порог: +≥0.02 correctness при cost ≤ 2.2.

## 5. Решение

- GO → G8 закрыт, верификатор существует → B1-аренда может быть разрешена (после остальных $0-гейтов).
- NO-GO → kill criterion №7 (F2/F4): трек B без верификатора = commodity router; инвестиционное решение пересматривается в сторону «научный выход P1 + минимальный продукт».

## 6. Бюджет

$0, локально. Сбор предсказаний ~10–20 мин (ode_solver — самый дорогой), анализ ~5 мин.