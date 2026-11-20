# Встречная проверка P3

## 1. Восемь замен в порядке рецензии

1. **MODIFY** — «The pooled correctness estimate increased by 0.0004 when V was added to the training reward (wv = 0.1 vs 0), below the preregistered threshold of 0.02.» Именно оценка, не доказанный рост; приложить парную неопределённость с указанием единицы ресемплинга (EN:13,29–43; `results/p3/p3_results.json`).
2. **ACCEPT** — «verifier-free baseline trained on correctness minus weighted cost»: reward содержит C даже при wv=0 (`src/p3_run_p3.py:39–46`).
3. **ACCEPT** — сообщить оба centered r (0.802 и 0.928); отношение не является объяснённой долей. В EN:62,87–88 исходные величины уже разделены, но «86% ... reproduced» и причинная цепочка EN:66 всё равно внушают декомпозицию. 14.4% относится отдельно к Cov(V,C) (`results/p3/parent_cov_decomposition.json`; `audits/parent_g534_check.json`).
4. **ACCEPT** — λ=0.05 максимизирует среднее C среди проверенных точек с chosen-only cost ≤ baseline; без этой оговорки λ=0.02 лучше по C (EN:45–56; `audits/x3_scripts/x3_probes.json`).
5. **MODIFY** — «The direct router has higher mean correctness, but its summed solver cost is 24 versus 2.12 for the baseline; it is infeasible if the budget is capped at the baseline cost.» В исходной замене «baseline’s compute budget» звучит как заданный бюджет, но 2.12 — наблюдаемая средняя стоимость (EN:56; `audits/x3_scripts/x3_probes.py:96–110`).
6. **ACCEPT** — изменились некоторые выборы, без роста среднего C в wv=1 probe; текущий V не входил в inference. Это наблюдение, не доказательство collapse или невозможности другого результата для класса (EN:64,89; `src/p3_run_p3.py:31–54`).
7. **MODIFY** — указать оба point estimates и что paired learned-minus-null CI не представлен; без него вывод о неразличимости убрать также из Abstract и Lesson 3. Отдельно: Lesson 4 уже правильно ограничивает смысл MDE, поэтому претензия о полном отсутствии scope несущественна; существенны неверная формула в EN:66,90 (SD bootstrap-оценок средних, не SD per-task Δ) и «within noise» в EN:66,74, которое оговорка не исправляет (`audits/x3_scripts/x3_probes.py:167–195`).
8. **ACCEPT** — шесть семейств мотивируют checklist, не валидируют positive case. Заменить также «only when» и не определять sensitivity через «better choices», иначе условие повторяет outcome (EN:58).

## 2. Проверка информационного режима

В `src/p3_run_p3.py:24–54,78–111,124–137` `train_policy(Xtr_s, Ctr_s, Vtr_s, ...)` получает отдельно девять `r["feats"]` на задачу и матрицы C и V по шести инструментам; V для train получен на тех же train rows, на которых обучается verifier. В forward идёт только X, стандартизованный train mean/std; C, фиксированные costs и V входят в `Ct - w4 * cost + wv * Vt`, то есть в ожидаемый reward под softmax. `eval_choices(pol, mu, sd, Xev_s)` стандартизует только eval task features train-статистиками и возвращает argmax softmax; V текущей задачи не видит. Vev в runner существует, но идёт в диагностические корреляции, Cev — в scoring после выбора и oracle. Возможны косвенные эффекты V через выученные веса, не прямой доступ к scores. У direct V-router противоположный режим: `argmax(vev - lam * costs)` (`audits/x3_scripts/x3_probes.py:67–74,96–110`). Астра права именно про trained policy.

## 3. Цена прямого выбора

Согласен: при полном учёте это положительная **точечная оценка качества за большую цену**, не Pareto-доминирование baseline. λ=0.05: C=0.4597 против 0.4454, Δ=+0.0143; 2.09 против 2.12 — лишь цена выбранного инструмента при условно бесплатном доступе к V. Получение V для всех кандидатов требует суммарной solver cost 24 против 2.12 (~11.3×), не замеренной end-to-end latency и без добавления inference overhead (`audits/x3_scripts/x3_probes.py:96–110`, JSON aggregate; `audits/parent_g534_check.json::v_router`; EN:15,45–56). Обе цены уже есть в EN:56 и RU §4.4; проблема в выводах «loses outright / economically dominated» и «экономически проигрывает», а не в отсутствии учёта. В EN Abstract указана лишь chosen-only цена; показать обе там и в таблице. Отдельно: exploratory point estimate ниже δ=0.02; это не доказательство отсутствия выигрыша и не зарегистрированный тест прямого канала. При бюджете 2.12 прямой выбор недопустим; без заданного бюджета/цены качества общего экономического ранжирования нет.

## 4. Что астра пропустила

1. **Инициализация меняется вместе с wv.** `src/p3_run_p3.py:34,87` и `audits/x3_scripts/x3_probes.py:145,169–170` задают seed, зависящий от arm. Это сравнение двух обученных политик, а не изолированный causal effect reward. Task bootstrap не устраняет этот confound. Для causal claim нужен matched-init sensitivity rerun, отдельно от зарегистрированного результата.
2. **Табличные «95% CI» — средние endpoints, а не CI seed-mean.** `src/p3_run_p3.py:68–76,155–160` ресемплирует задачи внутри seed и усредняет границы; EN:41,58 трактует их как единый интервал. Перемаркировать или пересчитать интервал с явным estimand; утверждение о трёх семействах оставить описательным для опубликованных summaries.
3. **57% не равно доле выбора любого оптимального инструмента.** `audits/x3_scripts/x3_probes.py:162` сравнивает индексы с одним `Cev.argmax(1)`, даже если максимум разделён. EN:62 и RU §4.1 должны назвать tie-break exact match или пересчитать по равенству выбранного C максимуму.

## 5. Вердикт: READY-WITH-EDITS

Экспериментальный вердикт — **P3-INCONCLUSIVE** (`src/p3_run_p3.py:165–178`; `results/p3/p3_results.json`). Новые solver runs не нужны для узкого описательного тезиса; не выполнены в этой проверке.

**P0, до подачи:** (1) переписать Abstract/Outcome/Reason/Lessons в EN и соответствующие места RU: task-only inference, сравнение конкретных обученных arms, убрать causal collapse и «86% объяснено»; (2) убрать «within noise» learned-vs-null, исправить MDE и маркировку усреднённых CI; (3) дать обе цены V-router, явно отделить post-hoc scan от зарегистрированного gate, удалить утверждение о доминировании при полной цене; (4) заменить необходимый критерий на checklist и сохранить P3-INCONCLUSIVE.

**P1:** уточнить tie-break для top-tool agreement; проверить фактический лимит страниц по PDF в шаблоне (не проверялось); если автор хочет сохранить причинное объяснение, добавить matched-init и score-conditioned сравнения при сопоставимой цели и бюджете, обозначив их как новые тесты.

СТАТУС: ЗАВЕРШЁН
