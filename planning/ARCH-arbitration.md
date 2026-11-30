# ARCH-волна: родительский арбитраж находок Astra6.2

Дата: 2026-11-30. Критики: `gpt-6.2-astra` (явная команда пользователя на OpenAI), 6 ролей,
батч `deleg_d5b6f96b`, 6/6 completed. Отчёты: `review/ARCH-{architecture,statistics,methodology,
experiments,papers,redteam}.md`. Скрипты: `audits/arch_scripts/<role>/`.
Правило:⟪HERMES-CONTEXT-COMPRESSION: 4,402 of 4,602 chars omitted here by Hermes's context compressor. This is NOT part of the original tool call and must never be reproduced in new output — always write full, untruncated content.⟫### P0 — исправлено и верифицировано
1. **Supplementary MANIFEST** (architecture): манифест строился до анонимизации,
   парсер `dict(reversed(...))` путал hash/name. Фикс `tools/build_supplementary.py`:
   `import hashlib`, явный парсинг `{name: hash}`, манифест ПОСЛЕ анонимизации по
   содержимому ZIP. Проверка: распаковка → `shasum -c` exit 0, identity-скан 0,
   `make reproduce` в распакованном архиве PASS. Текущая сборка: 458 entries,
   внутренний MANIFEST verified.
2. **`make verify` «зелёный по умолчанию»** (architecture): recheck без поля `match`
   проходил как успех; C7 weakened не раскрывался. Фикс Makefile: списки
   failed/weakened/unchecked, `sys.exit(1 if failed or unchecked else 0)`,
   weakened печатается как disclosed limitation. Проверка: `make verify` exit 0,
   вывод `recheck WEAKENED (disclosed limitations, not passes): ['C7']`.
   Научный verdict не меняется: C7 — раскрытое ограничение протокола.
### P1 — подтверждено, внесено в статьи
3. **Overlap direction** (statistics F1): 20.4% — только forward (train-suffix →
   eval-prefix); тот же value-match критерий в обе стороны = 97/265 = 36.6%.
   Родительский пересчёт: `audits/parent_arch_overlap_check.{py,json}`
   (265 eval D1; 54 = 20.377%; 97 = 36.604%). Внесено в P1 v0.4.9 §3.1/§5/Appendix B.
   Verdict impact: none — X10 non-overlapping by construction в любом направлении.
4. **Фикс baseline parent_g534** (statistics): ошибочный arm 0.2 → 0.0;
   weak/null Δ +0.0018 → +0.0019. Независимо подтверждено: `arms['0.0']` =
   0.4452160795529683, Δ = +0.0019320381, router λ=0.05 Δ = +0.0145140390.
   Сдвиг +0.000179718 в обоих сравнениях; ни один не пересекает порог 0.02.
5. **P3 overclaim «carried no instance information»** (redteam/methodology):
   отсутствие доказательства ≠ доказательство отсутствия. Заменено на
   «no additional routing gain over the family-prior null was demonstrated»
   (Δ +0.0019 vs learned +0.0004; paired CI нет → indistinguishable не установлено).
6. **P2 TabPFN-3.5 «100M+ [verified: corpus]»** (papers): численный scale claim
   не верифицирован против первоисточника (bib-верификация проверяет запись, не
   заявление). Удалено; оставлено TabPFN v2 10M rows [verified] + явный disclaimer.
7. **P3 Ethics «public benchmark series»** (papers): routing pool P3 — синтетические
   generator tasks (6 семейств), public benchmarks только в companion external
   replication. Формулировка исправлена; ссылка §Limitations → Lessons item 5.
8. **P1 version mismatch** (papers): header v0.4.7 / footer v0.4.8 → унифицировано
   v0.4.9. Ссылки Appendix B уточнены: Table B1 (per-seed), Table B2 (per-tool).
9. **P2 cross-modality absence** (papers): «no direct cross-modality FM papers found»
   scoped к собственному design и survey, не универсальное утверждение об отсутствии.

### Подтверждено, но НЕ меняет verdict (раскрыто как ограничение)
10. **M4 pre-buy leakage** (methodology): `predict_corr→build_rows→v_slots` перебирает
    ВСЕ tools до списания cost; `v_ref_score` читает `rec["preds"][tool]`. Это не утечка
    qy. M4-REDUNDANT — архивный replay, не доказательство redundancy при законной покупке.
    Новый тест требует head только на support+query+core output, открытие одного candidate
    после списания cost, переобучение. НЕ авторизовано (см. очередь опытов).
11. **P2-A pooled row-bootstrap** (methodology): не выдерживает — Tecator 108
    row-seed наблюдений вместо 36 test rows: point −0.41631 остаётся, CI
    [−0.65985,−0.10566] pooled vs [−0.76550,+0.23242] row-clustered. Знак point
    estimate и verdict TRANSFER-NOT-REPLICATED не переписываются; primary CI =
    row-clustered (уже в статье).
12. **Threshold guard дефект** (methodology): код не проверяет p, но max per-seed
    p = 0.00155 / 1.35e−22 → решение не меняется. Раскрыто, не фиксится задним числом.
### Отклонено / не применяется
13. **«Универсальный NO-GO»** (redteam): рамка статьи — диагностика конкретного канала
    (predictiveness ≠ utility), а не универсальный запрет верификаторов. +0.00038 (reward)
    vs +0.01103 (input, post-hoc replay) — разные каналы, не противоречие. NICHE-NO-GO =
    остановка расходов на данный продукт, не научный вывод обо всех верификаторах.
14. **Переписывание знаков/verdict по новым CI** (methodology): запрещено дисциплиной —
    point estimate и pre-registered verdict заморожены; новые CI раскрываются как
    sensitivity, не как замена primary.

## Очередь доп. опытов (ARCH-experiments) — НЕ авторизована
Все локально $0, предрегистрация ДО вычислений. PASS: Δ≥0.010 против каждого контроля +
нижняя граница paired percentile CI >0; 10000 bootstrap, RNG 7103; Bonferroni 0.05/число
сравнений. Retrospective gate, не независимое подтверждение.
- **A. V-as-input после покупки** (P0): купить все tools (24 ед.), выбрать один ответ;
  ridge penalty=1 на X / X+V / X+placebo; V out-of-fold. PASS уточняет P3 только для
  reranking при полном доступе. 10–40 мин.
- **B. Cost-matched shortlist** (P0, начать с него): купить только knn+ridge (2+2);
  X / X+V / placebo / train-best fixed / raw-control. PASS → cost-constrained reranking.
  3–15 мин.
- **C. Two-stage screening с физической маской** (P1): core всем, ridge в 3 задачах/batch;
  скрыть неоплаченные preds. 5–20 мин.
- **D. Contextual bandit** (P1): knn/ridge равный cost; frozen train ridge / online
  disjoint LinUCB / LinUCB без X; 100 порядков RNG 7103…7202. 3–15 мин.
- **E. Перенос при смене состава задач** (P2): только после PASS B (иначе A, иначе C,
  иначе STOP); заморозить веса seed0; G8 seeds 8100–8109. 1–4 ч; стоп если >4 ч.

## Верификация сборки после правок (2026-11-30)
- `build_latex.py all` (submission) + `all --preprint`: exit 0.
- tectonic p1/p2/p3: exit 0; `Empty thebibliography` = 0; Missing character = 0;
  undefined citation/reference = 0.
- Страницы: P1 = 26 (References с стр. 24), P2 = 14 (References стр. 14),
  P3 = 8 (References стр. 7 → тело ≤7 стр., лимит ICBINB ≤8 без refs выдержан).
- CJK = 0, Cyrillic = 0 во всех трёх PDF.
- `make p1_ledger p1_manifest verify_manifest verify`: exit 0; MANIFEST all OK;
  recheck WEAKENED ['C7'] раскрыт.
- Supplementary: 458 entries, внутренний MANIFEST verified, identity 0.
- CJK-аудит 6 отчётов + briefing + wave-plan: 0.

## Статус
P0/P1-фиксы применены и верифицированы. Новые опыты A–E ждут авторизации пользователя.
Q2 STOP в силе; M4 fix/rerun, очереди 3–4, Appliances Energy не авторизованы.
