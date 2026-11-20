# A00 — общий брифинг волны полного пересмотра Astra (2026-11-20)

Цель волны: адверсариальный пересмотр ВСЕЙ системы LQM и всех публикаций после расширения Q/M. Каждый критик атакует свой scope, выносит вердикты и выдаёт **конкретный rewrite-план** (что переписать, какие абзацы/секции, какие числа заменить на какие). Родитель затем арбитрирует и применяет.

## Что такое система (кратко)

НИР «Large Quantitative Models» (LQM): универсальные предобученные верификаторы прогнозов. Три статьи:
- **P1** (`paper/P1-draft.md`, EN, v0.4.5): главный тезис «predictiveness ≠ utility»; universality falsified 4/6; INVERSION-NOT-REPLICATED 2/6; D1/D2 декомпозиции.
- **P2** (`paper/P2-draft-en.md` EN + `paper/P2-draft.md` RU, v0.4.3): joint-vs-specialist, honest ridge vs oracle, P2-A 0/4.
- **P3** (`paper/P3-icbinb-en.md` EN v0.4.2 2670 слов + `paper/P3-draft.md` RU v0.4.1): G8 usefulness panel, 0/6 окупаемой верификации, oracle-gap, MDE.

Продуктовые вердикты: DEMAND-INCONCLUSIVE, NICHE-NO-GO (не пересматриваются этой волной без новых данных).

## Результаты расширения (все предрегистрированы, $0 API)

| Этап | Файл результата | Вердикт | Ключевые числа |
|---|---|---|---|
| Q0/Q1 | `planning/EXPANSION-q0q2-feasibility.md`, `results/expansion/q1_inventory.json` | PASS | Beijing 636 пар/21 блок; Bike 284/11 |
| Q2 dev-pilot | `results/expansion/q2_dev_pilot.json` | FAIL power → STOP | Beijing +0.148/+0.210 power 0.417; Bike −0.566/−0.810 power 0.117; порог power ≥0.80 |
| M1 dev-gate | `results/expansion/m1_dev_gate.json`, `planning/M1-dev-gate-result.md` | PASS | median oracle headroom 0.137 ≥ 0.03; дефект scale-invariance прокси; cif 0.812× — артефакт 4-оконной панели |
| M1 full | `results/expansion/m1_full_results.json`, `planning/M1-full-result.md` | NEGATIVE, невалиден как наука | Δ −3058 CI[−7935,−108]; 2 дефекта дизайна (normalized-target/native-eval; вырожденная панель) |
| M1-v2 | `results/expansion/m1v2_results.json`, `planning/M1-v2-result.md` | INCONCLUSIVE, Δ=0 CI[0,0] | changed_frac=0 на 6×5; placebo хуже в 1.7–5.3×; полная панель 377/54/1008/1098/70/18; ветка cheap ctx-only selection закрыта |
| M4-cascade | `results/expansion/m4_results.json`, `planning/M4-cascade-result.md` | M4-REDUNDANT | V-слоты Δ+0.0014 CI[−0.006,+0.009] < 0.02; cascade−probe +0.0494 CI[+0.036,+0.065]; cost 1.50 при cap 3.12; escalation rate 20–29%; deviations D-M4-1/2/3 |

Протоколы: `protocols/m1-dev-gate-protocol.md`, `m1-full-protocol.md`, `m1-v2-protocol.md`, `m4-cascade-protocol.md` (все frozen до вычислений). Код: `src/m1_dev_gate.py`, `src/m1_full_run.py`, `src/m1v2_run.py`, `src/m4_cascade_run.py`, `src/expansion_q1_inventory.py`, `src/expansion_q2_dev_pilot.py`.

Консенсусные «догмы» расширения (атаковать):
- D1: «predictiveness ≠ utility подтверждён тремя независимыми механизмами».
- D2: «cheap ctx-only selection закрыт с доказательством (Δ=0)».
- D3: «budgeted escalation без верификаторов +4.9 п.п. — публикуемый положительный остаток».
- D4: «M1 full невалиден, но v2 корректно его заменяет».
- D5: «deviations D-M4-1/2/3 легитимны (до метрик), а не подгонка».
- D6: «oracle-headroom существует (0.06–0.29), но недостижим дешёвыми сигналами».
- D7: «расширение исчерпано; корпус можно закрывать».

## Дисциплина (обязательна для всех)

1. Язык отчёта — русский, термины English. **CJK-иероглифы запрещены полностью.**
2. Все числа — только из файлов-источников (JSON/код), вставка по памяти запрещена. Числа брифинга — ориентир, сверять с JSON.
3. Не выдумывать arXiv ID/URL; ≤2 попытки на источник; маркеры [verified]/[snippet]/[abstract]/[unverified].
4. Вердикты принудительные: refuted / limited / stands (или confirmed / limited / refuted для second-order). «It's complicated» — не результат.
5. Критики НЕ меняют предрегистрированные вердикты и НЕ редактируют статьи/протоколы/код. Только свой отчёт + свои скрипты в `audits/astra_scripts/<scope>/`.
6. **Одна секция за tool-вызов**: первым вызовом write_file скелета отчёта, затем каждый вызов добавляет ровно одну секцию (patch/append). Не генерировать весь отчёт в памяти.
7. Анти-цикл: 2 неудачные попытки на источник → пометить unverified и идти дальше. web_search может давать 403 → fallback `curl -sL https://arxiv.org/abs/<id>` или web_extract.
8. Реквизиты/ключи не печатать. Git не трогать (коммитит родитель).
9. Формат находки: ID (напр. A1-01) → severity (critical/major/minor) → claim → evidence (файл+числа/цитата) → verdict → **конкретное действие для родителя** (переписать секцию X статьи Y: было→стало; или новый эксперимент-гейт с ценой).
10. Отчёт завершить футером «СТАТУС: ЗАВЕРШЁН» и сводной таблицей вердиктов.
11. Цель по объёму: 1500–3500 слов на отчёт (A6 может 4000+).

## Владелец файлов

Каждый критик пишет ТОЛЬКО: `review/ASTRA-<scope>.md` + `audits/astra_scripts/<scope>/*`. Всё остальное read-only. Родитель арбитрирует и применяет rewrite-планы сам.