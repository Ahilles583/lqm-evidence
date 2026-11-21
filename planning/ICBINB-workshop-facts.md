# ICBINB: уточнение воркшопа для P3 — факты от организаторов

Дата проверки: 2026-11-21. Метод: сайты организаторов через браузер (curl для OpenReview API и style-архивов).
Все источники — первоисточники организаторов; ledger: `scratch/pub_ledger.json` [12–15].

## Ключевой факт: ближайших открытых ICBINB-окон НЕТ

Сегодня 21.11.2026. Оба актуальных издания ICBINB уже закрыли приём:

| Издание | Тема | Дедлайн сабмита | Воркшоп | Статус на 21.11.2026 |
|---|---|---|---|---|
| **ICBINB@ICLR 2026** | Where Large Language Models Need to Improve | **12.02.2026 AoE** (прошёл) | 26–27.04.2026, Rio de Janeiro | прошёл |
| **ICBINB-BIO@NeurIPS 2026** | Failure Modes of AI in Biology | **02.09.2026 AoE** (extended; прошёл) | 11.12.2026, Sydney | camera-ready 11.11.2026 прошёл |

- Общий («не-био») ICBINB на NeurIPS 2026 **не проводится**: в расписании NeurIPS 2026 единственный ICBINB — биологический [15]; серия: NeurIPS 2020–2023 → ICLR 2025 → ICLR 2026 [14].
- ICBINB-BIO тематически **не подходит** P3 (наш P3 — синтетические regression-задачи, не biology) и приём закрыт.
- Следующее вероятное окно: **ICBINB@ICLR 2027** (workshops 29–30.04.2027, ICLR 2027 Dates, iclr.cc — место/даты TBA). Call for workshops ещё не опубликован; дедлайн воркшоп-статей обычно ~февраль. **Требует мониторинга.**

## ICBINB@ICLR 2026 — правила (эталон формата серии) [12]

Источник: https://sites.google.com/view/icbinb-2026/submit (CFP организаторов).

- **Форматы:** full papers **до 8 страниц** (без references/appendices); tiny papers **до 4 страниц** main text. Unlimited appendices, рецензенты не обязаны читать.
- **Шаблон:** ICLR 2026 style files (скачаны: `planning/icbinb/iclr2026-style.zip`, 42 522 B, `iclr2026_conference.sty`; колонтитул «Under review as a workshop paper at ICLR 2026»). **Не TMLR.**
- **Сабмит:** OpenReview `ICLR.cc/2026/Workshop/ICBINB` (группа подтверждена через API).
- **Double-blind**, включая linked material (анонимизировать репозитории!).
- **Non-archival**; accepted papers на OpenReview. Concurrent submissions разрешены при соблюдении политики целевой площадки (→ P1/P2 в TMLR совместимы).
- Обязателен **LLM-usage disclosure** (короткий абзац о роли LLM); рекомендованы ethics + reproducibility statements (не входят в лимит).
- Full paper структура: Problem → Proposed approach → Observed outcome (negative/null/unexpected, с метриками/CI/compute/seed) → Reason for failure (диагностики/абляции, boundary conditions, actionable takeaways).
- Темы 2026: limitations LLM-систем, agentic/adaptive failures, evaluation mismatches, shortcut learning, negative results. P3 (verifier ≠ utility, cost-aware routing fails) попадает в «evaluating and deploying» + adaptive strategies, но LLM-фокус 2026 — риск mismatch (наш стек — классические регрессоры + probes).
- Даты издания: submit 12.02.2026; notification 01.03.2026; camera-ready 19.04.2026; workshop 26–27.04.2026.
- Контакты: cant.believe.it.is.not.better@gmail.com; mailing list groups.google.com/g/icbinb (закрыт для чтения без подписки); X @ICBINBWorkshop; Bluesky icbinb.bsky.social.

## ICBINB-BIO@NeurIPS 2026 [13][15]

Источник: https://icbinb-bio.github.io/submit/ ; OpenReview `NeurIPS.cc/2026/Workshop/ICBINB-BIO` (API подтвердил title/website/contact).
- Full ≤8 стр., tiny ≤4 стр.; шаблон NeurIPS 2026 (`neurips_2026.sty`, скачан `planning/icbinb/icbinb-bio-neurips2026-style.zip`); double-blind; non-archival; LLM-disclosure обязателен.
- Дедлайн extended до 02.09.2026; notification 29.09.2026; camera-ready 11.11.2026; workshop 11.12.2026 Sydney.
- Контакт: icbinbbio@gmail.com. **Для P3 нерелевантен (biology-only).**

## Что это значит для P3

1. **P3 нельзя подать «сейчас» в ICBINB** — открытых окон нет. Реалистичная цель: ICBINB@ICLR 2027 (CFP ожидается ~конец 2026 / начало 2027, дедлайн ~февраль 2027).
2. Текущий EN P3 (2664 слова ≈ 5–6 стр. в ICLR-шаблоне) укладывается в **full ≤8 стр.**; tiny ≤4 стр. потребовал бы сокращения.
3. LaTeX-скелет P3 делать в **ICLR-шаблоне** (не TMLR): `iclr2026_conference.sty` как база; при выходе CFP 2027 — заменить на iclr2027 style.
4. До сабмита добавить: LLM-disclosure paragraph (у нас LLM использовались для ревью/арбитража — раскрыть честно), анонимизированные code/data-ссылки (Zenodo anonymous view / anonymous.4open.science), ethics/reproducibility statements.
5. Альтернативы, если не ждать ICLR 2027: TMLR (rolling, как P1/P2) или NeurIPS 2026 workshops с открытым поздним приёмом — **не проверялись**, отдельная задача.

## Файлы

- `planning/icbinb/icbinb-iclr2026-style.zip` + распакованный `iclr2026-style/`
- `planning/icbinb/icbinb-bio-neurips2026-style.zip` + `bio2026-style/`

## Источники

[12] https://sites.google.com/view/icbinb-2026/submit — CFP ICBINB@ICLR 2026 [verified, browser 2026-11-21]
[13] https://icbinb-bio.github.io/submit/ — CFP ICBINB-BIO@NeurIPS 2026 [verified, browser 2026-11-21]
[14] https://icbinb.cc/workshops.html — серия воркшопов [verified]
[15] https://neurips.cc/Conferences/2026/Schedule?type=Workshop — расписание NeurIPS 2026 [verified, curl]
Доп.: https://iclr.cc/Conferences/2027/Dates (workshops 29–30.04.2027, TBA) [verified]; OpenReview API groups ICLR.cc/2026/Workshop/ICBINB и NeurIPS.cc/2026/Workshop/ICBINB-BIO [verified, curl].