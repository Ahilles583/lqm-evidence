# Встречная проверка P2

## 1. Правки Astra (§5, в исходном порядке)

1. **MODIFY.** Указать observed mean of per-seed `joint_eq/specialist_C` и 95% Student t-CI по трём seeds (не bootstrap), 3/4 включают 1.2. Это формальный cutoff, не доказанная non-inferiority; specialist in-sample (EN §§2, 3.7, 6; `parent_g534_check.json:go_cells`).
2. **ACCEPT.** «Removing conditioning did not consistently increase loss on the four passing cells» соответствует разнонаправленным эффектам (`parent_g534_check.json:cf_over_eq_go`, 0.948–1.043); применить также к причинному тексту EN §3.4.
3. **ACCEPT.** EN §3.3 даёт формальный INCONCLUSIVE на synthetic, а `parent_p2a_check.json:verdict_parent` — TRANSFER-NOT-REPLICATED на отдельном OpenML LODO. Не называть второе буквальной репликацией первого.
4. **ACCEPT.** X2 держал test-50 вне обучения specialist, но исходный ridge обучался на test-50; train-350 ridge меняет AR sp/ridge с 1.89 на 1.59 (`parent_g534_check.json:honest_ridge_AR`, EN §4.3). Не смешивать этот within-family ridge с cross-family ridge §4.4.
5. **MODIFY.** Замену принять по знаку, но добавить: 4/4 по средним, 3/4 хуже по seed-0 Holm, pooled — описательная sensitivity, 0/4 побед и неизменный TRANSFER-NOT-REPLICATED. Исправить весь абзац EN §4.5, abstract и раскрыть Δ в RU §4.6 (`parent_p2a_check.json:per_dataset`, `parent_g534_check.json:p2a_pooled_bootstrap`).
6. **ACCEPT.** Только отсутствие побед над target-trained specialist и ridge на четырёх held-out таблицах, не отсутствие transferable representation. `parent_p2a_check.json:per_dataset` и EN Table 5 подтверждают; EN §4.5 описывает разные бюджеты target labels.
7. **ACCEPT.** Протоколы различаются не только modality: EN §§2, 4.5 описывают разные данные, задачи и LODO; RU §6 п.10 исключает прямой cross-modality test. Перенести ограничение в abstract и conclusion.

## 2. Числа EN против JSON

Независимая арифметика Python по shipped JSON, без импорта producer-кода и без переобучения. Первые три строки: `results/gates/g0v3.json:results`, среднее трёх отношений; сверка с `paper/p2_tables.json:ratio_mean_of_ratios`.

| EN | Расчёт | Сверка |
|---|---|---|
| Abstract / Table 1, NL-ts 39.86 | (70.076780 + 41.671215 + 7.831256)/3 = 39.859750 | 39.86 |
| Table 3, SW 483.57 | (212.379772 + 434.811409 + 803.523531)/3 = 483.571570 | 483.57 |
| Table 3, AR 323.69 | (541.643917 + 152.481481 + 276.936751)/3 = 323.687383 | 323.69 |
| §4.3, AR 1.59 | 0.1146446019411087 / 0.07194919418880363 = 1.5934105063 (`parent_g534_check.json:honest_ridge_AR`, specialist test MSE / honest ridge test MSE) | 1.59 |
| §4.5, Tecator −0.416 | 0.9755103640012764 − 1.3918162506879161 = −0.4163058867 (`parent_p2a_check.json:per_dataset.tecator.means`); pooled point в `parent_g534_check.json` = −0.4163058868 | −0.416 |

Совпадение пятой строки на печатной точности не означает тождества estimands: разность средних rel-MSE и разность отношений pooled sums рассчитаны отдельно.

## 3. Pooled-CI Tecator

Claim Astra подтверждён: RU §4.6 буквально говорит «одни и те же test-строки». `audits/parent_g534_check.json:p2a_pooled_bootstrap.tecator` считает 108 записей (36 строк × 3 seeds), CI [−0.660, −0.106], Holm p = 0.008. Код `audits/parent_g534_check.py:65–77` конкатенирует массивы seeds и пересэмплирует позиции независимо, сохраняя пары между моделями, но не группировку по test-строке. Seed-0 (`parent_p2a_check.json:per_dataset.tecator`): Δ = −0.326, CI [−0.713, +0.293], Holm p ≈ 0.104; ноль не исключён.

Оговорки RU достаточно, чтобы представить pooled CI как описательную чувствительность, но не для соседнего «4/4 значимы» как итогового inferential claim. EN §4.5 отмечает смену CI, но не повтор строк и не 3/4 после Holm. В обеих версиях развести 4/4 по направлению, 3/4 по seed-0 Holm и 0/4 побед по H_transfer. Если нужно утверждение о значимости Tecator с учётом всех seeds, нужен paired cluster bootstrap по уникальной test-строке с совместным переносом всех её seed-записей; такой анализ не заявляем выполненным.

## 4. Пропущенные проблемы

1. **Abstract EN называет temporal CI bootstrap.** Это t-CI по трём seed ratios (`parent_g534_check.json:go_cells`), а не P2-A row bootstrap. «Indistinguishability» заменить на прохождение порога по точечной оценке; EN §6 прямо указывает, что joint проигрывает specialist во всех GO cells.
2. **Abstract EN не ограничивает 39.86 модальностью timeseries.** EN §3.5 даёт 26.35 для irregular и 38.55 для tabular NL; поставить метку NL-ts у всего блока (mean/geomean/range).
3. **EN §6 не переносит прямую оговорку RU §6 п.10:** G0v3 не тестирует перенос между модальностями. Это ограничение объёма эксперимента, отдельно от невозможности приписать разницу исходов одной modality (правка Astra №7).
4. **Table 5 визуально выделяет не минимум на Tecator.** Bold specialist 0.976, но ridge 0.871 меньше (`parent_p2a_check.json:per_dataset.tecator.means`). Выделить ridge, если bold означает лучший результат, либо объяснить, что выделяется comparator, а не минимум.

## 5. Вердикт и приоритеты

**READY-WITH-EDITS.** Не подавать до P0. Сохранить GO (scoped), synthetic tabular INCONCLUSIVE и TRANSFER-NOT-REPLICATED. Для этих узких утверждений новый эксперимент не нужен.

- **P0.1:** Исправить знак Δ в EN/RU, убрать статистическое «4/4» из abstract и итоговой формулировки P2-A, описать зависимость seed-записей и отдельно указать 0/4 побед. Pooled CI — только sensitivity.
- **P0.2:** В abstract, results и conclusion заменить equivalence/indistinguishability и объяснение через conditioning или modality на наблюдаемое прохождение cutoff против in-sample specialist; назвать Student t-CI и явно разделить synthetic verdict и LODO.
- **P1.1:** Исправить маркировку ridge в X2, явно перенести ограничение within-modality в EN Limitations и обозначить NL-ts в abstract.
- **P1.2:** Уточнить смысл bold в Table 5 или выделять минимум по строке.

СТАТУС: ЗАВЕРШЁН
