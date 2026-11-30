# ARCH wave — план и статус (2026-11-29)

Delegation: модель `gpt-6.2-astra` (probe verified: /v1/responses status=completed),
api_mode codex_responses, reasoning_effort low. Briefing `planning/ARCH-A00-briefing.md`.
Бюджет: OpenAI ~$35.86 (сгорает завтра). Цель — использовать на архитектурную проработку
и оценку всех аспектов + рекомендации по доп. опытам.

| # | Child | Scope | Owned report | Scripts dir |
|---|---|---|---|---|
| 0 | ARCH-architecture | архитектура repo/pipeline: src/, tools/, Makefile, MANIFEST, ledger, portability, reproduce | review/ARCH-architecture.md | audits/arch_scripts/architecture/ |
| 1 | ARCH-statistics | независимый пересчёт всех headline из raw JSON, cluster-bootstrap, power, MDE | review/ARCH-statistics.md | audits/arch_scripts/statistics/ |
| 2 | ARCH-methodology | leakage, post-hoc thresholds, circular proxies, pseudo-replication, baseline-fix audit | review/ARCH-methodology.md | audits/arch_scripts/methodology/ |
| 3 | ARCH-experiments | рекомендации по доп. опытам: цена, wall-time MPS, verdict impact, P0/P1/P2 | review/ARCH-experiments.md | audits/arch_scripts/experiments/ |
| 4 | ARCH-papers | оценка 3 статей: claims/novelty/framing/структура, что усилить, arch-аспекты в appendix | review/ARCH-papers.md | audits/arch_scripts/papers/ |
| 5 | ARCH-redteam | red-team премисы + publishability + strongest-case-fails + steelman defense | review/ARCH-redteam.md | audits/arch_scripts/redteam/ |

Дети НЕ редактируют paper/*.md, protocols/, src/, results/, Makefile, MANIFEST.
Дети НЕ делают git-операций. Только читают + пишут свой отчёт + свои скрипты.

## Статус (обновлено 2026-11-30)
- Волна 1 (`deleg_d5b6f96b`): 6/6 completed. Отчёты прочитаны, CJK 0.
- Арбитраж: `planning/ARCH-arbitration.md`. P0/P1-фиксы применены + верифицированы.
- Коммит `18efe33`: фиксы Makefile/build_supplementary, P1 v0.4.9 / P2 v0.4.7 / P3 v0.4.7,
  PDF rebuild (P1 26 / P2 14 / P3 8 стр., CJK 0 Cyrillic 0, 0 undefined), MANIFEST 536 all OK,
  supplementary 453 entries identity 0, GPT Image 2.6 тизеры (concepts_gpt26/).
- Волна 2 ARCH-CLOSE (`deleg_37da838f`, briefing `planning/ARCH-CLOSE-briefing.md`, коммит
  `f02448f`): 4 ребёнка — verify-fixes / prereg-ab / appendix-drafts / redteam-final. Запущена.
- Reset delegation на qwen4-max — ПОСЛЕ завершения волны 2.

## Следующие шаги родителя (после прибытия результатов волны 2)
1. Verify per batch: файл на диске + CJK-аудит + spot-check чисел против JSON.
2. Арбитраж находок волны 2 → `planning/ARCH-arbitration.md` (дополнить).
3. Сводный отчёт пользователю: архитектурные аспекты + приоритетные опыты A–E.
4. Применить arbitrated edits (если есть) → rebuild ledger + MANIFEST → vault sync → commit.
5. Reset delegation pin обратно на qwen4-max/alibaba после волны.