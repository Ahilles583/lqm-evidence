# W2 — Methodology fresh-eyes review (claim-boundary prose only)

Дата: 2026-11-28. Ревьюер: W2 (subagent, fresh eyes).
Scope: P1-draft.md v0.4.6, P2-draft-en.md v0.4.4, P3-icbinb-en.md v0.4.4. Только границы клеймов и causal-language; сплошная numeric-верификация НЕ проводилась (по задаче). `planning/ASTRA-arbitration.md` принят как settled, verdict codes не оспариваются.

Проверено численно ровно 5 клеймов, которые реально флагуются ниже:
1. P3 «≈86%»: 0.802/0.928 = 0.8642 — арифметика верна (`audits/x3_scripts/x3_family_prior.json`: r_within_V 0.92798, r_within_Vprior 0.80229).
2. P3 «roughly 50× below δ»: 0.02/0.0004 = 50 — верно.
3. P3 family-prior greedy: corr 0.44715 при **cost 3.2222** vs trained wv=0 cost 2.12 (`audits/x3_scripts/x3_probes.json::aggregate.baselines.family_prior`) — стоимость в драфте не раскрыта (finding C3-смежный, вошёл в L3).
4. P2-A ridge действительно fit на train split (`src/p2a_openml.py::ridge_relmse` использует `d["tr"]`) — текст P2 §4.5 корректен, противоречия нет.
5. P3 greedy_V 0.46835 / prior 0.44715 / trained 0.44522 (`x3_family_prior.json`, `p3_results.json`) — цифры +0.023/+0.002 в драфте воспроизводятся.

Итог: 11 findings (5 over-claim, 3 cross-paper consistency, 3 missing limitations). P0 нет — после шести волн критиков фатальных claim-evidence разрывов не осталось; всё ниже — точечные прозаические правки.

---

## 1. Top-5 over-claim / causal-language рисков

### O1 [P1] «ranks outputs … inverting the intended selection» — rank/selection-язык вопреки собственному §5 item 12
**Файл:** `paper/P1-draft.md:124`
> "The verifier thus ranks outputs by *plausibility of failure*, inverting the intended selection."

Проблема: титул и abstract уже сужены до Pearson-корреляции, а §5 item 12 прямо говорит, что rank-ordering клейма нет (D1 seed 0 Spearman +0.051). Эта фраза — остаточный selection/rank-клейм в самом читаемом месте (Interpretation §3.2). То же касается «consensus is highest exactly where the shared bias is largest» — причинное утверждение о механизме, не измеренное напрямую.
**Rewrite:** "The verifier's scores are thus consistent with rewarding plausible-looking failures under the clipped Pearson metric. We do not claim rank-order inversion (on D1 seed 0 Spearman is +0.051, §5 item 12) and we do not measure the loss of a selection policy."

### O2 [P1] Причинная «flooring → inversion» история, опровергнутая собственным §3.6
**Файл:** `paper/P1-draft.md:99` (и та же генерализация на :15)
> "More failures mean more opportunities for agreement to reward common failure modes — and, as §3.5 shows, more mass at the correctness floor, which is where the clipped metric creates the inversion."

Проблема: (а) «more failures → more opportunities» — причинное объяснение по двум доменам, прямо контрпримеризованное Monash (77–94% floored, r положительный на 4/6); (б) «where the clipped metric creates the inversion» противоречит §3.5 refinement (non-floored anti-correlation −0.499/−0.494 — эффект within-regime, не floor-driven на D1/D2). На :15 «A verifier built on agreement then rewards the confidently wrong» подано как общий закон класса, а не как наблюдение в конкретном пуле.
**Rewrite (:99):** "The higher failed-output share coincides with more mass at the correctness floor. Floored mass alone does not determine the sign: Monash datasets with 77–94% floored outputs correlate positively (§3.6), and on D1/D2 the anti-correlation persists within the non-floored regime (§3.5)."
**Rewrite (:15):** "A verifier built on agreement can then reward confidently wrong outputs — a failure mode we observe in our pool, not a universal property of the class."

### O3 [P1] «the model does not extrapolate to fundamentally different (nonlinear) dynamics»
**Файл:** `paper/P2-draft-en.md:94`
> "NL is a 'far' family outside the training span … the model does not extrapolate to fundamentally different (nonlinear) dynamics."

Проблема: собственный §3.7 item 2 и §6.4 показывают, что NL-провал конфаундирован absorbing-state DGP (~45% таргетов на clip −5) и отсутствием нормализации (RevIN даёт 3.1–27.6× улучшение), и прямо пишут «"fundamental limit" is too strong». Финальная фраза интерпретации — capacity-клейм, который дизайн не поддерживает; «near/far» distance-story — post-hoc гипотеза на трёх семьях (§6.2 сам это признаёт).
**Rewrite:** "On this pool the NL configuration fails even with 16 support examples. Because ~45% of NL targets sit on an absorbing clip and input normalization removes most of the gap (§3.7 item 2), a general inability to extrapolate to nonlinear dynamics is not established; 'nearness' of SW/AR is a hypothesis over exactly three chosen families (§6 item 2)."

### O4 [P2] «the signal is within-task and real» — within-task ≠ instance-level
**Файл:** `paper/P3-icbinb-en.md:13`
> "an independent covariance decomposition attributes only 14.4% of Cov(V, C) to between-task variation — the signal is within-task and real, yet it does not convert."

Проблема: between/within-декомпозиция не отделяет family-profile от instance-информации; собственный Reason for Failure показывает, что константный family×tool профиль воспроизводит 0.802 из 0.928 within-task r (проверено: 86.4%). В Problem-секции «real» читается как «instance-level signal exists», что подрывает главный тезис статьи при беглом чтении. Оговорка есть только ниже — нужен локальный qualifier.
**Rewrite:** "…the signal is within-task rather than difficulty-driven — though most of that within-task correlation is reproduced by a constant family×tool profile (see Reason for Failure), so 'within-task' does not imply instance-specific information — and it does not convert in the tested channels."

### O5 [P2] «economically the channel loses to the cost-only policy at every λ»
**Файл:** `paper/P3-icbinb-en.md:56`
> "Higher quality at much higher total cost; economically the channel loses to the cost-only policy at every λ."

Проблема: статья корректно отказывает V-router'у в Pareto dominance, но затем сама делает экономический вывод в обратную сторону без зарегистрированного exchange rate correctness↔cost. Строго доминируем только λ=0.2 (corr 0.4075 < 0.4452 при cost 24); на λ=0.02/0.05/0.1 качество выше и стоимость выше — «loses» здесь 가치 judgment, не следствие данных. δ=0.02 регистрировался для trained-policy канала, не как цена корректности.
**Rewrite:** "At every scanned λ the channel either loses on quality outright (λ = 0.2) or buys a sub-δ point-estimate gain (< +0.02 correctness) for ~11× total solver cost. Whether that trade is worthwhile depends on an application-specific price of correctness, which we did not pre-register; we claim no Pareto dominance in either direction."

---

## 2. Top-3 cross-paper consistency рисков

### C1 [P1] P1 пересказывает P2 сильнее, чем P2 сам себя клеймит
**Файл:** `paper/P1-draft.md:266`
> "the universal-transfer dogma was rejected (G0v3: SW/AR transfer works, NL/tabular does not — companion paper P2)."

Проблема: P2 v0.4.4 после Astra-волны клеймит только tolerance-cutoff pass против **in-sample** specialist (3/4 GO-ячеек с порогом внутри t-CI; нет преимущества над AR(2); sign flip объясняется сменой критерия, не фиксами), а tabular формально **INCONCLUSIVE**, не «does not». «Transfer works» в P1 — ровно та формулировка, от которой P2 три версии отходил. Рецензент трио увидит противоречие.
**Rewrite:** "(G0v3: SW/AR pass a ≤1.2× tolerance cutoff against an in-sample specialist on ts/irr — no advantage over an AR(2) baseline; NL fails; tabular formally INCONCLUSIVE — companion paper P2)."

### C2 [P1] G8 pooled-статистика используется как evidence в P1 без её же family-декомпозиции из P1 §3.5 и P3
**Файл:** `paper/P1-draft.md:9` (abstract), :17, :81 (Table 1)
> "On synthetic numerical tasks the correlation between such a verifier and correctness is r = −0.158 (3/3 seeds)."

Проблема: один и тот же 3-seed G8 пул обслуживает три клейма в двух статьях (P1: inversion evidence + learnability +0.908; P3: предиктивность +0.908). При этом (а) собственная таблица P1 §3.5 показывает mixed family signs (SCM +0.309, NL +0.108, SW +0.141) — «3/3 seeds negative» это pooled-артефакт композиции семей; (б) P3 показывает, что within-task сигнал того же верификатора на 86% (ratio of correlations) воспроизводится константным family-профилем. P1 нигде не раскрывает, что его synthetic evidence row и learnability-контроль опираются на пул, чья pooled-корреляция family-composition-driven. Это риск double-counting: один пул читается как несколько независимых подтверждений.
**Rewrite (abstract):** "On synthetic numerical tasks the pooled correlation is r = −0.158 (3/3 seeds; family-level signs are mixed — 3/6 families positive, §3.5 — and the same pool's verifier signal is largely family-profile-level in the companion analysis P3)."
Плюс сноска к Table 1: G8 row — тот же пул, что в P3; не независимое свидетельство.

### C3 [P2] Abstract P1 «establishing learnability» без cross-reference на P3 и без disclosure shortcut'а
**Файл:** `paper/P1-draft.md:9`
> "A learned verifier is positive on both domains (+0.589 / +0.943), establishing learnability."

Проблема (проверено: в abstract P1 нет ни одного упоминания routing/utility/P3): читатель P1 отдельно получает «learnability established» как deployable positive result — ровно то допущение, которое P3 («predictiveness ≠ utility in the tested conversion channels») опровергает на том же классе верификаторов. Квалификаторы существуют, но только глубоко в §5 items 6–7 (tool-identity shortcut; association ≠ utility). Cross-paper картина без указателя в abstract выглядит как противоречие: P1 рекламирует то, что P3 объявляет неконвертируемым.
**Rewrite:** "A learned verifier is positive on both domains (+0.589 / +0.943), establishing in-domain learnability of the score–accuracy association (with a disclosed tool-identity shortcut, §5 item 6); whether this predictiveness converts into routing utility is tested in companion paper P3 and not found in the tested channels."

---

## 3. Top-3 missing limitations, которые флагует рецензент

### L1 [P2] D1 data collection не воспроизводима третьей стороной; «independent» = независимый код, не независимые исследователи
**Файл:** `paper/P1-draft.md:278` ("make p1_collect … needs screener DB path via env"), §3.4, §3.1
Проблема: все «independent recomputations» — тот же orchestrating researcher / parent agent, та же машина, те же shipped predictions. Сырые candles D1 живут в приватной live-БД; публичный `make reproduce` покрывает metrics-on-shipped-preds, но не eligibility/окна/панель 53 активов. Дрейф live-БД уже один раз изменил аудиторскую оценку (27.1% → 20.4%, §3.1) — это доказанный failure mode, а не гипотеза. Ни один limitation item не говорит прямо: сбор D1 нельзя перепроверить из публичных артефактов.
**Добавить (P1 §5, новый item):** "D1 data collection is not publicly reproducible: the 53-asset panel, eligibility filtering and window draws depend on a private live screener DB whose state drifts (this already changed one audit estimate, §3.1). Third parties can recompute every metric from the shipped predictions but cannot re-derive the collection step; a frozen raw-candle snapshot should accompany the release. All 'independent' rechecks are independent implementations by the same team on the same artifacts — no external replication of the collection or measurement pipeline exists."

### L2 [P2] Нет program-level inventory анализов и multiplicity за пределами X7
**Файл:** `paper/P1-draft.md:267` (G53-4/G53-6 failed on quota), §3.5 post-hoc таблица (15 configs), X8 (18 cells), λ-scan P3
Проблема: Holm применён внутри шести X7-тестов; программа же содержит десятки post-hoc анализов (sensitivity, декомпозиции, X2/X8/X10, M1/M4, λ-scan, ties-check) без общего реестра «что запускалось и что не вошло». Post-hoc маркировка есть, но рецензент спросит про garden of forking paths на уровне программы и про знаменатель: сколько анализов умерло до шиппинга? Два запланированных critic-прогона (G53-4, G53-6) не состоялись из-за quota — покрытие аудита неполно, это в §6, но не в limitations.
**Добавить (P1 §5):** "Multiplicity is controlled only within the six pre-registered X7 tests (Holm). Across the program, post-hoc analyses are labeled but not jointly corrected, and no complete analysis inventory (including abandoned runs) is shipped; two planned adversarial reviews (G53-4, G53-6) failed on provider quota and their scope remains only partially covered. Selective reporting at the program level cannot be excluded from the artifacts alone."

### L3 [P2] Cost-модель P3 — номинальные константы, sequential-sum; экономический вывод чувствителен к ней, но sensitivity нет
**Файл:** `paper/P3-icbinb-en.md:15` ("tool costs are fixed values matching latency order … 8 ms"), :56 (24 vs 2.12); смежное: family-prior baseline cost 3.22 не раскрыт
Проблема: весь экономический аргумент («total solver cost 24 vs 2.12») — арифметика по выдуманному вектору стоимостей, который (а) не измерен на реальном железе, (б) предполагает последовательное исполнение и суммирование cost, тогда как параллельный скоринг меняет wall-clock экономику, (в) ни разу не варьировался в sensitivity. Дополнительно: «strongest verifier-free baseline» family-prior greedy (0.4471) имеет cost **3.22** > 2.12 trained policy (проверено по `x3_probes.json`) — в драфте цитируется только его corr; полный cost-accounting применяется к V-router'у, но не к baseline'у, с которым сравнивают. Это асимметрия в духе собственного Lesson 2 («output availability → full price → gain»).
**Добавить (P3 Lessons/limitations):** "Tool costs are nominal constants matching latency order, not measured latencies; the total-cost comparison assumes sequential execution and summed cost, and was not varied. Parallel candidate scoring changes wall-clock economics. The family-prior greedy baseline itself costs 3.22 (vs 2.12 for the trained cost-only policy) — its mean-correctness closeness is not cost-matched either; full-price accounting must be applied to every comparator, not only to the V-router."

---

## Сводка severity

| # | Severity | Файл:строка | Тип |
|---|---|---|---|
| O1 | P1 | P1-draft.md:124 | rank/selection-язык вопреки §5.12 |
| O2 | P1 | P1-draft.md:99, :15 | causal flooring-story vs §3.6 |
| O3 | P1 | P2-draft-en.md:94 | capacity-клейм vs RevIN-конфаунд |
| O4 | P2 | P3-icbinb-en.md:13 | within-task ≠ instance-level |
| O5 | P2 | P3-icbinb-en.md:56 | экономический вывод без exchange rate |
| C1 | P1 | P1-draft.md:266 | P1 overstates P2 |
| C2 | P1 | P1-draft.md:9, :17, :81 | G8 double-counting / family-composition |
| C3 | P2 | P1-draft.md:9 | learnability без P3-указателя |
| L1 | P2 | P1 §5 (new) | collection невоспроизводима; «independent» scope |
| L2 | P2 | P1 §5 (new) | program-level multiplicity/inventory |
| L3 | P2 | P3:15, :56 (new limitation) | номинальная cost-модель; prior cost 3.22 скрыт |

P0 — нет. Все правки — прозаические, verdict codes и числа не меняются. Файлы репозитория, кроме этого отчёта, не модифицированы.
