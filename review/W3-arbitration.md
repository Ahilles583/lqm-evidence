# W3 — родительский арбитраж (2026-11-28)

База проверки: `a59f4ac` + отчёты `deleg_23787ccc` (stat/method/premise).
Все load-bearing числа детей пересчитаны родителем из shipped JSON и
evidence-артефактов детей ДО принятия решений.

## Родительская верификация (выполнена, числа напечатаны)

| Claim ребёнка | Родительский пересчёт | Итог |
|---|---|---|
| D4 cost-matched λ=0.02: Δcorr +0.01734, CI [+0.0034,+0.0319], cost gap −0.07 | из `audits/w3_scripts/method/w3_d4_costmatched.json`: Δ=0.017344824, CI [0.0033578, 0.0319079], cost 2.3189 vs 2.3889 | подтверждено |
| D1 V-as-input probe: Δ=+0.0110, cost ниже | из `w3_d1_vinput_policy.json`: delta_mean=0.011030, corr 0.45625 vs 0.44522, cost 2.0589 vs 2.12 | подтверждено |
| greedy−policy +0.0225, t-CI включает 0 | per-seed [0.015190,0.017523,0.034924] → mean 0.022546, t-CI [−0.0042,+0.0493] | подтверждено |
| D5 knife-edge 2/4→4/4 при 1.15→1.20 | пересчёт из shipped `results/gates/g0v3.json`: thr=1.15 → GO 2/4; thr=1.20 → 4/4; AR irr mean 1.1922 | подтверждено |
| C6 hardcoded, C8 recheck=null | прочитан `src/p1_build_claim_ledger.py:127,:134` — подтверждено | подтверждено |
| C6 counts 4/5, 3/5 | пересчёт per-seed из replication.json: D1 4/5, D2 3/5 | подтверждено |
| P3 tex: 0 упоминаний P1/P2; MPS/core_icl/parent_p3=0 | grep родителем | подтверждено |
| P2 tex: ~/lqm-prototype (:339), MacBook M5 (:577,:620), RU-note (:622) | grep родителем | подтверждено |
| TMLR policy | первоисточник jmlr.org/tmlr/acceptance-criteria.html: interest-критерий, novelty не требуется, reproducibility studies в scope | verified |

## Решения по находкам

### ACCEPT (применить сейчас)
1. **M5.1/M5.2 (P1, ledger)** — C8 final verdict теперь независимо пересчитывается
   по правилам протокола; C6 counts вычисляются из per-seed (было hardcoded).
   ПРИМЕНЕНО: `src/p1_build_claim_ledger.py`, ledger пересобран — 12/13 claims с
   match=true (C7 — weakened by design). Проверено родителем.
2. **S3 (P1, D5 knife-edge)** — раскрыть в P2: GO 4/4 при 1.2, но 2/4 при 1.15;
   AR irr mean 1.1922 в 0.008 от порога; 3/4 t-CI содержат порог. Порог
   предрегистрирован (mtime-порядок подтверждён stat-критиком) — verdict не
   меняется, добавляется sensitivity-абзац.
3. **S4 (P1, P3 greedy)** — «exceeds by +0.023» → добавить seed-level t-CI
   [−0.004,+0.049] (включает 0); claim о превосходстве greedy ослабить до
   point-estimate. Тренерский недетерминизм ~0.002 раскрыть.
4. **M4 (P1, informational redundancy)** — cost-matched контрфакт существует
   (probe): Δ=+0.0173 CI excl. 0 при cost gap −0.07 → сильная форма
   «instance-информация избыточна» REFUTED; экономическая (scoring cost 24)
   stands. В P3 добавить: «a cost-matched informational test is positive
   (+0.017, CI [+0.003,+0.032]); what fails is the economics of obtaining the
   instance signal (scoring cost 24 vs 2.12)».
5. **M2 (P1, D1 confound + falsifiable positive)** — раскрыть confound
   `seed+int(wv*1000)`; добавить V-as-input probe как scoped positive:
   Δ=+0.011 при меньшей стоимости → «нулевая utility» не доказана в общем виде;
   claim остаётся про trained prior-only policy.
6. **Premise P0 (P3 bib/Related Work)** — добавить минимальный Related Work с
   верифицированными цитатами (Elkan 2001 cost-sensitive; forecast-value/
   calibration-vs-decision). Отделить textbook-тезис от квантификации.
7. **Premise P1 (P2 anonymity)** — убрать `~/lqm-prototype` путь, «MacBook Air
   M5» → «a single consumer laptop (16 GB)», убрать RU-source-of-record note из
   EN submission (внутренняя деталь).
8. **Premise P1 (P1 кодовые имена)** — «GLM5.3 final-critic wave», G53, Astra →
   нейтральные описания («a final multi-model critic wave», «critic finding»)
   в EN submission;внутренние аудитные имена остаются в repo/audit trail.
9. **S2 (P1, D3 estimand)** — primary CI в headline-таблицах P1 → pooled
   asset-cluster [−0.362,−0.250] (уже используется в тексте); mean-of-bounds
   [−0.432,−0.188] пометить как secondary seed-sensitivity interval. Проверить
   какие таблицы ещё несут A как primary.
10. **D8 (P1, связность)** — в P3 добавить анонимную фразу о program arc без
    ссылок на companion papers («part of a preregistered audit program on
    verifier correlation, transfer, and routing utility»).

### MODIFY / частично
- **D2** — stands (6/6 знак стабилен на floors {0,−0.5,−2}); добавить одно
  предложение о threshold-sensitivity в P1 §3.6 (уже частично есть — проверить).
- **D6 волна-монокультура** — принять как факт: W2/W3 на qwen4-max; защита —
  детерминированный parent-recompute (выполнен выше), не «multi-model».
  В P1 §7 disclosure уже описывает процесс — уточнить, что критики W3 были
  single-model.
- **D7** — атака частично refuted (caveats в body); объём P1 24 стр. — TMLR без
  лимита, оставляем; density §5 — editorial, не блокер.

### REJECT
- Нет находок, требующих отката научных выводов: все verdict-коды
  (P1-CLAIM-HOLDS, GO scoped, TRANSFER-NOT-REPLICATED, P3-INCONCLUSIVE,
  INVERSION-NOT-REPLICATED) подтверждены независимым пересчётом и остаются.

## Не применяем сейчас (осознанно)
- M4/M2 probes — это НОВЫЕ эксперименты детей (V-as-input policy, cost-matched
  argmax). Их числа верифицированы из evidence-JSON, но это не shipped pipeline.
  Решение: цитировать как **exploratory post-hoc probes** (audits/w3_scripts/),
  явно маркировать non-preregistered; в claim ledger не включать как
  pre-registered claims. Полная репликация probes через shipped pipeline —
  отдельная авторизация пользователя (бюджет $0, локально, но это новые
  experiments после STOP — не запускать без команды).
- Cron на 29.11 (ICLR workshop notification) — ждёт ответа пользователя.
## Итог применения (2026-11-28, коммиты 2ac5012 + 30d3910)
- Все ACCEPT-пункты применены в EN/RU черновиках, ledger, фигурах и captions.
- P3: Related Work (Elkan 2001 pp. 973–977 verified ijcai.org; FrugalGPT
  arXiv:2305.05176 verified) вынесен в конец; тело ≤5 стр. (Related Work на 5-й).
- Elkan pages: ребёнок заявил 973–978; первоисточник ijcai.org/Proceedings/01 →
  973–977 (исправлено, M6).
- Визуальная верификация 15/15 (review/W2-visual-verification.md): fig6 и p2_f1
  исправлены (наложения), fig3 pooled CI, fig5/fig7 captions исправлены.
- PDF: p1 24 / p2 13 / p3 5 стр.; errors=0, Overfull=0; CJK=0 везде.
- make reproduce PASS; MANIFEST 499 all OK; vault publications+critics synced.
