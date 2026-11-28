# W2 red-team — hostile Reviewer 2 по framing и claims (P1/P2/P3)

Дата: 2026-11-28. Волна: W2 (`review/W2-wave-plan.md`, строка w2-redteam). Режим: только чтение + этот отчёт; статьи/данные/конфиги не менялись. Арбитраж `planning/ASTRA-arbitration.md` принят как закрытый — ни одна атака ниже не требует его пересмотра.

**Метод.** Прочитаны полностью: `paper/P1-draft.md` (298 строк), `paper/P2-draft-en.md` (285), `paper/P3-icbinb-en.md` (88), `paper/latex/{p1,p2,p3}/main.tex` и `*_body_pre.md`, `planning/ICBINB-workshop-facts.md`, `review/W2-wave-plan.md`. Числа сверены с shipped JSON программно (не по тексту): `results/p1/replication.json`, `results/p3/{p3_results,diagnostic_within_task,parent_cov_decomposition}.json`, `audits/x3_scripts/x3_family_prior.json`, `results/gates/g8_verifiers.json`, наличие `results/gates/g0v3*.json`, `results/p2a/p2a_results.json`, `audits/x2_scripts/*`. Double-blind P3 проверен regex-сканом по md и tex (term-лист: deleg_/astra/sol6/parent/lqm/core_icl/MPS/macbook/russian/v0.4/sergei/vault/prototype/G8/20261117/critic/wave и др.).

**Severity:** P0 = desk-reject / невоспроизводимость центральной claims / нарушение double-blind; P1 = major revision, атака убивает вклад или venue-fit; P2 = локальный дефект, правится текстом. Все file:line — 1-индексные, проверены. Self-report: P0/P1 требуют parent-перепроверки перед применением (правило волны).

---

## 1. P1 — `paper/P1-draft.md` (TMLR)

### P1-A1 (P0). «Independent verification» — это второй LLM-агент того же пайплайна; pre-registration не доказуема; TMLR-версия вообще не раскрывает LLM-участие
- **Цитаты.**
  - `paper/P1-draft.md:153`: «Headline numbers were recomputed by the orchestrating researcher from raw predictions … with an **independent implementation** … bit-for-bit match».
  - `paper/P1-draft.md:265`: «X-wave adversarial pre-review (2026-11-18, six independent agents on two model families; full reports in the research vault…)».
  - `paper/P1-draft.md:267`: «GLM5.3 final-critic wave … G53-4 … and G53-6 … failed on provider quota (HTTP 429)».
  - `paper/P1-draft.md:298` (Status footer): «Astra full-review wave (`deleg_e338ad8d`, 6 critics on gpt-6.2-astra)».
  - `paper/P1-draft.md:58`: «Strict before-data ordering is therefore **not provable from mtimes at all** … A hash-anchored external timestamp (e.g. OSF) remains required».
- **Атака.** Рецензент TMLR увидит связку: (а) «независимые перепроверки» выполнены parent/child-агентами одной оркестрации (терминология «parent», «orchestrating researcher», model-named waves прямо в тексте); (б) порядок protocol-before-data не доказуем даже по собственному признанию авторов; (в) весь цикл ревью/арбитража делали LLM (gpt-6.2-astra, GLM5.3, Sol6.2), но в P1/P2 **нет LLM-usage disclosure** (он есть только в P3, `paper/P3-icbinb-en.md:80`). Вопрос рецензента: «Это оригинальное исследование человека или артефакт LLM-конвейера, который сам себя проверил? Почему disclosure обязателен для воркшопа, но отсутствует в журнальной версии?» Это бьёт по доверию ко всем bit-for-bit claims сразу и по research-integrity expectations TMLR.
- **Митигация (без экспериментов).** (1) Добавить в P1/P2 раздел «LLM usage» по образцу P3:80 (роль LLM: ревью/арбитраж/перевод; данные, метрики, вердикты — детерминированные скрипты). (2) Переименовать «independent implementation» → «second implementation executed by a separate automated reviewer process; independence is implementation-level, not institutional» и явно сказать, что оба recheck-а запущены одной оркестрацией; человеческая верификация — только та, что реально была. (3) До сабмита: OSF-регистрация с hash-anchored timestamp текущего protocol + git-history export как приложение; в тексте заменить «pre-registered» на «protocol-frozen (git-anchored); external timestamp added at submission» там, где порядок не доказуем. Всё это — текст + публикация артефактов, новых прогонов не требует.

### P1-A2 (P1). Abstract обещает «a common class in verifier-guided selection», а аудирован один самодельный скор; внешняя репликация провалилась; Spearman на headline-домене положительный
- **Цитаты.**
  - `paper/P1-draft.md:9`: «The affected verifiers — built from output boundedness and inter-tool agreement — are a common class in verifier-guided selection for *numerical* solvers».
  - `paper/P1-draft.md:9`: «A **pre-registered external replication on six Monash forecasting datasets does not replicate the inversion**».
  - `paper/P1-draft.md:258` (§5.12): «On D1 seed 0 the pooled Pearson is −0.194 while Spearman on the same rows is +0.051».
  - Подтверждено в JSON: `results/p1/replication.json` → `results.D1.per_seed.seed0.V_old_real`: `r = −0.19352`, `rho = +0.05087`.
- **Атака.** «Common class» ничем не подкреплён: в related work (`paper/P1-draft.md:223–243`) нет ни одной задеплоенной системы, использующей boundedness+agreement скор; V_old_real — конструкция авторов (`src/p1_run_replication.py:21–27`). Значит, негативный результат — про strawman, а не про практику. Дальше: единственный внешний тест (X7) дал 4/6显著 positive (в EN-тексте: significantly positive), т.е. заявленный эффект не переносится; и на реальном домене ранговая корреляция положительна — «инверсия» существует только как Pearson под клиппингом, который сами авторы называют метрическим артефактом (§3.5). Рецензент: «Что именно осталось от вклада? Отрицательная корреляция самодельного скора с самодельной метрикой на двух доменах, не реплицируемая вовне и исчезающая при смене статистики».
- **Митигация.** (1) Убрать «common class» или заменить на «a natural label-free construction of the kind a practitioner would deploy when labels are unavailable (we know of no published system using exactly this score; the claim is about the construction pattern, not a measured deployment)». (2) Вынести в abstract явную иерархию: headline = audit-протокол + metric/scale-dependence diagnosis; inversion = scoped demonstration. (3) Spearman-дискорданс поднять из §5.12 в abstract одной фразой («the inversion is a Pearson statement; rank correlation on D1 seed 0 is +0.051») — сейчас это спрятано вlimitations, и рецензент найдёт это сам и назовёт over-claim. (4) В §4 добавить абзац о forecast combination / ensemble disagreement / algorithm selection ( Rice 1976; классическая литература по combining forecasts) с честным «not systematically surveyed» — сейчас §4.6 сам признаёт этот пробел, но рецензент спросит, почему аудит «agreement» не позиционирован относительно 40 лет литературы о том, что ансамблевое согласие ≠ точность.

### P1-A3 (P1). «Learnability» (+0.589/+0.943) — положительный контроль с tool-identity shortcut и in-domain-only; verdict gate потребляет именно его
- **Цитаты.**
  - `paper/P1-draft.md:252` (§5.6): «the AR(3)/ridge reference prediction used in features `sr`/`|pred−ref|` **equals one of the pool tools' outputs exactly** … making those features partial tool-identity flags».
  - `paper/P1-draft.md:256` (§5.10): «`p1_holds = any(d['V_learn_mean_r'] > 0.2 …)` … the end-to-end verdict is device-sensitive at the margin».
  - `paper/P1-draft.md:82–83`: V_learn +0.589 / +0.943.
- **Атака.** Финальный вердикт P1-CLAIM-HOLDS держится на disjunct «learnability», а learnability-арм (а) содержит детерминированный tool-identity канал, (б) обучен и оценён in-domain, (в) device-dependent (MPS float32). Рецензент: «Ваш «положительный контроль» — это MLP, который угадывает, какой инструмент породил предсказание, и вы используете его как доказательство learnability верификации. Уберите shortcut и сделайте cross-domain — что останется?» AblationImpact ≈ −0.006 заявлен, но он сделан на том же in-domain сплите; per-domain transfer V_learn не тестировался (X7 V_learn — другая архитектура/фичи, +0.153…+0.591, слабее).
- **Митигация.** (1) В abstract и Contribution-списке понизить learnability до «a positive in-domain control with a disclosed tool-identity shortcut; not evidence that verification is learnable across domains». (2) Явно сказать, что verdict gate >0.2 — это engineering-порог, а не научная claim, и что научный вклад не зависит от него. (3) В §5.6 добавить: «A verifier-free, reference-free, cross-domain V_learn is the clean follow-up; until then learnability is in-domain only». Эксперимент не нужен — нужна честная иерархия claims.

### P1-A4 (P1). D1 невоспроизводим внешним рецензентом: live screener DB, дрейфующие candles, «53 assets» без снапшота
- **Цитаты.**
  - `paper/P1-draft.md:33`: «Daily closes from a live crypto screener database (read-only) … Result: **53 assets**».
  - `paper/P1-draft.md:278`: «make p1_collect … needs screener DB path via env».
  - `paper/P1-draft.md:103`: «the shipped predictions … drifted live candles» (overlap-аудит на drifted data дал 27.1% вместо 20.4%).
- **Атака.** TMLR требует reproducibility. `make reproduce` пересчитывает метрики из shipped preds — это хорошо; но **данные D1** внешний человек получить не может (приватная live-БД), а повторный сбор даст другие 53/58 assets и другие окна. Рецензент: «Ваш headline-домен — это снапшот неизвестной приватной базы; я не могу ни проверить eligibility, ни повторить сбор. X10 (18 eval assets) — ещё меньше». Это не фатально при shipped preds, но это P1-риск для «original research with reproducible evidence».
- **Митигация.** (1) Выложить анонимный снапшот D1 (53 assets × окна × closes) как parquet/csv с SHA-256 в release-артефакт; eligibility-скрипт + список assets зафиксировать. (2) В §7 явно: «D1 raw candles snapshot shipped; live DB not required for reproduction; re-collection from live data will differ (drift disclosed)». (3) Monash (X7) уже public — подчеркнуть, что external-домен полностью воспроизводим, и это компенсирует приватность D1. Без новых прогонов.

### P1-A5 (P2). Внутренний жаргон и version-trail в submission-тексте; «vault»-ссылки на недоступные отчёты
- **Цитаты.**
  - `paper/P1-draft.md:3`: «Draft v0.4.6 … Astra full-review wave `deleg_e338ad8d` … parent-verified arbitration».
  - `paper/P1-draft.md:262`: «Full audits shipped in `audits/`: E-wave review verdict (E06), K03/K05 critic attacks, G0-gates results».
  - `paper/P1-draft.md:265`: «full reports in the research vault».
  - `paper/latex/p1/main.tex:74`: «Evidence repository: `lqm-evidence`» (repo name в TMLR-версии).
- **Атака.** Рецензент не знает, что такое G8/X7/X10/E06/K03/G53-1/deleg_e338ad8d/parent/vault. Текст читается как внутренний changelog, а не статья; «vault» — недоступный внешний ресурс. Это сигнал «не готово к сабмиту» и размывает вклад. Для TMLR double-blind не обязателен, но repo-name + model-named waves всё равно fingerprint-ят стек.
- **Митигация.** (1) Убрать version-trail и delegation-ID из тела; оставить один короткий «Revision history» в appendix. (2) Заменить жаргон на описательные имена («synthetic pilot», «external replication», «scale sweep», «non-overlap rebuild») с таблицей соответствия внутренним кодам в appendix. (3) «vault» → «supplementary material (shipped)» или выложить отчёты. (4) Repo-name в TMLR-версии допустим, но лучше «anonymous artifact at submission; de-anonymized at acceptance». Чисто редакторская правка.

---

## 2. P2 — `paper/P2-draft-en.md` (TMLR)

### P2-A1 (P0). Центральная claim «criterion, not fixes» опирается на raw G0v2 файлы, которых НЕТ в evidence-репозитории
- **Цитаты.**
  - `paper/P2-draft-en.md:4`: «raw G0v2 files `~/lqm-prototype/results/g0v2_split*.json`».
  - `paper/P2-draft-en.md:151` (§3.6): «The X2 audit located the raw G0v2 results (`~/lqm-prototype/results/g0v2_split*.json`; the parent re-derived them independently)».
  - `paper/latex/p2/main.tex:334`: тот же путь `~/lqm-prototype/results/g0v2_split*.json` в submission-PDF.
  - **Проверено программно:** в `/Users/sergeiklishin/lqm-evidence` нет ни одного файла `*g0v2*` (glob по всему дереву = 0); строка `g0v2` встречается только в 8 текстовых файлах (drafts, protocols, audits-заметки), но не в `results/`.
- **Атака.** §3.6 — это **главный методологический вклад** P2 («the verdict criterion itself can flip the sign»). Он держится на таблице per-seed G0v2 ratios (1.03–1.21), которые «parent re-derived». Но raw-артефакты лежат в `~/lqm-prototype` — приватный путь вне репозитория. Рецензент TMLR: «Я не могу воспроизвести вашу центральную claim: данные, на которых она основана, не shipped. `make reproduce` проверяет G0v3, но не G0v2-таблицу §3.6». Это невоспроизводимость ядра статьи → P0.
- **Митигация.** (1) Скопировать `g0v2_split*.json` в `results/gates/` (или `results/g0v2/`) с SHA-256 в MANIFEST; добавить `make p2_g0v2_check`, который пересчитывает таблицу §3.6 из этих файлов. (2) Заменить `~/lqm-prototype/...` на repo-relative путь во всех трёх местах (md:4, md:151, tex:334). (3) Если raw G0v2 утрачен — честно downgrade §3.6 до «reconstructed from audit notes; raw not shipped; claim weakened» и вынести это в Limitations. Без этого P2 не должен сабмититься.

### P2-A2 (P1). «GO (scoped)» — это tolerance-pass против in-sample specialist, без преимущества над AR(2) и без conditioning-эффекта; abstract продаёт transfer
- **Цитаты.**
  - `paper/P2-draft-en.md:8`: «G0v3 gives **GO (scoped)** in the tolerance sense for held-out families SW and AR … joint_eq <= 1.2 x specialist».
  - `paper/P2-draft-en.md:90`: «joint_eq is worse than the specialist in all 4 GO cells (5.6-19.2%) … conditioning gives no measurable benefit there (cf/eq ~ 1)».
  - `paper/P2-draft-en.md:164` (§3.7.1): «eq/AR(2) = 0.97-1.16 … no superiority over a two-parameter autoregression is demonstrated».
  - `paper/P2-draft-en.md:90`: «For 3 of the 4 GO cells the 1.2 threshold lies inside the t-CI».
- **Атака.** Рецензент: «Ваш «GO» означает «не хуже in-sample specialist более чем в 1.2 раза», при этом (а) specialist обучен на тех же 400 примерах, (б) joint хуже specialist во всех GO-клетках, (в) двухпараметрический AR(2) не побеждён, (г) conditioning-абляция даёт ~1, т.е. заявленный «conditioned transfer» не обусловлен conditioning, (д) порог 1.2 внутри CI в 3/4 клеток. Это не transfer-результат, это «toy-модель не катастрофически плоха на линейных семьях». Abstract с «GO (scoped)» и «transfer can live in the weights» over-promises.»
- **Митигация.** (1) Переписать abstract: убрать «GO» как headline; headline = «criterion-change reclassification + honest-baseline audit + external LODO non-replication». (2) Ввести термин «tolerance pass (in-sample comparator, no AR(2) superiority, conditioning not implicated)» вместо «GO (scoped)» в каждом месте, где сейчас GO. (3) Явно в abstract: «conditioning ablation cf/eq ≈ 1 — the observed tolerance pass is associated with multi-family pretraining, not with the family token». (4) Title уже narrowed («A change of decision criterion reclassifies…») — хорошо, но abstract всё ещё начинается с FM-transfer framing; переставить так, чтобы criterion-confounder был первым предложением.

### P2-A3 (P1). P2-A «TRANSFER-NOT-REPLICATED» — confounded design: target-trained ridge vs joint без target-labels; modality не изолирована; 4 datasets
- **Цитаты.**
  - `paper/P2-draft-en.md:221`: «the joint model receives **no target gradient updates**, but the target-train mean/scale of y … computed from the target table's train split … The ridge comparator is trained on the **target** table's train split».
  - `paper/P2-draft-en.md:234`: «modality is confounded with all of these and cannot be isolated as the cause».
  - `paper/P2-draft-en.md:236`: «4 datasets, 3 training sources per LODO fold -- few for foundation-scale transfer».
- **Атака.** «TRANSFER-NOT-REPLICATED» звучит как репликация synthetic-результата на real data, но авторы сами признают: это **другой эксперимент** (другие данные, задача, протокол, label-budget). Ridge видит target-train labels, joint — нет (только scaling). Это не «transfer fails», это «joint без target-labels проигрывает ridge с target-labels» — тривиально. Рецензент: «Ваш external validation невалиден как тест transfer: unequal label access. И 4 datasets / 3 sources — это не foundation-scale evidence. Claim «tabular failure persists on real data» over-states.»
- **Митигация.** (1) Переименовать verdict в тексте: «LODO-NO-WIN (unequal label access; not a replication of the synthetic test)». (2) В abstract заменить «yields TRANSFER-NOT-REPLICATED» на «a separate LODO experiment on four OpenML datasets shows no win over a target-trained ridge under unequal label access; it does not replicate the synthetic test and does not isolate modality». (3) Добавить honest cross-family ridge для P2-A (equal label access) — это **единственная** атака P2, где experiment-free митигация неполна; но можно хотя бы явно сказать «an equal-label-budget contrast is the required follow-up; current result is directional only». (4) §4.5 уже содержит все caveats — поднять их в abstract, а не прятать.

### P2-A4 (P1). Related work: [1]–[4] не определены; нет cross-modality FM-литературы; «[unverified: no direct cross-modality FM papers found]» — это признание пробела, а не novelty
- **Цитаты.**
  - `paper/P2-draft-en.md:16`: «TabPFN [1] … TimesFM [2] … Chronos [3] … MACE [4]».
  - `paper/P2-draft-en.md:242`: «cross-modality transfer … is not their goal [unverified: no direct cross-modality FM papers found]».
  - **Проверено:** в `paper/P2-draft-en.md` нет секции References и нет определений `[1]:`…`[4]:` (regex по всему файлу = 0); `paper/latex/p2/p2.bib` = placeholder (0 entries); `main.tex` cites = 0.
- **Атака.** Рецензент: «Ваши [1]–[4] — висячие ссылки без библиографии. Вы утверждаете novelty «cross-modality transfer in weights», но yourselves пишете «[unverified: no direct cross-modality FM papers found]» — это не systematic search. Существуют multi-task / multi-domain numerical models (e.g., unified time-series+tabular pretraining, PDE foundation models, universal regressors); вы их не覆蓋. Novelty claim не обоснован.» additionally, «[verified: corpus, E03]» — внутренний жаргон, не citation.
- **Митигация.** (1) Заполнить `p2.bib` реальными записями TabPFN/TimesFM/Chronos/MACE + добавить 3–5 cross-domain/multi-task numerical FM работ (или честно scoped «we found no prior work testing held-out-family transfer across modalities in a single toy model; search scope: …»). (2) Убрать «[unverified: …]» и «[verified: corpus, E03]» из submission-текста; заменить на нормальные citations или явный «search limited to …; not systematic». (3) Снять claim «it remains an open question» (строка 246) — это position-statement, не empirical finding; TMLR original research не должен опираться на «open question» как вклад.

### P2-A5 (P2). Identity/fingerprint в TMLR-версии + внутренний жаргон + «Russian source of record»
- **Цитаты.**
  - `paper/P2-draft-en.md:285`: «the Russian draft (P2-draft.md v0.4.4) is the source of record».
  - `paper/latex/p2/main.tex:597`: «single MacBook Air M5, 16 GB».
  - `paper/latex/p2/main.tex:591`: «cd ~/lqm-evidence».
  - `paper/P2-draft-en.md:3`: «Astra full-review wave (`deleg_e338ad8d`…) … SOL62-P2-adversarial.md».
- **Атака.** TMLR не double-blind, но «MacBook Air M5» + «Russian source of record» + repo-name + model-named waves — это fingerprint авторского стека и сигнал «внутренний документ». Рецензент: «Почему английская версия — condensed перевод русского черновика с delegation-ID? Это не готовая статья.»
- **Митигация.** (1) Убрать «Russian source of record» из submission; EN-версия должна быть self-contained source of record. (2) Hardware → «single consumer laptop (16 GB), $0 budget» без модели. (3) Repo-path → repo-relative. (4) Version-trail/delegation-ID → appendix revision history. (5) Добавить LLM-usage disclosure (см. P1-A1). Редакторская правка.

---

## 3. P3 — `paper/P3-icbinb-en.md` (ICBINB@ICLR 2027)

### P3-A1 (P0). Double-blind leak в submission-LaTeX: `audits/parent_p3_ties_check.json`, `core_icl`, G8, MPS, date-seed
- **Цитаты (проверено regex-сканом `paper/latex/p3/main.tex`).**
  - `main.tex:125`: «…0.577 when ties are credited (`audits/parent_p3_ties_check.json`, aggregate…)» — **internal audit path с словом `parent`** прямо в PDF-теле.
  - `main.tex:158`: «…shipped JSON artifacts (`results/p3/`, `audits/`)».
  - `main.tex:62`: «tool costs … (core_icl 1, knn 2, ridge 2, gp 6, arima 5, ode_solver 8 ms)» — `core_icl` = authors' proprietary tool name.
  - `main.tex:127`: «the policy always picks core_icl».
  - `main.tex:62,64,68,119,121`: «G8» (internal gate code) ×5.
  - `main.tex:156`: «torch on MPS/CPU» — Apple-Silicon fingerprint.
  - `main.tex:62,72,96`: «2026-11-17», «seed 20261117» — date-seed, связывающий с конкретной программой/таймлайном.
  - `main.tex:2,163`: `iclr2026_conference` style (для ICLR 2027 target — устаревший шаблон, но это venue-fit, не leak).
  - **md-версия (`paper/P3-icbinb-en.md`) ещё хуже:** строка 3 содержит `deleg_e338ad8d`, `ASTRA-P3.md`, `SOL62-P3-adversarial.md`, «Russian source of record», «v0.4.4»; строки 15,64 — `core_icl`; строка 84 — MPS. Эти leaks **не попали** в tex (tex анонимизирован частично), но md — source, из которого могут regenerate.
- **Атака.** ICBINB double-blind **включая linked material** (`planning/ICBINB-workshop-facts.md:26`). Рецензент/organizer видит `parent_p3_ties_check.json` + `core_icl` + `G8` + `MPS` + `20261117` → это уникальный fingerprint авторского стека (lqm-program, Apple Silicon, конкретная дата). Даже без repo-name это деанонимизирует через поиск по `core_icl`/`G8`. **P0 для double-blind.**
- **Митигация (experiment-free).** (1) В tex: `audits/parent_p3_ties_check.json` → `supplementary tie-analysis artifact`; `audits/` → `supplementary audits`; `core_icl` → `tool_A` (или `icl_probe`) во всех местах; `G8` → `the synthetic pool` / `pilot pool`; `MPS/CPU` → `CPU/GPU`; `20261117` → `fixed seed (see artifact)`; `2026-11-17` → `pre-registered before runs`. (2) В md: удалить строку 3 целиком (version-trail/delegation/Russian) или перенести в non-submission changelog; анонимизировать core_icl/MPS. (3) Repo-artifact для review — anonymous.4open.science / Zenodo anonymous view, **без** `lqm`/`parent`/`G8` в именах файлов и путях. (4) Пересобрать PDF и прогнать leak-scan по готовому PDF-тексту, не только по tex. (5) Заменить style на iclr2027 при выходе CFP (venue-fit).

### P3-A2 (P1). Insight недостаточно sharp для ICBINB: «verifier predictiveness ≠ routing utility» — но канал 1 by construction не может использовать instance-signal, а канал 2 economically dominated; это не «insightful negative result», это «два заведомо слабых канала не сработали»
- **Цитаты.**
  - `paper/P3-icbinb-en.md:64`: «the policy never sees the instance verifier score at selection time — V enters only the training reward … so the tested channel cannot exploit instance signal at eval by construction».
  - `paper/P3-icbinb-en.md:56`: «the V-router needs verifier scores for all 6 tools … total solver cost 24 vs 2.12 … economically the channel loses to the cost-only policy at every λ».
  - `paper/P3-icbinb-en.md:7`: «Verdict: P3-INCONCLUSIVE — empirically redundant in this pool, not proven universally».
  - `planning/ICBINB-workshop-facts.md:29`: формат требует «Reason for failure (диагностики/абляции, boundary conditions, actionable takeaways)».
- **Атака.** ICBINB хочет **insightful** negative results. Рецензент: «Ваш канал 1 не может использовать instance-verifier по построению (V только в reward, не в selection) — значит, null ожидаем by design, это не insight. Канал 2 требует выполнения всех 6 tools (cost 24) ради +0.0145 — он economically dominated, null тоже ожидаем. Вы не показали, что *хорошо спроектированный* verifier-channel fails; вы показали, что два strawman-канала fail. Где boundary condition, при котором verification *would* pay? Где actionable takeaway beyond «check oracle_gap/residual/policy_sensitivity»? Checklist не валидирован на positive case (строка 58: «positive case … has not been demonstrated»).» Это убивает «insight sharpness».
- **Митигация.** (1) Переформулировать insight вокруг **того, что действительно неочевидно**: «pooled r = +0.908 coexists with Δ ≈ 0 *even though* within-task signal is real (14.4% between-task) and oracle headroom exists (+0.065) — the failure is conversion, not predictiveness». Это sharp. (2) Явно признать в Problem/Reason: «channel 1 is reward-only by design; our null bounds *that* conversion, not instance-aware routing. The actionable lesson is: report between/within decomposition + family-prior null + full-price accounting *before* claiming verifier utility.» (3) Добавить **boundary condition** как takeaway: «verification pays only if (a) instance-aware selection channel exists, (b) verifier cost < oracle_gap × value, (c) family-prior null is beaten with paired CI». Это experiment-free формулировка из уже имеющихся данных. (4) Checklist позиционировать как «diagnostic, validated only on the negative side; positive validation is future work» — уже есть (строка 58), но поднять в abstract. (5) Убрать «INCONCLUSIVE» как headline-verdict в abstract; ICBINB хочет crisp negative insight, а не «inconclusive». Заменить на «In this pool, a highly predictive verifier adds no routing utility in either tested channel; the bottleneck is conversion and full-price economics, not predictiveness.»

### P3-A3 (P1). «86% family-level» — ratio of correlations, не explained variance; авторы сами это признают, но abstract всё ещё продаёт «partial redundancy» как механизм
- **Цитаты.**
  - `paper/P3-icbinb-en.md:7`: «a constant family×tool profile reproduces within-task correlation +0.802 of the verifier's +0.928 (a ratio of correlations, not explained variance)».
  - `paper/P3-icbinb-en.md:62`: «the ratio 0.802/0.928 ≈ 86% is a ratio of correlations, not a share of explained signal or variance».
  - **Проверено в JSON:** `audits/x3_scripts/x3_family_prior.json` aggregate `r_within_Vprior = 0.80229`; `results/p3/parent_cov_decomposition.json` aggregate `r_within_centered = 0.92798`, `r2_ratio = 0.79679`. Т.е. **r²-ratio = 0.797**, а не 0.86; 86% = 0.802/0.928 (linear ratio). Авторы корректно label-ят, но цифра 86% в abstract создаёт впечатление «86% explained».
- **Атака.** Рецензент: «Вы пишете «86% family-level» в abstract, потом в теле признаёте, что это ratio of correlations. r²-ratio = 0.797. Почему в abstract не 0.80? Это over-claim через выбор более впечатляющей статистики. И «partial redundancy» как «Reason for Failure» — это observation, не proven cause (вы сами так пишете). Тогда Reason for Failure секция не даёт causal explanation — формат ICBINB не выполнен.»
- **Митигация.** (1) В abstract заменить «reproduces … +0.802 of … +0.928» на «a family-prior null reaches within-task r = +0.80 vs the verifier's +0.93 (r²-ratio ≈ 0.80); most predictive signal is family-level». Использовать r²-ratio как более честную «share»-метрику или явно linear ratio без процента. (2) Reason for Failure переименовать в «Diagnosis (not a proven cause)» и структурировать как: observation → competing explanations → what would distinguish them (experiment-free: «a paired learned-vs-null bootstrap and an instance-aware channel would distinguish redundancy from conversion failure; neither was run»). (3) Убрать «86%» из всех headline-мест.

### P3-A4 (P1). Learned-vs-null не разделён: Δ = +0.0018 (null) vs +0.0004 (learned), no paired CI; MDE не покрывает это сравнение
- **Цитаты.**
  - `paper/P3-icbinb-en.md:66`: «a trivial family-prior null-verifier … yields Δ = +0.0018 vs the learned verifier's +0.0004, and no paired bootstrap of their difference was run … the design cannot decide whether the «strong, lost» verifier differs from the «weak» one».
  - `paper/P3-icbinb-en.md:7`: «the design cannot separate the learned verifier from a trivial family-prior null (Δ = +0.0018 vs +0.0004, no paired CI)».
- **Атака.** «Ваш learned verifier статистически не отличим от trivial null, который вообще не верифицирует. Тогда claim «highly predictive verifier adds no utility» weakened: возможно, он добавляет *отрицательную* utility relative to null, или null лучше. Без paired CI вы не можете сказать «redundant» — вы можете сказать «not better than null, possibly worse». Это бьёт по центральному narrative.»
- **Митигация.** (1) Experiment-free: переформулировать claim как «the learned verifier's routing gain is not separated from a trivial family-prior null (point estimates +0.0004 vs +0.0018; no paired CI); we cannot claim redundancy, only absence of demonstrated advantage». (2) **Но** paired bootstrap learned-vs-null — это дешёвый post-hoc recompute из уже shipped per-task predictions (не новый solver run). Рекомендовать как минимальный experiment-free-ish fix: он использует существующие artifacts, ~секунды. Если делать — добавить paired CI в Table 1 и снять caveat. (3) В abstract убрать «empirically redundant» → «no demonstrated advantage over a family-prior null».

### P3-A5 (P2). Venue-fit: LLM-focus mismatch + нет references + 5-page skeleton vs ≤8pp + non-archival concurrent с TMLR
- **Цитаты.**
  - `planning/ICBINB-workshop-facts.md:30`: «LLM-фокус 2026 — риск mismatch (наш стек — классические регрессоры + probes)».
  - `paper/P3-icbinb-en.md:11`: «Tool-orchestration systems increasingly rely on learned verifiers» — но evaluated stack = MLP + classical solvers, no LLM.
  - **Проверено:** `paper/latex/p3/p3.bib` = placeholder (0 entries); `main.tex` \cite count = 0; секции — `\subsection`, не `\section`; abstract — `\subsection{Abstract}`, не `\begin{abstract}`.
  - `planning/ICBINB-workshop-facts.md:27`: «Non-archival; concurrent submissions разрешены при соблюдении политики целевой площадки (→ P1/P2 в TMLR совместимы)».
- **Атака.** (а) ICBINB@ICLR 2026 theme = «Where Large Language Models Need to Improve»; P3 — классические регрессоры, no LLM in measured system. Рецензент: «Это не LLM-failure paper; это classical ML routing paper. Venue mismatch.» (б) Нет ни одной citation — для workshop paper это сигнал «не позиционировано относительно prior work». (в) Skeleton uses `\subsection` for top-level sections and no proper abstract environment — typesetting не соответствует ICLR template expectations. (г) Concurrent P1/P2 TMLR + P3 ICBINB: P3 содержит тот же G8 pool и V_learn r=+0.908, что и P1 — overlap должен быть disclosed, иначе dual-submission concern.
- **Митигация.** (1) Venue-fit: в Problem явно связать с LLM-agentic routing («LLM agents delegate numerical work to solver pools and use verifiers to route; we study the numerical-routing substrate that such agents rely on») — это honest framing, не over-claim. Если ICBINB 2027 theme снова LLM-only, рассмотреть alternative venue (но facts говорят: открытых окон нет, ICBINB 2027 — реалистичная цель). (2) Заполнить p3.bib: минимум 5–8 citations (verifier routing, Goodhart, cost-aware routing, Switchcraft, RouteLLM, ensemble disagreement). (3) Typesetting: `\section` вместо `\subsection`, proper `\begin{abstract}`, iclr2027 style при выходе. (4) Concurrent-submission disclosure: добавить footnote «The synthetic pool and verifier overlap with a journal submission under review; the routing-utility experiment is distinct and not published elsewhere.» (5) LLM-disclosure уже есть (строка 80) — хорошо, оставить.

---

## 4. Сводная таблица (ранг по damage внутри каждой статьи)

| Статья | Ранг | ID | Severity | Суть атаки | Experiment-free? |
|---|---|---|---|---|---|
| P1 | 1 | P1-A1 | P0 | LLM-агенты как «independent verification»; no disclosure; pre-reg не доказуема | Да (текст + OSF) |
| P1 | 2 | P1-A2 | P1 | «common class» strawman; X7 non-replication; Spearman +0.051 | Да |
| P1 | 3 | P1-A3 | P1 | learnability = tool-identity shortcut, in-domain, device-dependent | Да |
| P1 | 4 | P1-A4 | P1 | D1 live DB невоспроизводима внешним рецензентом | Да (снапшот) |
| P1 | 5 | P1-A5 | P2 | жаргон/version-trail/vault в submission | Да |
| P2 | 1 | P2-A1 | P0 | raw G0v2 не shipped → центральная claim невоспроизводима | Да (копия файлов) |
| P2 | 2 | P2-A2 | P1 | «GO (scoped)» = tolerance vs in-sample, no AR(2) win, no conditioning | Да |
| P2 | 3 | P2-A3 | P1 | P2-A confounded (unequal labels), not a replication, 4 datasets | Частично (equal-label contrast нужен) |
| P2 | 4 | P2-A4 | P1 | [1]–[4] без библиографии; cross-modality novelty не обоснован | Да |
| P2 | 5 | P2-A5 | P2 | fingerprint + Russian source of record + жаргон | Да |
| P3 | 1 | P3-A1 | P0 | double-blind leak: parent_*.json, core_icl, G8, MPS, date-seed в tex | Да |
| P3 | 2 | P3-A2 | P1 | insight not sharp: каналы strawman by design/economics; no positive boundary | Да |
| P3 | 3 | P3-A3 | P1 | «86%» ratio-of-correlations продаётся как share; Reason≠cause | Да |
| P3 | 4 | P3-A4 | P1 | learned-vs-null no paired CI; «redundant» over-claim | Почти (paired bootstrap из shipped preds) |
| P3 | 5 | P3-A5 | P2 | LLM-focus mismatch; 0 citations; skeleton typesetting; concurrent overlap | Да |

**Итого: 3 P0, 9 P1, 3 P2.** Все P0 — experiment-free митигации (текст/анонимизация/копия артефактов). Единственная атака, где experiment-free митигация неполна: P2-A3 (equal-label-budget contrast) — но directional caveat suffices для сабмита, если честно scoped.

---

## 5. Double-blind P3 — итоговый чек-лист (проверено сканом)

| Вектор | md (`P3-icbinb-en.md`) | tex (`latex/p3/main.tex`) | Статус |
|---|---|---|---|
| repo name `lqm` | нет в теле (есть в md:3 changelog? — проверено: md:3 содержит delegation, не lqm; tex: нет) | нет | OK в tex; md changelog убрать |
| internal path `audits/parent_*` | md:62 `audits/parent_p3_ties_check.json` | **tex:125 `audits/parent_p3_ties_check.json`** | **LEAK P0** |
| `audits/` generic | md:86 | tex:158 | LEAK (путь структуры) |
| tool name `core_icl` | md:15, md:64 | **tex:62, tex:127** | **LEAK P0** (fingerprint) |
| gate code `G8` | md:15,17,25,58,62,66,72,74 | tex:62,64,68,119,121 | LEAK (internal program code) |
| `MPS` | md:84 | tex:156 | LEAK (hardware fingerprint) |
| date-seed `20261117` / `2026-11-17` | md:15,25,41,84 | tex:62,72,96 | LEAK (timeline fingerprint) |
| delegation ID `deleg_e338ad8d` | **md:3** | нет в tex | LEAK в md (source) |
| model-named waves `ASTRA`/`SOL62` | **md:3** | нет в tex | LEAK в md |
| «Russian source of record» | **md:3** | нет в tex | LEAK в md |
| version `v0.4.x` | md:3 | нет в tex | LEAK в md |
| `iclr2026` style | — | tex:2,163 | venue-fit (не leak, но устаревший шаблон для 2027) |
| author block | — | tex:9 «none — style renders Anonymous» | OK (submission mode, `\iclrfinalcopy` commented out tex:6–7) |

**Вывод:** tex частично анонимизирован (author block OK, repo-name убран), но **остались 5 fingerprint-векторов в PDF-теле**: `parent_p3_ties_check.json`, `core_icl`, `G8`, `MPS`, `20261117`. md-версия содержит полный changelog-leak (строка 3). Для ICBINB double-blind это **P0**: organizer может деанонимизировать через поиск по `core_icl`/`G8`/`parent_p3_ties_check`. Митигация — §3 P3-A1, experiment-free.

---

## 6. Venue-fit итог

- **P1 → TMLR original research:** framing сейчас «negative result + audit protocol». Риск: рецензент прочитает как position/survey из-за §4 (18 verified sources, gap statement) и §2.4 (audit checklist = methods contribution). **Защита:** подчеркнуть empirical core (pre-registered replication + external non-replication + scale intervention X8 + non-overlap rebuild X10) как original experiments; audit protocol — secondary contribution, не headline. Title уже empirical («When a … score correlates negatively…») — хорошо. Убрать «common class» over-claim (P1-A2). LLM-disclosure добавить (P1-A1). **Verdict: fit при митигации A1/A2; без них — risk of «insufficient original contribution / over-claimed novelty».**
- **P2 → TMLR original research:** framing «criterion-change reclassification + artifact audit + external LODO». Риск: «GO (scoped)» продаёт transfer, которого нет (P2-A2); raw G0v2 не shipped (P2-A1 P0); related work без библиографии (P2-A4). **Защита:** headline = criterion-confounder methodology (это original empirical finding на собственных данных), не «transfer works». Title уже narrowed — хорошо. **Verdict: NOT submittable до fixes A1 (P0) + A2/A4; после — fit как methodological negative result.**
- **P3 → ICBINB@ICLR 2027:** формат Problem→Approach→Outcome→Reason соблюдён структурно, но **insight sharpness недостаточна** (P3-A2): каналы strawman, no positive boundary, checklist не валидирован. Double-blind P0 leak (P3-A1). LLM-focus mismatch (P3-A5). **Защита:** переформулировать insight вокруг «predictiveness ≠ conversion even with real within-task signal and oracle headroom»; добавить boundary conditions как takeaway; анонимизировать; связать с LLM-agentic routing substrate; заполнить citations. **Verdict: fit при митигации A1 (P0) + A2/A3/A4; без них — reject за «not insightful enough» + double-blind violation.**

---

## 7. Что НЕ атаковалось (закрыто арбитражем)

- Verdict codes (P1-CLAIM-HOLDS, GO (scoped), TRANSFER-NOT-REPLICATED, P3-INCONCLUSIVE) — не оспариваются; атаки направлены на **framing вокруг них**, не на сами коды.
- Числовые значения headline r / Δ / ratios — сверены с shipped JSON и совпадают (D1 seed0 r=−0.19352/rho=+0.05087; P3 pooled wv0 mean_corr=0.445216, oracle=0.510254; family-prior r_within=0.80229; cov between_share=0.14423, r2_ratio=0.79679). Атаки — на интерпретацию/подачу, не на арифметику.
- M4 pre-buy leakage, V_phys conservation failure, X7 non-replication — уже disclosed и arbitrated; не re-opened.

---

*Отчёт подготовлен w2-redteam (hostile Reviewer 2 simulation). Только чтение + этот файл. Parent-перепроверка P0/P1 обязательна перед применением правок (правило W2-wave-plan:20).*
