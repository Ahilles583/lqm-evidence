# W3 — premise/red-team критик (D7, D8): публикуемость программы

Дата: 2026-11-28. База: `a59f4ac`. Ребёнок `deleg_23787ccc/task-2` исчерпал лимит
итераций до записи отчёта; находки ниже перенесены родителем из его финального
блока и **доверифицированы родителем** (отмечено `[parent-verified]`). Отчёт
ребёнка не переписывается — это родительская запись его findings.

## D8 — связность программы: limited

**Сильнейший аргумент «не публикуема»:** позитивного ядра нет ни в одной статье.
P1: инверсия metric-dependent, внешняя репликация X7 = INVERSION-NOT-REPLICATED
(Holm-significant 2/6). P2: GO scoped + TRANSFER-NOT-REPLICATED. P3:
P3-INCONCLUSIVE, pooled Δ(wv=0.1)=0.00038, CI [0, 0.00114], positive_families=[].
Скоупы делают claims почти неопровержимыми.

**Steelman защиты:** позитивное ядро — методологическое (verifier-audit protocol,
prereg, honest negative controls; contribution 3 в P1: контроль +0.188 →
−0.007±0.037 после исправления интеграла, bit-exact rerun). Арка «корреляция есть
(scoped) → не переносится → не окупается» связна. Связка заявлена в P1 (P3 ×6,
P2 ×2 упоминаний).

**Контрдоказательство [parent-verified]:** в `paper/latex/p3/main.tex` 0 упоминаний
P1/P2 — shipped P3 изолирован, арка существует только в P1. Severity P1.
Двойная причина: P3 double-blind (ссылки на companion-препринты деанонимизируют),
поэтому связность в P3 возможна только через анонимные формулировки без ссылок.

## D7 — caveats в appendix: limited, атака частично refuted

Ключевые caveats в body: §5 Limitations (p1/main.tex:546–580) содержит 13 items —
Spearman discordance, association≠utility, filesystem-prereg weakness, external
non-replication, device dependence, NO-GO market study, program multiplicity.
Appendix A — audit trail, B — verification details. Риск «reviewer не увидит
caveat» низкий. Severity P2 (объём 24 стр., плотность §5).

**Отдельный finding (P1): внутренние кодовые имена в body P1** — «GLM5.3
final-critic wave», G53 ×6, Astra P1-01, vault `critics/` в appendix: читается как
внутренний отчёт, не статья; для TMLR double-blind это ещё и linkability-риск.

## Анонимность P3: stands (clean), residual limited

Grep `p3/main.tex` [parent-verified]: MPS=0, core_icl=0, parent_p3=0. Остатки:
`g8_verifiers.json` (:64), `src/g8_verifiers.py` (:135), `g8_preds.json` (:168);
seed 20261117 ×3; «fixed 2026-11-17» (:62). `\iclrfinalcopy` закомментирован —
submission mode корректен. Это артефакт-имена и даты, не identity-leak;
linkability при публичном репо — P2 (решается при релизе: имена репо = имена в статье).

**Program-level [parent-verified grep]:** P2 main.tex содержит
`~/lqm-prototype/results/g0v2_split*.json` (:339), «MacBook Air M5 (16 GB)»
(:577, :620), «Russian draft … source of record» (:622). P1: `lqm-evidence` ×2
(:78, :597), Apple-Silicon MPS ×2. Для TMLR double-blind (подтверждено:
jmlr.org/tmlr/editorial-policies.html — «open-reviewing, double-blind process»)
это P1 для P2 и P2 для P1: локальные пути и «Russian source of record» —
деанонимизирующие/лишние для англоязычной submission.

## Тривиальность «predictiveness≠utility»: stands (общая рамка), limited (эмпирика)

Контраргумент: базовый тезис cost-sensitive learning (Elkan 2001 — маркер
[unverified: ребёнок не удержал верифицированную цитату]). Нетривиальная часть —
квантификация: oracle Δcorr +0.065 существует, direct channel ловит ~0;
MDE_80=0.0010 prereg. Как ICBINB case study — уместно; как общий принцип — тривиально.

**P0 (submission readiness) [parent-verified]:** `paper/latex/p3/p3.bib` =
placeholder (67 символов), 0 \cite в p3/main.tex, в markdown 0 ссылок, Related
Work нет. Novelty-claim не отделён от textbook-факта cost-sensitive learning.
Для ICBINB submission нужен минимум Related Work (Elkan 2001; calibration-vs-
decision; forecast-value literature) с верифицированными цитатами.

## Venue-fit

- **TMLR negative results [parent-verified, первоисточник]:**
  jmlr.org/tmlr/acceptance-criteria.html — два критерия: (1) claims supported by
  accurate and convincing evidence; (2) interest to some individuals of the
  audience. Дословно: «it should not be used as a reason to reject work that
  isn't considered "significant" or "impactful" because it isn't achieving a new
  state-of-the-art»; «novelty of the studied method is not a necessary
  criterion». Scope включает «reproducibility studies of previously published
  results or claims». **Вывод: well-supported negative results прямо проходят по
  критериям TMLR.** Отдельная оговорка: «If a paper fully is AI generated with
  little or no human involvement … unlikely to meet this criterion» — LLM-
  disclosure в P1/P2 обязателен и уже присутствует (verified ранее).
- **ICBINB@ICLR 2027:** по planning/ICBINB-workshop-facts.md — double-blind
  включая linked material, non-archival, LLM-disclosure обязателен; P3 = 5 стр.
  соответствует лимиту. Риск LLM-focus mismatch зафиксирован в facts (:30).

## Таблица вердиктов

| Догма/тема | Вердикт | Severity |
|---|---|---|
| D8 связность программы | limited (арка только в P1; P3 изолирован) | P1 |
| D7 caveats в appendix | limited→частично refuted (caveats в body §5) | P2 |
| Внутренние кодовые имена в P1 body | подтверждено | P1 |
| Анонимность P3 tex | stands (clean), linkability residual | P2 |
| Анонимность P2 tex (пути, RU-note) | подтверждено | P1 |
| P3 без Related Work / bib placeholder | подтверждено | P0 (submission) |
| TMLR принимает negative results | verified (первоисточник) | — |
| Тривиальность рамки | stands как общий тезис; вклад = квантификация | P1 |