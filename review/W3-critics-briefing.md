# W3 — волна критиков (2026-11-28): атака догм после сведения W2

База: коммит `fe83481` (MANIFEST 465 OK, reproduce PASS, claim ledger rechecks match).
Модель детей: qwen4-max (шлюз qwencloud/alibaba). OpenAI — только по явной команде (не давалась).

## Контекст для всех детей (читать ПЕРВЫМ)
- Репозиторий: `~/lqm-evidence/` (git). Статьи: `paper/P1-draft.md` (EN, TMLR), `paper/P2-draft-en.md` (EN, TMLR), `paper/P3-icbinb-en.md` (EN, ICBINB@ICLR 2027, лимит 5 стр. — выполнен). RU-источники: `paper/P2-draft.md`, `paper/P3-draft.md`.
- Отчёты W2: `review/W2-*.md`; арбитраж родителя: `review/W2-arbitration.md` (прочитать обязательно — там верифицированные и ОТКЛОНЁННЫЕ findings).
- Все числа — ТОЛЬКО из shipped JSON (`results/**`, `paper/p2_tables.json`, `audits/x3_scripts/x3_probes.json`). Self-report ≠ факт. Пересчёт — своим кодом, печатать числа.
- Правила: только чтение + свой отчёт + свой scripts-каталог `audits/w3_scripts/<role>/`. НЕ менять статьи/данные/конфиг/чужие отчёты. Вердикты не переписывать.
- Отчёт: RU, термины EN, без CJK (проверить regex [\u4e00-\u9fff\u3040-\u30ff]). Каждый finding: severity P0/P1/P2, файл:строка, доказательство (число из JSON или код), предлагаемая правка. Формат по догме: контраргумент → steelman альтернативы → вердикт (refuted/limited/stands) → что менять.
- Писать отчёт ПОСЕКЦИОННО: сначала скелет+вердикты на диск, затем по одной секции за вызов (защита от stall).

## Догмы-мишени (принятые консенсусом W2 без атаки)
- D1. «predictiveness ≠ utility» — центральная рамка всех трёх статей. Не является ли она тавтологией/нефальсифицируемой? Что было бы положительным случаем и почему он не найден — свойство мира или дизайна?
- D2. «clipped metric создаёт инверсию» (P1) — не является ли инверсия артефактом конкретного порога clip? Monash 2/6 negative — достаточно ли «INVERSION-NOT-REPLICATED» или эффект просто scale-dependent?
- D3. «mean of per-seed CI bounds» как estimand (P1/P3) — статистически корректен ли этот estimand вообще? Псевдорепликация? Cluster-структура (seed×family×task) учтена?
- D4. «family-prior избыточность» (P3) — prior_share ≈0.86 как отношение корреляций. Не скрывает ли это реальную instance-информацию? Greedy-разность +0.021 — почему не протестирована как гипотеза?
- D5. «tolerance GO (scoped)» (P2) — eq ≤1.2×sp при in-sample specialist. Не является ли порог 1.2 post-hoc? 3/4 порогов внутри t-CI — что это значит для вердикта?
- D6. «LLM-disclosure достаточно» — раскрытие роли LLM в workflow. Достаточно ли для TMLR/ICBINB политик? Не является ли «multi-model critic waves» itself методологическим риском (correlated errors)?
- D7. Page-budget P1 24 стр. (appendix A/B) — не потеряны ли ключевые caveats в appendix? TMLR не лимитирует, но desk-reject риск от объёма.
- D8. Программа как целое: DEMAND-INCONCLUSIVE / NICHE-NO-GO + три negative/scoped статьи — публикуемо ли это как связный вклад? Или три отдельных negative result без позитивного ядра?

## Дети
| Ребёнок | Роль | Мишени | Отчёт |
|---|---|---|---|
| w3-stat | статистик-критик | D2, D3, D5 + пересчёт load-bearing чисел своим кодом | review/W3-stat-critic.md |
| w3-method | методолог-критик (код+данные) | D1, D4, D6 + leakage/post-hoc аудит src/ | review/W3-method-critic.md |
| w3-premise | red-team программы | D7, D8 + публикуемость, venue-fit | review/W3-premise-critic.md |

## Статус
- [x] spawn (deleg_23787ccc, 3 ребёнка: stat/method/premise)
- [x] reports in (stat/method — файлы детей; premise — записан родителем из task-2.log)
- [x] parent verification + arbitration (review/W3-arbitration.md; применено в 2ac5012 + 30d3910; reproduce PASS, MANIFEST 499 all OK)