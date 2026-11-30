# ARCH wave briefing (2026-11-29) — общая для всех детей

## Программа и текущий статус
НИР «универсальные предобученные LQM / верификаторы». Научная часть закрыта:
Q0–Q2 → FAIL по мощности / STOP; M1 dev-gate PASS → full NEGATIVE → M1-v2 Δ=0;
M4-cascade → M4-REDUNDANT (pre-buy leakage). Продукт: DEMAND-INCONCLUSIVE, NICHE-NO-GO.
Рамка: «predictiveness ≠ utility». Три публикации НЕ сливаются:
- P1 (TMLR): verifier score ↔ accuracy correlation inversion на реальных доменах.
- P2 (TMLR): criterion-change reclassification, transfer-not-replicated.
- P3 (ICBINB@ICLR 2027): verifier predictiveness ≠ routing utility в tested channels.

Релизная подготовка закрыта: лицензии Apache-2.0 + CC BY 4.0, верифицированный .bib
(36 записей, 28 в PDF), natbib, supplementary (438 entries, identity-clean),
MANIFEST 515, make reproduce PASS (PY=venv). HEAD a967ccd.

## Цель ЭТОЙ волны (ARCH)
Не повторять научный ревью (уже был ASTRA/Sol/W2/W3). Фокус:
1. АРХИТЕКТУРНАЯ проработка evidence-репозитория и пайплайна (src/, tools/, Makefile,
   MANIFEST, claim ledger, portability, reproduce).
2. Оценка ВСЕХ аспектов проделанной работы: что слабо, что можно усилить.
3. РЕКОМЕНДАЦИИ по дополнительным опытам: конкретные, с ценой, wall-time на локальном
   MPS (MacBook Air M5 16GB), какой verdict меняют/усиливают, приоритет P0/P1/P2.
4. Подсветить архитектурные аспекты, которые стоит вынести в статьи/appendix.

## Дисциплина (обязательна)
- Все числа — ТОЛЬКО из shipped JSON, не из прозы и не из этой таблицы. Verify against JSON.
- Не выдумывать arXiv ID / URL / DOI / repo URL. ≤2 попытки на источник; маркеры
  [verified]/[snippet]/[abstract]/[unverified].
- Не менять предрегистрированные verdict-коды. Находки и proposed fixes → родителю.
- Не редактировать paper/*.md, protocols/, src/, results/, Makefile, MANIFEST.
- Не делать git-операций (add/commit). Только читать + писать свой отчёт + свои скрипты.
- CJK-иероглифы запрещены полностью (regex [\u4e00-\u9fff\u3040-\u30ff]). Кириллица в EN-телах — дефект.
- Отчёт на РУССКОМ, термины EN. Каждый факт с inline-источником (путь к JSON или URL).
- Писать отчёт ПОСЕКЦИОННО: skeleton + первый раздел на диск СРАЗУ, затем каждый
  следующий раздел отдельным patch/append. Не генерировать весь отчёт в памяти одним куском.
- Ранний полный черновик на диске, потом уточнение. Собирать источники без записи отчёта — провал.

## Ключевые артефакты (читать, verify against JSON)
- results/p1/replication.json, results/p1/claim_ledger.json (35 артефактов)
- results/p2/p2_tabular.json, results/gates/g0v3.json, results/gates/g0v3_verdict.json
- results/p3/p3_results.json (aggregate.pooled.arms["0.0"] = baseline 0.4452160795529683),
  results/p3/diagnostic_within_task.json
- results/expansion/{m1v2_summary,m4_summary,m4_results}.json
- audits/parent_g534_check.json (исправлен: baseline был wv=0.2 arm, теперь wv=0.0)
- src/p1_run_replication_v2.py, src/p1_build_claim_ledger.py, src/p1_build_manifest.py
- src/_repo_root.py, tools/portable_paths.py, tools/build_bib.py, tools/build_supplementary.py
- Makefile, MANIFEST, paper/latex/build_latex.py
- review/W3-arbitration.md (последний арбитраж), planning/ICBINB-workshop-facts.md

## Замороженные научные числа (verify against JSON, не доверять таблице)
P1: D1 −0.306±0.067 pooled [−0.36184,−0.25027]; D2 −0.362±0.054 pooled [−0.39977,−0.32339];
tourism clipped −0.101 [−0.125,−0.077] Holm p 0.000, unclipped +0.124, 94.4%; overlap 54/265=20.4%.
P2: max eq/AR 1.164; honest ridge 1.01–1.99× (9/9>1); Tecator Δ −0.4163 CI [−0.765,+0.232];
D5 knife-edge thr 1.15→2/4 GO, 1.20→4/4.
P3: baseline wv=0 = 0.4452160795529683; λ=0.05 corr 0.4597 cost 2.09 Δ≈+0.0145;
weak/null-verifier Δ=+0.0019320380911482249 (в текстах +0.0019); prior_share 0.8645526;
MDE_80% 0.0010; 0/6 окупаемости; greedy−policy +0.0225 t-CI [−0.004,+0.049].
M4: V−VF +0.0014 CI[−0.0063,+0.0087]; V-arm +0.0494 CI[+0.036,+0.065]. M1-v2 Δ=0 CI[0,0].
Q2: Beijing power 0.417, Bike 0.117 → STOP.

## Бюджет и compute
OpenAI ~$35.86 осталось (сгорает завтра). Локальный MPS бесплатный. Не запускать тяжёлые
сборки, способные съесть 16GB. Объёмные прогоны — через субагента. Рекомендации по опытам
должны указывать: цена (OpenAI $ / локальный $0), wall-time, какой verdict меняют, P0/P1/P2.