# P2: адверсариальная рецензия

Объект: английская рукопись для TMLR и русский источник. Вердикты протоколов отделены от готовности рукописи.

## 1. Что именно прошло GO (scoped)

Правило G0v3 допускает либо fewshot MASE < 0.8, либо joint_eq ≤ 1.2 × specialist_C. На SW/AR сработала вторая ветвь: все четыре средних отношения выше единицы. Это допустимая по правилу потеря 5.6–19.2%, не превосходство, не equivalence и не доказанная non-inferiority. Верхние границы 95% t-CI по трём seeds: ts/SW 1.131, ts/AR 1.234, irr/SW 1.225, irr/AR 1.261. Только первая ниже 1.2; CI характеризуют вариацию по seeds, а не по новым семействам. Не заменять формальное правило тестом задним числом. [EN §§2–3; audits/parent_g534_check.json]

Знаменатели отвечают на разные вопросы. Specialist_C на синтетике обучен на тех же 400 примерах: это сравнение с in-sample fit. На AR в разбиении 350/50 sp/ridge = 1.59 при обучении ridge на train, а 1.89 — при подгонке ridge к test; ни тот ни другой probe не пересчитывает весь G0v3. В tabular eq/oracle-ridge 1.8–305 нельзя выдавать за достижимый разрыв: у честного cross-family ridge диапазон 1.01–1.99. Независимо от выбора ridge, замена eval-mean на train-mean-proxy оставляет все NL выше naive (1.16–1.77); proxy не означает доступ к реальной target-train выборке. Это проверка устойчивости направления, не тождества величин. [EN §§4.1–4.4; results/p2/p2_tabular.json; audits/x2_scripts/x2_baselines.json]

## 2. P2-A: что исключает LODO

Четырёх таблиц достаточно для решения по заранее заданному правилу на этих четырёх: требовалась победа joint над specialist не менее чем на трёх; не получено даже одной точечной победы. На каждой таблице joint также проиграл target-trained ridge и mean-naive. TRANSFER-NOT-REPLICATED не зависит от того, значимо ли поражение на tecator: отсутствие победы и значимое поражение — разные утверждения. [EN §4.5, Table 5; results/p2a/p2a_results.json]

Для отрицания переноса вообще четырёх таблиц недостаточно. В каждом fold только три источника, обучающие множества пересекаются; seeds и строки не прибавляют независимых доменов. Правило отбора до измерения ограничивает cherry-picking, но не делает выборку представительной. Из 124 колонок tecator оставлены первые 16; одинаковый индекс признака не гарантирует одинаковый смысл. Сравниваются модели с разным доступом к целевым меткам. Проигрыш готовому specialist не исключает, что pretraining помогает при равном бюджете адаптации. Для этого нужен отдельный matched test: одинаковые backbone, target labels и fine-tuning для pretrained и from-scratch на новых таблицах. [EN/RU §4.5]

## 3. Семь возражений рецензента TMLR

| Возражение | Что закрыто; что остаётся |
|---|---|
| Порог заменил статистический тест после NO-GO. | §3.6 показывает: прежние отношения уже почти те же. Это снимает кажущееся противоречие, но не доказывает, что исправления вызвали GO. |
| Почему именно 20% практически приемлемы? | Зафиксированный критерий защищает решение от подгонки в G0v3, но не обосновывает цену потери для пользователя. Оставить только протокольную интерпретацию (§§2–3). |
| На SW/AR достаточно локальной линейной модели. | eq/AR(2) = 0.97–1.16: сравнение сделано, систематическое преимущество pretraining не обнаружено (§3.7). |
| Эффект приписан conditioning. | cf/eq = 0.948–1.043 на GO-ячейках: абляция не показывает последовательного ухудшения; причинная формулировка не защищена (§3.7). |
| Синтетический specialist видел тест, oracle-ridge тоже. | §4 разделяет probe 350/50 и cross-family ridge; полного out-of-sample повтора G0v3 нет. Не переносить дефект synthetic на P2-A. |
| Строки tecator посчитаны независимыми между seeds. | Seed-0 CI включает ноль, pooled CI исключает; строки повторяются. Направление средних устойчиво, значимость нет. Для заявления о значимости нужен парный bootstrap по уникальной test-строке с совместным переносом seeds. [RU/EN §4.5; audits/parent_p2a_check.json; audits/parent_g534_check.json] |
| Различие вызвано модальностью, а не схемой входа, задачей или числом источников? | Не закрыто: синтетические temporal splits и OpenML LODO не являются контролируемой заменой одной модальности. Допустимо сопоставление результатов, не причинная атрибуция. [§§3–4.5] |

## 4. EN против RU и shipped JSON: шесть чисел

Выбрана tecator, поскольку именно здесь расходится трактовка CI. В порядке specialist_C, joint_eq, joint_big, joint_eq_cf, fewshot, ridge обе строки таблиц дают **0.976, 1.392, 1.339, 1.371, 1.295, 0.871**. Независимое арифметическое среднее по `results.tecator_s{0,1,2}[arm].relmse` в `results/p2a/p2a_results.json` при округлении до трёх знаков даёт ту же шестёрку; расхождений 0/6. Это сверка агрегирования, не повтор обучения. [EN Table 5; RU §4.5, строка tecator]

Смысл переведён менее точно, чем числа: EN пишет “joint - specialist < 0”, хотя при меньшем = лучшем rel-MSE разность потерь joint минус specialist на tecator положительна. Отрицательной соответствует обратная разность. RU оставляет только Δ<0 и предупреждает о зависимости строк между seeds; EN связывает 4/4 с seed-0 аудитом, где tecator CI пересекает ноль. Назвать ориентацию контраста в обеих версиях и не смешивать знак и значимость. [audits/parent_p2a_check.json; audits/parent_g534_check.json]

## 5. Цитата EN → замена для рукописи

1. §3, “not worse than the specialist by more than 1.2x” → “The observed mean loss ratio met the 1.2 cutoff; three of four seed-level intervals include that cutoff.”
2. §3, “Conditioning is not the carrier of the effect” → “Removing conditioning did not consistently increase loss on the four passing cells.”
3. §1, “tabular NO-GO replicates as TRANSFER-NOT-REPLICATED” → “The synthetic tabular gate was formally INCONCLUSIVE; the separate OpenML test returned TRANSFER-NOT-REPLICATED.”
4. §4.3, “An honest X2 probe with a 350/50 split” → “X2 held out 50 examples for the specialist but fitted ridge on those 50; fitting ridge on the training 350 instead gives an AR ratio of 1.59.”
5. §4.5, “paired row-bootstrap, joint - specialist < 0 on all” → “Mean joint loss exceeded mean specialist loss on every dataset. For tecator, the seed-0 paired interval for specialist loss minus joint loss includes zero.”
6. §4.5, “does NOT produce a transferable representation” → “did not outperform target-trained specialists or ridge on any of the four held-out tables.”
7. §4.5, “modality matters” → “Outcomes differed between the temporal and tabular protocols; these experiments do not isolate modality.”

## 6. Вердикт: READY-WITH-EDITS

Сохранить GO (scoped) и TRANSFER-NOT-REPLICATED. До подачи исправить знак Δ, отделить 4/4 по направлению от значимости и в обеих версиях ограничить выводы задачами и доступом к меткам. Новый эксперимент не нужен для этих узких выводов; для утверждения о роли модальности или бесполезности представления нужны новые контроли. Промежуточное 4.14 из `audits/parent_revision_X1_X3.md:55` не использовать вместо окончательного AR probe (§4.3).

СТАТУС: ЗАВЕРШЁН
