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
- Следующее вероятное окно: **ICBINB@ICLR 2027** (workshops 29–30.04.2027, San Francisco). Call for Workshops **опубликован** [16]: acceptance notification воркшопов **07.12.2026** (исправлено 29.11 по первоисточнику CallForWorkshops; ранее ошибочно 29.11), рекомендованный авторский дедлайн **01.02.2027**. Авторский CFP ICBINB 2027 — после acceptance. **Мониторить с 07.12.2026** (cron `icbinb-iclr2027-cfp`).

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
5. Альтернативы проверены (см. раздел «Разведка альтернатив» ниже): **открытых тематических окон на 21.11.2026 нет**. Реалистичная цель — ICBINB@ICLR 2027, авторский дедлайн ~01.02.2027 (рекомендованный iclr.cc).

## Разведка альтернатив (2026-11-21): открытых тематических окон НЕТ

Метод: агрегатор aiworkshoptracker (NeurIPS 2026 export, snapshot 2026-11-20, 130 воркшопов) — **только как карта кандидатов**; каждый дедлайн перепроверен по сайту организаторов (первоисточник). Агрегатор НЕ принимается как источник дедлайнов.

**Сводка NeurIPS 2026 (130 воркшопов):** 125 Past, 3 Not running, 1 Deadline-unknown, 1 Open. Единственный Open — «The Smart Buildings Challenge» (competition, дедлайн 15.01.2027) — **тематически не подходит P3** (здания/IoT, не verifier utility). Deadline-unknown — «World Models and Agents for Physical AI» (DALR) — оказался **CVPR 2027** воркшопом (Seattle, июнь 2027; CFP opens 20.01.2027, archival deadline 05.03.2027), тематика robotics/world models — не P3.

**7 тематических кандидатов — все закрыты (verified по сайтам организаторов):**

| Воркшоп | Сайт организаторов | Дедлайн сабмита (verified) | Воркшоп | Релевантность P3 |
|---|---|---|---|---|
| Trust-AI-Eval (TAE) | tai-eval.github.io | **29.08.2026 AoE** (past) | 12.12.2026 Sydney | evaluation reliability — высокая, но закрыт |
| E-values: From Statistics to ML | e-values-workshop.github.io | **05.09.2026 AoE** (extended; past) | 13.12.2026 | inference/uncertainty — средняя, закрыт |
| Foundation Models for Temporal Systems (FMTS) | fmts-workshop.github.io | **16.09.2026 11:59 UTC** (past) | 11.12.2026 Sydney | time series — средняя, закрыт |
| Resource-Aware Agentic AI | resource-aware-workshop.github.io | **29.08.2026 AoE**; «Submissions are closed» | 13.12.2026 Atlanta | cost-aware routing — высокая, но закрыт |
| AI for Meta-Science | ai4metascience.org | **29.08.2026 AoE** (past) | 13.12.2026 Paris | research practice/negative results — средняя, закрыт |
| Sim2Science | www.sim2science.com | **29.08→02.09.2026 AoE** (past) | 12.12.2026 Paris | imperfect models — средняя, закрыт |
| ICBINB-BIO | icbinb-bio.github.io | **02.09.2026 AoE** (past) | 11.12.2026 Sydney | biology-only — не подходит |

Вывод: **подать P3 «сейчас» в тематический воркшоп нельзя** — все окна закрыты (дедлайны авг–сен 2026, сегодня 21.11.2026). Ближайшее реалистичное окно — ICBINB@ICLR 2027.

## ICLR 2027 — точные даты (первоисточник iclr.cc/Conferences/2027/CallForWorkshops) [16]

- Workshop Application Open: 08.09.2026; **Application Deadline: 09.10.2026 11:59pm AoE** (для организаторов, прошёл).
- **Workshop Acceptance Notification: 07.12.2026** (первоисточник iclr.cc/Conferences/2027/CallForWorkshops, проверено 29.11.2026; прежняя запись 29.11 была ошибочной). **Мониторить cron'ом.**
- **Suggested Submission Deadline for Workshop Contributions: 01.02.2027** (рекомендованный авторский дедлайн; каждый воркшоп ставит свой).
- Mandatory Accepted Paper Notification: 26.02.2027 11:59pm AoE.
- Workshops: 29–30.04.2027 (на странице опечатка «2026», контекст — ICLR 2027), San Francisco, California, US.
- OpenReview: `ICLR.cc/2027/Workshop_Proposals` (groups-эндпоинт отвечает). LLM-usage disclosure обязателен и для proposal, и для статей.
- **Авторский CFP ICBINB@ICLR 2027 ещё не опубликован** (зависит от acceptance 07.12.2026). Формат — по эталону ICBINB@ICLR 2026 (full ≤8 стр., ICLR style, double-blind, non-archival, LLM-disclosure); при выходе CFP 2027 — перепроверить и заменить style на iclr2027.

## Файлы

- `planning/icbinb/icbinb-iclr2026-style.zip` + распакованный `iclr2026-style/`
- `planning/icbinb/icbinb-bio-neurips2026-style.zip` + `bio2026-style/`

## Источники

[12] https://sites.google.com/view/icbinb-2026/submit — CFP ICBINB@ICLR 2026 [verified, browser 2026-11-21]
[13] https://icbinb-bio.github.io/submit/ — CFP ICBINB-BIO@NeurIPS 2026 [verified, browser 2026-11-21]
[14] https://icbinb.cc/workshops.html — серия воркшопов [verified]
[15] https://neurips.cc/Conferences/2026/Schedule?type=Workshop — расписание NeurIPS 2026 [verified, curl]
[16] https://iclr.cc/Conferences/2027/CallForWorkshops — Call for Workshops ICLR 2027 [verified, curl 2026-11-21]
[17] https://tai-eval.github.io — Important Dates [verified, curl 2026-11-21]
[18] https://e-values-workshop.github.io — CFP, extended deadline [verified, curl 2026-11-21]
[19] https://fmts-workshop.github.io — Timeline [verified, curl 2026-11-21]
[20] https://resource-aware-workshop.github.io/ — Key Dates, «Submissions are closed» [verified, curl 2026-11-21]
[21] https://ai4metascience.org/ — Important Dates [verified, curl 2026-11-21]
[22] https://www.sim2science.com/ — Important Dates [verified, curl 2026-11-21]
[23] https://dalr2027.github.io/ — DALR @ CVPR 2027, Key dates [verified, curl 2026-11-21]
Агрегатор (только карта кандидатов, НЕ источник дедлайнов): https://aiworkshoptracker.com/exports/neurips-2026-workshops.md (snapshot 2026-11-20, 130 workshops).
Доп.: https://iclr.cc/Conferences/2027/Dates (workshops 29–30.04.2027, TBA) [verified]; OpenReview API groups ICLR.cc/2026/Workshop/ICBINB и NeurIPS.cc/2026/Workshop/ICBINB-BIO [verified, curl].
## Поправка дат (проверено 29.11.2026, первоисточник CallForWorkshops ICLR 2027)

- Workshop Application Deadline: 09.10.2026 (прошёл).
- **Workshop Acceptance Notification: 07.12.2026** — НЕ 29.11.2026.
- Suggested Submission Deadline for Workshop Contributions: **01.02.2027**.
- Mandatory Accepted Paper Notification: 26.02.2027 AoE.
- Workshops: 29–30.04.2027, San Francisco (в тексте страницы опечатка «2026»).
- **OpenReview: создание нового аккаунта может занять 2 недели и более** —
  организаторам и участникам рекомендуют регистрироваться заранее. Для нас это
  означает: аккаунт OpenReview нужен ЗАДОЛГО до 01.02.2027.
- Источники: https://iclr.cc/Conferences/2027/CallForWorkshops ; https://icbinb.cc/
  (на 29.11.2026 новости ICBINB всё ещё указывают на ICLR 2026 — издания 2027 не анонсировано).
