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

## Следующие шаги родителя (после прибытия результатов)
1. Verify per batch: файл на диске + word count + CJK-аудит + spot-check чисел против JSON.
2. Арбитраж каждой находки ACCEPT/MODIFY/REJECT с независимым пересчётом load-bearing чисел.
3. Сводный отчёт пользователю: общая картина + архитектурные аспекты + приоритетные опыты.
4. Применить arbitrated edits (если есть) → rebuild ledger + MANIFEST → vault sync → commit.
5. Reset delegation pin обратно на qwen4-max/alibaba после волны.