# ASTRA full-review wave — план и статус (2026-11-20)

Delegation: `deleg_e338ad8d`, модель `gpt-6.2-astra` (verified per child), 6 детей, briefing `planning/ASTRA-A00-briefing.md`.

| # | Child | Scope | Owned file | Статус |
|---|---|---|---|---|
| 0 | sa-0-fb5b243f | методология Q/M, deviations D-M4-1/2/3, догмы D4/D5 | review/ASTRA-methodology.md | running |
| 1 | sa-1-23eec4d5 | P1 claims/статистика/novelty/интеграция расширения | review/ASTRA-P1.md | running |
| 2 | sa-2-4f3cd834 | P2 EN+RU, capacity-matching, honest-vs-oracle | review/ASTRA-P2.md | running |
| 3 | sa-3-6b3bfaa0 | P3 EN+RU + консистентность с M4 (та же G8-панель) | review/ASTRA-P3.md | running |
| 4 | sa-4-04a9ae08 | независимый пересчёт Q2/M1/M4 из raw JSON, cluster-bootstrap, догма D6 | review/ASTRA-statistics.md | running |
| 5 | sa-5-8008bb08 | red-team премисы, догмы D3/D7, publishability, framing | review/ASTRA-redteam.md | running (steer: CJK в goal исправлен) |

Скрипты детей: `audits/astra_scripts/<scope>/`. Дети НЕ редактируют статьи/протоколы/src/results и НЕ делают git-операций.

## Следующие шаги родителя (после прибытия результатов)

1. Verify per batch: файл на диске + word count + CJK-аудит + spot-check чисел против JSON (не self-report).
2. Арбитраж каждой находки ACCEPT/MODIFY/REJECT с независимым пересчётом load-bearing чисел родителем.
3. Применить rewrite-планы к paper/*.md (версии bump), пересобрать claim ledger + MANIFEST, синхронизировать vault publications/.
4. При необходимости — counter-review волна на другой модели (Sol) по findings Astra.
5. Сводный отчёт пользователю: общая картина по направлению, не только changelog.

Бюджет: OpenAI $52, потрачено ~$1–2; волна 6 Astra-критиков — ориентировочно $3–8.

## Родительская работа во время волны (выполнено)

- `3f9e713`: briefing + wave-plan закоммичены до/во время dispatch.
- `3c3306c`: исправлен рассинхрон версий P3 EN в `src/p1_build_claim_ledger.py` (v0.4.1→v0.4.2, 2670 слов); ledger пересобран; MANIFEST 326/326. ВНИМАНИЕ: MANIFEST мог захватить in-flight файлы детей (`audits/astra_scripts/`, `review/ASTRA-*`) — обязательный rebuild после завершения волны.
- Отложено до конца волны (дети читают эти файлы): `make reproduce`, vault-синхронизация publications/, финальный MANIFEST.