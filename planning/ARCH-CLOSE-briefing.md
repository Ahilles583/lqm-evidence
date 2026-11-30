# ARCH-CLOSE: закрывающая волна Astra6.2 — briefing

Дата: 2026-11-30. Родитель: Hermes (qwen4-max). Дети: `gpt-6.2-astra` (явная команда
пользователя на OpenAI), reasoning_effort low. Бюджет: остаток ~$27,10, сгорает 01.12.2026.
Предыдущая волна: `deleg_d5b6f96b` (6 критиков), арбитраж `planning/ARCH-arbitration.md`,
коммит `18efe33`. Все P0/P1-фиксы применены родителем и верифицированы.

## Контекст (читать ДО работы)
- `planning/ARCH-arbitration.md` — что подтверждено/применено/отклонено.
- `review/ARCH-*.md` (6) — находки первой волны.
- `paper/P1-draft.md` (v0.4.9), `P2-draft-en.md` (v0.4.7), `P3-icbinb-en.md` (v0.4.7).
- `results/p1/claim_ledger.json`, `results/p3/p3_results.json`, `results/expansion/m4_*.json`.
- `audits/parent_arch_overlap_check.{py,json}`, `audits/parent_g534_check.json`.

## Жёсткие правила (нарушение = отклонение работы)
1. Язык отчётов — РУССКИЙ, термины EN. CJK-иероглифы ЗАПРЕЩЕНЫ (regex [\u4e00-\u9fff\u3040-\u30ff]).
2. Все числа — ТОЛЬКО из shipped JSON / пересчёта кодом. Не выдумывать. Не подгонять порог.
3. Скрипты — ТОЛЬКО в `audits/arch_close_scripts/<role>/`. Отчёт — `review/ARCH-CLOSE-<role>.md`.
4. НЕ менять статьи, Makefile, tools/, results/, planning/ (кроме своего отчёта). Только читать + свои скрипты.
5. НЕ запускать опыты A–E (не авторизованы). Только предрегистрация-документ.
6. Креды presence-only; не печатать ключи/токены/пути /Users/... в отчётах.
7. Ранний драфт на диск, затем посекционная доработка. Отчёт ≤ 9000 chars.
8. Каждая находка — с ссылкой на файл:строку или пересчёт. Маркеры [verified]/[unverified].

## Роли (disjoint ownership)
- **verify-fixes**: независимо пересчитать/проверить применённые фиксы (overlap 54/97,
  baseline 0.0019, Makefile verify C7, supplementary MANIFEST). Подтвердить или опровергнуть.
- **prereg-ab**: написать предрегистрацию опытов A и B (ARCH-experiments) как готовый к
  запуску протокол: гипотезы, arms, controls, PASS-критерий, bootstrap/RNG/Bonferroni,
  deviations-лог, stop-rule. НЕ запускать.
- **appendix-drafts**: драфты EN-блоков для P1 Appendix (overlap direction sensitivity,
  metric-sensitivity) и P3 (cost-model limitation, P3-INCONCLUSIVE framing). Только текст,
  числа из JSON. Не вставлять в статьи.
- **redteam-final**: финальный adversarial проход по 3 статьям после правок: остаточные
  overclaim, двойное толкование, что рецензент TMLR/ICBINB атакует. Приоритеты P0/P1/P2.