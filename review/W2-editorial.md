# W2 — Editorial audit: P1 / P2 / P3 EN drafts (submission prep)

Дата: 2026-11-28. Роль: senior scientific editor (EN academic prose).
Объекты: `paper/P1-draft.md` (298 строк, ~11.0k слов, рендер 22 стр. TMLR), `paper/P2-draft-en.md` (285 строк, ~6.7k слов, 12 стр. TMLR), `paper/P3-icbinb-en.md` (88 строк, ~3.1k слов, 5 стр. ICLR-style; лимит ICBINB full ≤8 стр. без references/appendices).
Метод: полный read всех трёх drafts + программный scan (regex-инвентаризация artifact-ссылок, lab-note лексика, version strings) + проверка **сгенерированных** `paper/latex/{p1,p2,p3}/*_body.tex` (то, что реально увидит рецензент) + page counts из PDF (pypdf: 22/12/5). Venue-факты: `planning/ICBINB-workshop-facts.md` (double-blind включая linked material; ICBINB full ≤8 стр.; LLM-disclosure обязателен).
Файлы репозитория не изменялись, кроме этого отчёта.

Severity: **P0** — блокирует сабмит (анонимность/внутренние артефакты/фактические противоречия); **P1** — серьёзно снижает качество рецензирования (структура, абстракты, бюджет страниц, falsifiable неточности); **P2** — стиль/грамматика/оформление.

---

## 0. Executive summary

1. **Все три EN-черновика не submission-ready по анонимности и регистру.** В сгенерированных .tex (не только в md): P1 — 25×`audits/`, 24×`results/`, 17×`src/`, 8×`protocols/`, 4×`review/`, 21×«parent-», 33×«shipped», 16×«bit-for-bit», 21×G53-\*, 5×«vault», 2×`lqm-evidence`, **60 version-строк v0.2–v0.4.6 в теле**. P2 — 19×`audits/`, 14×«parent-», `~/lqm-prototype/...`, `planning/LICENSE-audit.md`. P3 — лучший, но остались `audits/parent_p3_ties_check.json`, `src/p3_run_p3.py::train_policy`, «the parent», «shipped», «v0.2». Banner-stripping конвертера убирает только шапку/футер — тело не чистится.
2. **Найден ряд фактических/числовых дефектов, переживших 6 волн ревью** (§4 ниже): перепутанные irr/tabular значения NL в абстракте P2; ratio-of-means цифры, не воспроизводимые из опубликованных таблиц; «ridge fit on the evaluated answers» в P2 §4.5 противоречит собственному определению target-trained ridge; неопределённые MASE (нигде не раскрыт!), G8, LODO, RevIN, DGP; пропущенные/оторванные Figure 2 и Figure 7 в P1-рендере.
3. **P1 (22 стр.) нужно резать на ~25–30%**: §3.4 целиком, §6 целиком, audit-хвосты в §3.1/§3.3/§3.5/§3.6, per-family строки sensitivity-таблицы, дубли в §5 → appendix. Целевой корпус ~14–16 стр. + appendix (TMLR лимита нет, но 22 стр. лаб-нот текста — редакционный риск).
4. **Абстракты**: P1 — 475 слов, перегружен CI-арифметикой и internal-лексикой («shipped pipeline», «bit-for-bit»), не self-contained (verifier не определён до цифр). P2 — 511 слов в двух абзацах с фактической ошибкой и неопределёнными G0v2/G0v3/joint_eq. P3 — 267 слов, лучший из трёх, но «wv = 0» и «Δcorr» без определений.
5. Топ-20 EN grammar/style правок — §6; captions — §7 (все 7 подписей P1 — телеграфные 3–5 слов с внутренними кодами X7/X8/X2; fig2 отсутствует в FIGMAP, fig7 не referenced).

---

## 1. P0 — Internal-artifact references в body text (полная инвентаризация)

Правило для сабмита: в теле допустимы только (а) обезличенные описания («an independent reimplementation», «the accompanying anonymized artifact»), (б) пути **внутри анонимного артефакта** в финальном Reproducibility-разделе, если venue это разрешает. Для P3 (ICBINB double-blind, включая linked material) — только (а) в теле; пути допустимы лишь как относительные пути внутри анонимного репозитория в Reproducibility. Все `audits/parent_*`, `deleg_*`, `review/*.md`, `planning/*.md`, `critics/`, «vault», имена моделей-критиков (Astra/GLM5.3/SOL62/Sol6.2/gpt-6.2), wave-IDs (X1…X10 как audit-IDs, G53-\*, E06, K03/K05), version-строки v0.\* — **удалить из тела или перенести в appendix «Audit trail» анонимного артефакта**.

Обозначения ниже: **[A]** = удалить/перефразировать в теле; **[R]** = перенести в appendix/artifact; **[K]** = можно оставить (нейтральный путь внутри артефакта, только в Reproducibility).

### 1.1 P1-draft.md (46 строк с artifact-ссылками)

| file:line | Что найдено | Действие / предлагаемая формулировка |
|---|---|---|
| P1:3–5 | Шапка: `deleg_e338ad8d`, `planning/ASTRA-arbitration.md`, «parent-verified», `lqm-evidence`, `paper/figures/`, `results/...`, `make reproduce` | [A] Конвертер уже стрипает — но проверить, что stripping покрывает и `**Evidence repository:**`, `**Figures:**` строки (в p1 main.tex они присутствуют!). Заменить на «Anonymized code and data artifact accompanies this submission.» |
| P1:9 (abstract) | «now recomputed inside the shipped pipeline with legacy arms bit-for-bit unchanged» | [A] → «confirmed by an independent reimplementation» или удалить вовсе (деталь не для абстракта) |
| P1:17 | «(G8 gate, pre-registered)»; «(§5 item 6)» | [A] G8 — внутренний gate-ID, не определён → «our pre-registered synthetic study (§2.1)» |
| P1:24 | «corrected rerun shipped», `src/p1_run_replication_v2.py`, «guard max \|Δr\| = 0» | [A] Contribution 3 переписать: «A negative boundary control: an invariant-based verifier built on a non-conserved quantity appeared positive (+0.188); with the true first integral the correlation is null (−0.007 ± 0.037). The boundary claim is withdrawn.» Guard-детали → appendix |
| P1:25 | «claim ledger … SHA-256 … `make reproduce`» | [R] оставить концепцию ledger, детали реализации — Reproducibility |
| P1:43 | «Exact source of the shipped D1/D2 numbers: `src/p1_run_replication.py:21–27`… verified line-by-line identical by the G53-1 audit … `g8_verifiers_imported: true` in `results/x7/x7_results.json`» | [A] весь хвост после «deploy when labels are unavailable.» → appendix «Implementation provenance». В теле достаточно: «The same formula is used for the synthetic pool and the external replication (frozen import; §3.6).» |
| P1:47 | «Audit correction (v0.3)», «as of v0.4.2 … `src/p1_run_replication_v2.py` … Deviations-log» | [A] version-маркеры убрать; формулы H/I оставить (это наука); provenance → appendix |
| P1:51 | `protocols/p1_replication-protocol.md` | [K→R] «the pre-registered protocol (included in the artifact)»; путь — в Reproducibility |
| P1:56 | «as computed in `src/p1_run_replication.py`» | [A] удалить (ddof=0 уже сказано) |
| P1:58 | «(v0.3, audit X4-03; v0.4.2 strict check)», весь mtime-абзац с «ledger … live at every build … +155 124 s» | [R] Сжать в теле до 2 предложений: «Filesystem timestamps cannot establish protocol-before-data ordering, because deviations-log edits update the protocol's mtime. The pre-registration claim rests on the deviations-log content and the frozen version history; a hash-anchored external timestamp is planned.» Остальное → appendix |
| P1:85 (Table 1 caption) | `results/p1/replication.json`, «claim ledger C1–C4», `std_r`, `np.std(rs)`, `src/p1_run_replication_v2.py:88`, `src/p1_collect_real.py:262`, `ci_lo_mean/ci_hi_mean` | [A] caption → «Table 1. Headline verifier–correctness correlations. ± = population SD across the 5 per-seed r values; bounds = means of per-seed 95% task-bootstrap endpoints (not a CI for the seed-mean effect). Dependence-correct pooled cluster CIs are given in §3.1.» |
| P1:97 (Table 2 caption) | `replication.json per_seed`, `paper/p1_tables.json`, `figures/fig1_*.svg` | [A] → «Table 2. Per-seed correlations with 95% task-bootstrap CIs; every seed excludes zero on both domains (Figure 1).» |
| P1:101 | «(post-hoc robustness, X1 audit…)», «Note (v0.4.3)», «(G53-3)» | [A] убрать ID/версии; содержание оставить |
| P1:103 | «(v0.3, audit X4-01; overlap share corrected v0.4.3)», «child audit script with a `break` bug», `audits/glm53_2_scripts/verify_overlap_shipped2.py`, «shipped predictions», «(v0.4.1, X10)», `protocols/x10_d1-nonoverlap-protocol.md`, «Parent independent recheck bit-for-bit (max \|Δ\| = 2.8e-17)», `audits/parent_x4_...`, `audits/parent_x10_check...`, «(v0.4.3, G53-3; `audits/glm53_3_scripts/cluster_robust_5c...`)» | [A/R] Самая загрязнённая строка. Переписать как академический абзац «Train/eval window overlap»: факт (20.4% detected overlaps, criterion ≥8 aligned days), impact (−0.017 on V_learn), robustness (pre-registered non-overlapping asset-disjoint rebuild: r −0.220, CI [−0.281,−0.156]; per-asset 17/18 negative, p=6.1e-5). Историю бага child-скрипта, версии и все audit-пути → appendix. «Parent independent recheck bit-for-bit» → «an independent reimplementation agreed to numerical precision». |
| P1:120 (Table 3 caption) | `replication.json per_seed.per_tool`, `paper/p1_tables.json` | [A] → «Table 3. Per-tool verifier–correctness correlations, averaged over 5 seeds (Figure 2).» |
| P1:136–137 (Table 4 rows) | «as originally shipped (legacy)», «(shipped pipeline, v0.4.2)» | [A] → «V_phys(H) — non-conserved quantity (original)» / «V_phys(I) — true first integral (corrected)» |
| P1:139 (Table 4 caption) | «(v0.4.2 rerun)», `fig3_D2_arms.svg`, «legacy V_phys shown in purple as WITHDRAWN», «Estimand note (v0.4.5)», `src/p1_run_replication_v2.py:88`, `audits/parent_x1_vphys_check.json`, «max \|Δ\| = 1.4e-17» | [A/R] caption → estimand-определение (2 предложения); cross-check → «verified by a separate reimplementation (Appendix)» |
| P1:141 | весь абзац «Corrected rerun in the shipped pipeline (v0.4.2)»: «X9 synthesis», `src/p1_run_replication_v2.py`, «Run-ONCE discipline», «G53-5 audit», «verdict code P1-CLAIM-HOLDS», «G53-2 §3.4», «machine-readable `verdict.D2.boundary_claim` field … `boundary_claim_legacy_raw`», «matching the parent audit to 1.4e-17» | [R] целиком в appendix «Audit trail». В теле оставить 1 предложение: «The corrected arm is computed by the same metrics pipeline as all other arms; the deviation was logged before the rerun, and all previously reported arms were verified unchanged.» |
| P1:143 | «Adversarial pre-review (X1) and an independent parent recheck found» | [A] → «An internal audit and an independent reimplementation found» |
| P1:145 | «(Contribution 3 in v0.2)», «Power caveat (v0.4.3, G53-1)» | [A] убрать маркеры, содержание оставить |
| P1:153 (§3.4 целиком) | «orchestrating researcher», `preds_real.json` 22 MB, «bit-for-bit match», `results/p1/claim_ledger.json`, «v0.4.2 ledger status (13 claims…)», C5/C7/C10–C13, «RERUN-IN-PIPELINE», «parent-recomputed», «`match: true`», «make reproduce … exit 0» | [R] **Раздел целиком — в appendix/Reproducibility.** В Results ему не место (это не результат эксперимента). В теле — одно предложение в §2.3 или §7: «All headline numbers were independently recomputed from raw predictions by a separate implementation and agree exactly.» |
| P1:155 (heading) | «(v0.3, audit X1 P0-2)» | [A] → «3.5 Correctness-metric sensitivity» |
| P1:164,166,188,190 | `audits/parent_x1_vphys_check.json`, «(v0.4.1 refinement, post-hoc, `audits/parent_sensitivity.py`)», `audits/parent_sensitivity.{py,json,log}`, «parent recomputation, `audits/parent_p1_cov_decomposition...`», «(G8 pooled −0.158 … bit-for-bit)» | [A/R] → «an independent recomputation (artifact, Appendix B)»; deкомпозиция Cov — формулу оставить, provenance → appendix |
| P1:196 | `protocols/x7_monash-protocol.md`, «imported as-is from `src/g8_verifiers.py`», «Zenodo 403 → … HF parquet mirror», `results/x7/deviations.md` | [K/R] протокол-путь → Reproducibility; в теле «imported without modification (frozen by protocol)»; mirror-факт можно оставить (это публичные ресурсы, не внутренние) |
| P1:207 (Table 5 caption) | `results/x7/x7_results.json`, `fig4_X7_forest.svg`, «independently recomputed … by the orchestrating researcher … `audits/parent_x7_check.py`; max \|Δ\| ≈ 1e-16», «the X3 leak fix applied by design» | [A] caption → определения Holm p + estimand (уже хорошие, оставить); recompute-хвост → appendix; «X3 leak fix» → «with reference features excluded to prevent tool-identity leakage» |
| P1:209 | «(v0.4.3, G53-3 recompute, parent-rerun `audits/glm53_3_scripts/cluster_robust_5c.py`)», «deviations D5» | [A] → «Under a stricter series-level cluster-robust analysis (post hoc)…»; D5 → «(the seeds duplicate identical eval windows; see protocol deviations)» |
| P1:211 | «Diagnosis (from raw predictions, not post-hoc tuning)» | [P2] формулировка защитная; → «Diagnosis.» достаточно |
| P1:213 | «the v0.3 metric scoping», «the historical universality falsifier of §6», «ship the non-replication» | [A] версии убрать; «ship» → «report» |
| P1:215 | «(v0.4.1)», «X8 verdict: SCALE-CAUSAL-PARTIAL (parent-verified, max \|Δ\| = 3.3e-16)», «H_scale_rev», «H_scale», «H_unclip», `fig6_X8_scale_sweep.svg`, «Audit: `audits/parent_x8_check...`, `results/x8/`, `review/X8-scale-sweep-results.md`» | [A/R] результаты scale-sweep оставить (наука), verdict-код и audit-хвост → appendix; гипотезы H_\* определить при первом употреблении или перефразировать прозой |
| P1:219,243 | «Full verified survey: `paper/P1-related-work.md` (18 [verified] sources, parent revision annotation)», «(18 verified sources, `paper/P1-related-work.md`)» | [A] внутренние survey-файлы не цитируются в сабмите → «Among the works reviewed here, we found no prior work…» |
| P1:223,227,231,235,239 | маркеры `[verified]`/`[snippet]` после каждой citation; «parent-checked»; «in the current v2 abstract (v1 reported 82.9%/84%; we cite v2)» | [A] все verification-маркеры — внутренний QC, удалить сплошняком (23 вхождения); «parent-checked» удалить; Switchcraft v1/v2-историю сжать до «(v2)» |
| P1:247–258 (§5) | «(X1 audit)», «(v0.4.3 correction … §3.1)», «(X10, §3.1)», «(X3, parent-verified bit-exact 300/300)», «(Astra wave, parent-confirmed)», «M4-REDUNDANT … archival replay verdict», `results/expansion/{...}.json`, `planning/ASTRA-arbitration.md`, «(v0.4.4, G53-5/G53-6)», `src/p1_run_replication.py:109`, `src/p1_run_replication_v2.py:120`, «(v0.4.4, G53-6 §5)», «(v0.4.6, Astra P1-01)», `results/p1/replication.json` | [A/R] Limitations должны читаться как ограничения дизайна, не как changelog. Убрать все wave/version/audit-ID; код-строки → appendix. Item 7 (M1-v2/M4/Q2 expansion) — целиком в appendix: это другой эксперимент, в теле хватит «Association ≠ selection utility; companion experiments (Appendix C) test specific policies and do not replicate the correlation experiment.» |
| P1:260–270 (§6 целиком) | «Full audits shipped in `audits/`: E-wave review verdict (E06), K03/K05…», `train_b3.py:168–176`, `b0_data.py:110–111`, `train_b2.py:...`, «six independent agents on two model families», «research vault», «GLM5.3 final-critic wave (2026-11-19…)», G53-1…G53-6, «provider quota (HTTP 429)», «vault `critics/`» | [R] **Раздел целиком — в appendix анонимного артефакта, не в сабмит.** «Adversarial appendix (summary)» с именами моделей-критиков и HTTP 429 — не журнальный контент. В теле оставить только «Falsification conditions» (P1:269, очищенный от X1/X4/v0.4.5) и «What we did not do» (P1:270) — как подраздел Limitations или Discussion. |
| P1:274–295 (§7) | `lqm-evidence`, make-таргеты, все `results/`, `audits/`, `protocols/`, `review/*.md (vault)`, `data/monash/MANIFEST.json`, `src/x7_{...}.py` | [K/R] Reproducibility — легитимное место для путей **внутри анонимного артефакта**. Но: «Repository `lqm-evidence`» → «The accompanying anonymized artifact»; все `audits/parent_*`, `review/*.md (vault)`, «vs executor», «parent cross-check» — убрать (внутренний workflow, не нужен для репликации); «(vault)» — удалить везде. Оставить: протоколы, raw predictions, seeds, environment, make-команды, метрики-скрипты. |
| P1:298 | Status-футер v0.4.6…v0.4.1 с deleg/ASTRA/SOL62/G53/`critics/` | [A] конвертер стрипает — проверить регрессией после правок |

### 1.2 P2-draft-en.md (44 строки)

| file:line | Что найдено | Действие |
|---|---|---|
| P2:3–4 | banner: `deleg_e338ad8d`, `review/ASTRA-P2.md`, `planning/ASTRA-arbitration.md`, `review/SOL62-*`, список 12 artifact-путей + `~/lqm-prototype/results/g0v2_split*.json` | [A] стрипается конвертером; `~/lqm-prototype` — **утечка имени домашней директории и sibling-репо**, не должна попадать даже в appendix сабмита |
| P2:16 | «audit E06 identified two code artifacts» | [A] → «an internal code audit identified two implementation artifacts» |
| P2:18–19,39–40 | `model_v2.py:75`, `train_g0v2.py:103` (в Intro и в Table) | [A/R] в теле: «support examples were mean-pooled into a single token» / «the family embedding was never trained»; точные code locations → appendix. В таблице колонку «Code location» убрать или заменить на «Location (artifact)» |
| P2:42 | «verified by the parent against the code» | [A] → «verified against the implementation» |
| P2:55,59,77,98,115,128,130,145 | «Source: `g0v3.json` (`dims`, `params_M`)», `g0v3_verdict.json`, `paper/p2_tables.json` в каждой таблице | [R] один общий «All tables are generated from the artifact's results files (Reproducibility)»; из caption'ов убрать |
| P2:63 | «called `mase` in the JSONs … keep `mase` only as the JSON field name» | [A/R] определение rel-MSE оставить; JSON-имя поля → Reproducibility footnote |
| P2:90,92,135,164,165,167,201,206,215,223,232 | `audits/parent_g534_check.json` (6×), `audits/x2_scripts/x2_ar_baselines.json`, `x2_ts_sensitivity.json` «parent-check PASS», «bit-identical to the original X2 probe», `audits/parent_astra_p2_check.json`, `audits/parent_g534_check.json:honest_ridge_AR`, «A stale value of 4.14 in an intermediate parent note, `audits/parent_revision_X1_X3.md`, is superseded», `train_g0v3.py:101/110`, `results/p2/p2_tabular.json:per_config`, `audits/parent_p2a_check.json`, `audits/astra_tecator_rowclustered.json`, «parent-recomputed», «the parent re-derived them independently», «the critic's [−0.767, +0.207]» | [A/R] Все parent/critic-ссылки → «an independent recomputation (Appendix)». Особенно P2:201: предложение про stale 4.14 — чистый lab-note, удалить целиком (читателю не нужна история промежуточных заметок). «reproduces the critic's CI to Monte Carlo noise» → «consistent with an independent bootstrap implementation within Monte Carlo error». |
| P2:149,162,204 (headings) | «(X2 P0-A)», «(X2 P1)», «(X2 P0-C)» | [A] внутренние audit-ID из заголовков убрать |
| P2:151 | `~/lqm-prototype/results/g0v2_split*.json` **в теле §3.6** | [A] → «the archived G0v2 results (included in the artifact)» |
| P2:166 | «an honest ICL-trained probe (X2, `x2_probes.json`)» | [A] → «an honest ICL-trained probe (Appendix)»; ICL раскрыть при первом употреблении |
| P2:173,181,195 | `p2_run_check.py` «~1 s», `p2_tabular.json` `verdict.final` | [K/R] пути → Reproducibility; «~1 s» — budget-деталь, в §7 |
| P2:219,221 | «commit `19facf1`; $0, local MPS, 508.5 s», `src/p2a_openml.py`, «see `planning/LICENSE-audit.md`» | [A] commit-хеш de-anonymizes repo → «protocol frozen before the run»; `planning/LICENSE-audit.md` → «the redistribution permission note accompanies the data in the artifact»; MPS/время → §7 |
| P2:240–246 (§5) | «[verified: corpus]», «[unverified: no direct cross-modality FM papers found]», «[verified: this work]», «Surveys of numerical FMs (E03)» | [A] verification-маркеры удалить; E03 — внутренний survey-ID → «Prior surveys of numerical FMs …»; «[unverified]»-оговорку переписать прозой: «we are not aware of published cross-modality FM transfer tests» |
| P2:254,257 | «(1.89 in the X2 probe — ridge trained on test-50…)», «seed logic verified against `train_g0v3.py`, and X2 confirmed regeneration: naive_mse_regen_maxdiff = 0.0» | [A/R] → «(an earlier probe trained ridge on the test rows; §4.3)»; regen-деталь → Reproducibility |
| P2:264–271 (§7.1) | полные пути `results/`, `audits/parent_*`, `data/p2a/...`, «commit 19facf1», `src/...` | [K/R] оставить пути артефакта; убрать `audits/parent_*` (внутренние recheck'и), commit-хеш |
| P2:275–283 (§7.2) | «all verdict-bearing recheck arms (p2 check, P2-A parent recheck, X2 ts recheck)», «REPRODUCE_EXIT=0 in reproduce.log», «MacBook Air M5», «total P2 budget $0» | [A/P2] «parent recheck» → «independent verification»; «MacBook Air M5 (16 GB)» — допустимо как compute disclosure, но «$0» повторён 4× по тексту — оставить один раз в §7; «cd ~/lqm-evidence» в code block → «cd <artifact-root>» |
| P2:285 | «Preprint note … Russian draft (P2-draft.md v0.4.4) is the source of record» | [A] **критично для TMLR**: ссылка на RU source of record de-anonymizes и создаёт parallel-submission вопрос. Удалить; EN-версия должна быть self-standing. Verdict codes «GO (scoped)»/«TRANSFER-NOT-REPLICATED» можно оставить как определённые в тексте термины. |

### 1.3 P3-icbinb-en.md (11 строк; лучший, но ICBINB double-blind строгий)

| file:line | Что найдено | Действие |
|---|---|---|
| P3:3 | banner: `deleg_e338ad8d`, `review/ASTRA-P3.md`, SOL62/Sol6.2/Astra, `p3_results.json::aggregate...` | [A] стрипается; проверить |
| P3:15 | `protocols/p3_routing-protocol.md` «fixed 2026-11-17» | [K] допустимо как путь внутри анонимного артефакта; лучше «a pre-registered protocol (in the artifact), fixed before any runs» — дата конкретна и не нужна в теле |
| P3:17 | `g8_verifiers.json` | [A] → «(artifact, verifier aggregate)» или убрать; «G8» как имя пула определить: «the G8 evaluation pool (our pre-registered synthetic benchmark)» |
| P3:23,54 | `x3_probes.json`, «`p3_results.json::aggregate.pooled.arms["0.0"].mean_corr` = 0.445216; the earlier 0.4454 was the wv = 0.2 arm … Δ recomputed by the parent from this key» | [A] caption Table 2 → «Baseline: the signed cost-only policy (wv = 0), mean correctness 0.4452. λ chosen post hoc on eval; the scan is descriptive.» Историю 0.4454/0.4452 и «the parent» — удалить полностью (это исправление прошлой версии, читателю не нужно) |
| P3:41 | `src/p3_run_p3.py` aggregation | [K/R] estimand-определение оставить, путь → Reproducibility |
| P3:56 | `src/g8_verifiers.py` | [A] → «the verifier's features require the candidates' predictions» (уже сказано; ссылку убрать) |
| P3:62 | `audits/parent_p3_ties_check.json` | [A] → «(tie-aware matching; see artifact)» |
| P3:64 | «The v0.2 explanation — "cost weight suppresses the verifier signal" — is not supported», `src/p3_run_p3.py::train_policy/eval_choices`, «`seed = seed + int(wv*1000)`» | [A] v0.2-историю убрать → «The hypothesis that the cost weight suppresses the verifier signal is not supported by the wv = 1.0 probe». Код-строку и seed-формулу оставить как дизайн-факты, но без пути к файлу: «V enters only the training reward, never selection at eval» / «the initialization seed co-varies with wv» |
| P3:66 | «the shipped CI95_task half-width 0.00056» | [A] → «the reported CI half-width (0.00056) belongs to the learned arm alone» |
| P3:80 | LLM-disclosure: «multi-model critic waves; every accepted correction was independently re-verified against the shipped JSON artifacts» | [P2] требование CFP выполнено — хорошо. Но «critic waves»/«shipped» → «LLMs were used for adversarial review of drafts and for writing assistance; all accepted corrections were independently re-verified against the released result files.» |
| P3:84–86 | `make reproduce p3_routing p3_diag`, `g8_preds.json`, `protocols/...`, `p3_results.json`, «`results/p3/`, `audits/`» | [K] Reproducibility уже анонимизирован («accompanying code artifact (anonymized for review)») — правильно. Убрать только `audits/` из P3:86 (внутренние ревью-артефакты не часть репликации) → «against the released result files». |

**Сводка по объёму:** P1 — ~101 path-токен + 121 wave-ID + 82 lab-note токена; P2 — 57 path + 68 wave + 9 lab-note; P3 — 9 path + 4 wave + 5 lab-note. После чистки P1 тело сократится ориентировочно на 1.5–2k слов только за счёт audit-хвостов.

---

## 2. P0/P1 — Lab-note register: пассажи и переписки

Системная проблема: текст описывает **процесс работы команды** (parent/child, executor, shipped, vault, wave, verdict codes, Run-ONCE), а не **эксперимент и его результаты**. Академический регистр: безличные «an independent implementation», «the released artifact», «the pre-registered protocol»; никаких ролей оркестрации.

| # | file:line | Пассаж (lab-note) | Предлагаемая переписка |
|---|---|---|---|
| R1 | P1:141 | «Two guards enforce Run-ONCE discipline: (i) the legacy seed-0 V_phys r must equal the shipped value **exactly** … (ii) every legacy arm … must reproduce bit-for-bit (assert max\|Δr\| = 0) and the final **verdict code** must be unchanged … the code P1-CLAIM-HOLDS is identical» | В теле: «The rerun was constrained to leave all previously reported arms unchanged; both checks passed exactly.» Механика guards, verdict-коды, JSON-поля → appendix. |
| R2 | P1:153 | «Headline numbers were recomputed by the orchestrating researcher from raw predictions … bit-for-bit match» | «All headline numbers were independently recomputed from the raw predictions using a separate implementation and agree exactly.» |
| R3 | P1:103 | «came from a child audit script with a `break` bug … run on drifted live candles; a strict recomputation directly on the **shipped** predictions» | «An earlier estimate (27.1%) was based on a faulty overlap check; a corrected match against the released predictions gives 20.4% (criterion: ≥8 aligned days).» Историю бага — в appendix, если вообще нужна. |
| R4 | P1:265 | «X-wave adversarial pre-review (2026-11-18, six independent agents on two model families; full reports in the research vault, parent rechecks in `audits/`)» | Удалить из сабмита целиком (§1.1). Если оставлять суть: «Internal adversarial review before submission identified and corrected five issues; the headline correlations were confirmed by two independent implementations.» |
| R5 | P1:267 | «G53-4 … and G53-6 … failed on provider quota (HTTP 429) before producing findings» | Удалить. Инфраструктурные сбои ревью-пайплайна — не контент статьи. |
| R6 | P1:24 | «Negative boundary control, reported honestly — corrected rerun shipped» | «A negative boundary control, with a corrected rerun.» («reported honestly» — self-congratulation; честность показывается содержанием, не декларацией.) |
| R7 | P1:213 | «we narrow the claim rather than defend it, and ship the non-replication with full raw predictions» | «we narrow the claim accordingly and report the non-replication together with the raw predictions.» |
| R8 | P2:42 | «verified by the parent against the code» | «verified against the implementation.» |
| R9 | P2:201 | «A stale value of 4.14 in an intermediate parent note … is superseded» | Удалить предложение целиком. |
| R10 | P2:232 | «the shipped field `joint_minus_sp` is computed as specialist − joint, so negative values mean joint is worse» | Определить Δ один раз в тексте: «Δ = specialist − joint (negative values favor the specialist)» и убрать имя JSON-поля. |
| R11 | P3:54 | «Δ recomputed by the parent from this key; absolute correctness values unchanged» | Удалить (см. §1.3). |
| R12 | P3:64 | «The v0.2 explanation … is not supported» | «The cost-suppression hypothesis is not supported by the wv = 1.0 probe.» |
| R13 | P1:56–58, P1:286–288 | «Run ONCE», «ledger computes … live at every build», «idempotent», «exit 0», «MANIFEST stale vs working tree (fixed by post-reproduce regen + commit)» | CI/CD-лексика. В теле: «thresholds were fixed before any metric computation; deviations were logged.» Механика ledger/manifest — Reproducibility/appendix. |
| R14 | P1:99 | «Real domains are harder: failed-output share is 92% on D1 … and 81% on D2» — рядом с abstract «26–36% floored» | Не ошибка (разные пороги: correctness<0.5 vs =0), но **терминологическая ловушка**: «failed» (corr<0.5) и «floored» (corr=0) нигде явно не разведены в одном месте. Добавить в §2.3: «We distinguish *failed* outputs (correctness < 0.5, used in the fail/pass decomposition) from *floored* outputs (correctness = 0, i.e. MASE ≥ 1).» |
| R15 | все | «bit-for-bit» (16× в P1 tex) | Оставить максимум 1–2 раза в Reproducibility; в Results → «agree exactly» / «to numerical precision». Для float-сравнений «bit-for-bit» к тому же технически сильнее, чем подтверждено (1.4e-17 ≠ bit-for-bit): использовать «agree to within 1e-16». |

---

## 3. P1 — Abstract quality (per paper)

### P1 (475 слов, один абзац)
- **Не self-contained**: verifier («boundedness and inter-tool agreement») определяется только в третьем предложении, после того как уже даны r = −0.306/−0.362. Читатель узнаёт, *что* коррелирует, после цифр. Переставить: определение конструкции → метрика → результат.
- **Перегруз**: 8 пар CI/± в абстракте (mean-of-per-seed bounds + pooled cluster CI для обоих доменов). Для абстракта достаточно r ± SD и одного предложения «dependence-correct cluster CIs exclude zero». Estimand-различия — в тело (они там уже есть).
- **Internal-лексика**: «shipped pipeline», «bit-for-bit», «verdict INVERSION-NOT-REPLICATED» — убрать (verdict-код можно заменить прозой: «the inversion did not replicate»).
- **Длина**: 475 слов → цель ≤250. Резать: историю invariant control до 1 предложения; «These are score diagnostics; the loss … was not evaluated here» дублирует второе предложение — оставить один раз.
- **Числа согласованы с телом**: −0.306/−0.362, +0.262/+0.003, −0.158, +0.589/+0.943, −0.007±0.037, 26–36%, 77–94%, 2/6, 4/6, 3/6+1 — все проверены против §3.1/§3.5/§3.6, расхождений нет. ✓
- Структура: неструктурированный, но логика (механизм → результат → скоуп → контрпример) есть; после сокращения будет читаться.

### P2 (511 слов, два абзаца + keywords)
- **P0 фактическая ошибка (P2:8)**: «NL-ts fails catastrophically (NL held-out, timeseries: arithmetic mean over seeds 39.86, geometric mean 28.38, spread 7.8-70.1; **irregular 26.35, tabular 38.55**)». Числа верны, но подача сливает три модальности в одну скобку после «NL-ts», так что «irregular 26.35, tabular 38.55» читаются как продолжение timeseries-предложения. Хуже: **39.86 — это mean-of-ratios, а арифметическое среднее per-seed ratio (70.1+41.7+7.8)/3 = 39.87 ≈ 39.86 ✓**, но в §3.1 (P2:87) таблица даёт eq/sp = 39.86 как 40.376/0.971 = **41.05** (ratio-of-means). Абстракт и таблица используют разные агрегации без пометки в абстракте. Исправление: «NL held-out fails on every modality (mean-of-per-seed-ratios: timeseries 39.9, irregular 26.4, tabular 38.6)» и сноска о mean-of-ratios vs ratio-of-means (уже есть в §3.3 — продублировать маркер в Table 1).
- **Не self-contained**: G0v2/G0v3, joint_eq, eq/sp, cf/eq, SW/AR/NL, ts/irr — все внутренние имена без определений. Абстракт должен быть понятен без §2. Минимум: «a jointly trained model (joint_eq) … a per-family specialist … three synthetic families (autoregressive, switching, nonlinear)».
- **Перегруз цифрами**: 5.6–19.2%, 0.948–1.043, 1.03–1.21, 1.593, 1.885, 1.8–305x, 1.01–1.99x, 0/4, 4/4 — абстракт читается как results-таблица. Оставить: criterion-flip (главной результат), 39.9 NL failure, 1.01–1.99x honest gap, 0/4 real-data. Остальное — в тело.
- **«The key honest caveat»** — lab-note/self-praise регистр → «Crucially, …».
- Keywords-строка есть (хорошо для TMLR); P1/P3 keywords нет — добавить.
- Числа против тела: 0.0085/0.0139/0.0100 ✓ (§4.3), 1.593 ✓, t-CI 3/4 ✓, Tecator Δ −0.416 CI [−0.765,+0.232] ✓. Кроме агрегационной неоднозначности выше — расхождений нет.

### P3 (267 слов)
- Лучший абстракт из трёх: проблема → дизайн → два канала → цифры → вердикт. Self-contained на 80%.
- **Не определены в абстракте**: «wv = 0» (вес верификатора в reward), «Δcorr» (delta чего против чего), «signed … baseline». Первое употребление «the signed wv = 0 baseline» — жаргон. → «a cost-only baseline policy (verifier weight zero)».
- «roughly 50× below the pre-registered δ = +0.02» — арифметика верна (0.02/0.0004 = 50) ✓; но «50× below» стилистически спорно (см. §6 G7).
- «P3-INCONCLUSIVE» — внутренний verdict-код в абстракте; для workshop лучше прозой: «inconclusive: empirically redundant in this pool, not proven universally».
- Числа согласованы: +0.908±0.008, +0.0004, +0.065, +0.0145, 2.09/2.12/24, +0.802/+0.928, +0.023/+0.002/+0.021, +0.0018 — все проверены против Outcome/Reason for Failure ✓.
- 900 eval tasks = 300×3 ✓ (6 families × 50 eval × 3 seeds = 900 ✓).

---

## 4. P0/P1 — Фактические и числовые дефекты (пережили 6 волн ревью)

| # | Sev | file:line | Дефект | Fix |
|---|---|---|---|---|
| F1 | **P0** | P2:234 | «The ridge in Table 5 is target-trained (**fit on the evaluated answers**)» — прямое противоречие P2:221: «The ridge comparator is trained on the **target** table's **train split**». «Fit on the evaluated answers» = oracle на test; это другой baseline. Рецензент поймает мгновенно. | → «The ridge in Table 5 is trained on the target table's training split (disjoint from the test rows); it beats naive …» |
| F2 | **P1** | P2:128 | «ratio-of-means gives … tabular split0: **537** vs 484; split2: **285** vs 324» — из Table 3: split0 7.931/0.015 = 528.7; split2 1.947/0.007 = 278.1. Ни 537, ни 285 не воспроизводятся из опубликованных округлённых значений (могут быть верны на полных данных, но читатель проверяет по таблице). | Пересчитать из неокруглённых значений и дать точные цифры, либо пометить «computed on unrounded values; table entries are rounded». |
| F3 | **P1** | P2:87 vs P2:90 | Table 1 eq/sp (39.86 для NL) — ratio-of-means (40.376/0.971=41.05? нет: 39.86 — mean-of-ratios per §3.3), а строки таблицы — means over seeds. Колонка «eq/sp ratio» смешивает агрегации без маркера в самой таблице. | Добавить в caption Table 1–3: «eq/sp = mean over seeds of per-seed ratios (mean-of-ratios); row entries are means of rel-MSE. The two aggregations differ; see §3.3.» |
| F4 | **P1** | P1:85/139 vs P1:101 | Estimand-ноты корректны, но Table 1 «Mean per-seed bootstrap bounds» [−0.432,−0.188] и pooled [−0.362,−0.250] соседствуют без визуального разделения; в абстракте оба подаются как «CI». Уже частично исправлено в v0.4.5 — довести: в абстракте только один интервал на домен. | См. §3 P1-abstract. |
| F5 | **P1** | P1:253 | «M4 … gains +0.0480 … adding V-slots gains only +0.00136» vs P1:298 status «M4 +0.0480 verifier-free vs +0.04936 V-arm»: 0.04936−0.0480=0.00136 ✓ согласовано, но в теле §5.7 цифры даны без указания, что это Δcorrectness против probe-only, а status — против другой базы. Единицы сравнения развести явно. | В §5.7 определить базу один раз: «over the probe-only policy at matched cost». |
| F6 | **P1** | P3:7 vs P3:43 | Abstract: «Channel 1 yields Δcorr = +0.0004» (wv=0.1); тело: «pooled means +0.0002 / +0.0004 / +0.0002 for wv = 0.05/0.1/0.2». Согласовано ✓, но абстракт не говорит, что 0.0004 — именно wv=0.1; в Problem (P3:13) сказано «(pooled, wv = 0.1, 3 seeds)». Добавить «(wv = 0.1)» в абстракт для self-containedness. | мелкая правка |
| F7 | **P1** | P1:215 vs P1:294 | X8: «×100 inverts hospital/nn5/**fred** (H_scale_rev met)» (§7) vs §3.6 «the prespecified drop test passed for hospital and nn5 … fred_md … is **not part of that confirmatory contrast**». §7 приписывает fred confirmatory-статус, §3.6 явно отрицает. | §7: «×100 flips hospital/nn5 (confirmatory drop test met) and fred_md (descriptive)». |
| F8 | P2 | P1:24 vs P1:141 | Contribution 3: «3/5 seeds < 0» для V_phys_I; §3.3 per-seed [+0.053, −0.015, −0.021, +0.004, −0.058] → отрицательных 3 ✓. ОК. | — |
| F9 | **P1** | P2:254 | «an honest 350/50 split on AR gives sp/ridge **1.59** … (1.89 in the X2 probe)» vs §4.3 (P2:201) «1.593 … earlier X2 probe value 1.885». Округления 1.59/1.593 и 1.89/1.885 гуляют по тексту. | Унифицировать: 1.593 и 1.885 везде (или 1.59/1.89 везде). |
| F10 | P2 | P3:62 | «oracle 0.510, gap 0.042»: 0.510−0.4684=0.0416≈0.042 ✓. «86%» = 0.802/0.928 = 0.864 ✓ с оговоркой ratio-of-correlations ✓. ОК. | — |

---

## 5. P1 — Section flow, redundancy, page budget

### P1 (22 стр. TMLR; ~11.0k слов)
TMLR не имеет жёсткого лимита, но 22 стр. с 40% веса на Results, нашпигованными audit-trail, — редакционный риск («scope creep», «lab notebook»). Целевой корпус **~14–16 стр. + appendix**.

Распределение слов: Intro 700 (6%), Setup 1431 (13%), **Results 4438 (40%)**, Related 788 (7%), **Limitations 1158 (11%)**, **Adversarial appendix 857 (8%)**, **Reproducibility 1172 (11%)**.

План сокращений (по убыванию выгоды):
1. **§6 «Adversarial appendix (summary)» (857 слов) → целиком в artifact appendix.** −1.5–2 стр. В теле оставить falsification conditions + «what we did not do» (~200 слов) как подраздел Discussion/Limitations.
2. **§3.4 (160 слов + ledger-статус) → в Reproducibility.** −0.5 стр.
3. **§3.1 overlap-абзац (P1:103, ~330 слов) → сжать до ~120** (факт 20.4%, impact −0.017, X10-robustness 1 предложение); история бага/версии/пути → appendix. −0.5 стр.
4. **§3.3 (833 слова)**: абзац «Corrected rerun in the shipped pipeline» (P1:141, ~280 слов) → appendix, в теле 2 предложения. «What happened» + «Consequences» сжать на треть (повторяют §2.2 audit correction и Contribution 3). −0.7 стр.
5. **§3.5 (936 слов)**: per-family G8-строки таблицы (AR/ODE/GP/SCM/NL/SW, 6 строк) → appendix; в теле pooled G8 + D1/D2 + 6 Monash. «Unifying reading» — сильный абзац, оставить, но убрать parent-provenance. −0.5 стр.
6. **§3.6 (1366 слов — самый длинный подраздел)**: Caveats (a)–(e) + X8-пересказ (~450 слов) дублируют §5 item 9 почти дословно. Оставить X8-результат в одном месте (лучше §3.6 как результат, в §5 — ссылка). −0.7 стр.
7. **§5 Limitations (1158 слов, 12 пунктов)**: items 7 (expansion M1/M4/Q2, ~230 слов) и 10 (device dependence, ~180 слов) → appendix; item 9 сжать (дубль §3.6); item 11 (no-trading-utility) сжать до 2 предложений. Цель ~600 слов. −1 стр.
8. **§7 Reproducibility (1172 слова)**: audit-artifact списки (P1:289–295) → artifact; оставить environment/seeds/commands/raw-data/protocols ~400 слов. −1 стр.
9. **Дубли сквозные**: «heavy flooring is not sufficient» — 5× (abstract, §1, §3.6, §5.9, §6); «boundary claim withdrawn» — 6×; «bit-for-bit» — 16× в tex. Каждое утверждение — один раз в основном месте + ссылки.
10. **Порядок**: §2.4 (audit protocol, methods contribution) стоит до Results — правильно для TMLR. Но §3.5/§3.6 (metric sensitivity, external replication) логически важнее §3.3 (failed control): рассмотреть порядок 3.1 → 3.2 → metric sensitivity → external → boundary control → per-tool. Не обязательно, но улучшает нарратив «claim → scope → boundary».
11. **Заголовки с версиями** («3.3 … (v0.3 rewrite)», «3.5 … (v0.3, audit X1 P0-2)», «3.6 … (v0.4, X7)») — убрать все (P0 анонимность + регистр).

Итог: ~−5.5–6 стр. → **16 стр. корпуса**; с appendix-переносами audit-трейла — комфортный TMLR-объём.

### P2 (12 стр.; ~6.7k слов)
- Структура хорошая: Setup → Results → Tabular check → Related → Limitations → Repro.
- **§4.5 (1041 слово)** — самый тяжёлый подраздел; три слоя «Direction / Seed-0 intervals / Pre-registered hypotheses» + Tecator-bootstrap история (~350 слов про boot_ratio tail fractions, Holm-on-tail-fractions, critic CI) → сжать: определить Δ, дать 4 CI, сказать «Tecator row-clustered CI includes zero; naive pooling is descriptive only». Механику tail-fractions → appendix. −0.7 стр.
- **§3.7 item 4 дублирует §3.1** (threshold-inside-t-CI + cf/eq 0.948–1.043 слово в слово). Оставить в §3.1, в §3.7 — ссылка. −0.2 стр.
- **§4.3 item 3** (три ridge-сценария + stale 4.14) — полезно, но 1133 chars на один item; сжать до ~600, таблицей «ridge variant / training data / role».
- Абстракт 511 слов → ≤250 (см. §3).
- Related work 221 слово — тонковато для TMLR; добавить 2–3 предложения про multi-task pretraining literature (не обязательно новые ссылки, но позиционирование).
- Итог: ~10–11 стр. — нормально для TMLR.

### P3 (5 стр. ICLR-style; лимит 8)
- Запас 3 стр. — **не нужно расширять ради объёма**; текущая плотность хорошая.
- Структура ICBINB (Problem → Solution → Outcome → Reason for Failure → Lessons) соблюдена ✓.
- «Lessons + Reproducibility» — объединённый заголовок скрывает обязательный LLM-disclosure; сделать отдельными секциями (Reproducibility, LLM-Usage Disclosure) — уже есть подзаголовки, поднять уровень.
- Reason for Failure: три абзаца по 1000–1500 chars каждый — разбить на подпункты (Family-prior redundancy / No conversion / Resolution limits) для сканируемости.
- Единственный содержательный пробел: нет ни одной фигуры. Для workshop 5 стр. допустимо, но forest/λ-sweep plot усилил бы Outcome; есть бюджет.
- **Venue-риск (из facts-файла)**: ICBINB@ICLR 2027 CFP ещё не опубликован (acceptance 29.11.2026); LLM-focus 2026 — риск mismatch для классического стека. В сабмите подчеркнуть agentic/tool-orchestration framing (уже есть в Problem) и добавить явную связь к LLM-системам в Lessons.

---

## 6. P1/P2 — Top-20 EN grammar/style issues (file:line → fix)

| # | Sev | file:line | Issue | Fix |
|---|---|---|---|---|
| G1 | P1 | P1:9 | Абстракт: «We compare *fixed* tool outputs … and ask whether a cheap label-free score tracks their accuracy; we do not evaluate the loss of selecting a solver by that score.» — 3 оговорки в первых 2 предложениях; defensive stacking | Одно скоуп-предложение в конце абстракта; начать с феномена |
| G2 | P1 | P1:17 | «scopes it via correctness-metric sensitivity and a (failed) invariant control» — «scopes it» жаргон; скобки вокруг failed | «delimits the claim through correctness-metric sensitivity and an invariant control that failed its conservation check» |
| G3 | P1 | P1:43 | «This is the cheap verifier class under audit — the construction a practitioner would deploy when labels are unavailable.» — «under audit» lab-note | «This is the cheap verifier class we study: the construction a practitioner would deploy when labels are unavailable.» |
| G4 | P1 | P1:99 | «more mass at the correctness floor, which is where the clipped metric creates the inversion» — «creates the inversion» причинно сильнее, чем позволено дизайном (correlational) | «which is where the clipped metric's negative association arises» |
| G5 | P1 | P1:124 | «The verifier thus ranks outputs by *plausibility of failure*, inverting the intended selection.» — «ranks … inverting the intended selection» selection-claim, запрещённый собственным скоупом (Pearson ≠ ranking, §5.12) | «The verifier's score is therefore higher for plausible-but-wrong outputs, inverting the intended score–accuracy association.» |
| G6 | P1 | P1:211 | «the agreement term is effectively dead» — разговорное | «the agreement term is effectively inactive (saturated)» |
| G7 | P1 | P3:7,13 | «roughly 50× below the pre-registered δ» — «50× below» неоднозначно (below zero? в 50 раз меньше?) | «roughly 1/50 of the pre-registered threshold δ = 0.02» |
| G8 | P1 | P2:8 | «The key honest caveat:» — self-praise регистр | «Crucially,» |
| G9 | P1 | P2:16 | «constructively destroyed the ICL signal» — «constructively» не то слово (означает «конструктивно/по построению»?) | «effectively destroyed the in-context-learning signal» |
| G10 | P1 | P2:94 | «This is not a victory over an honest baseline» — разговорное «victory» | «This does not demonstrate an advantage over an honest baseline» |
| G11 | P1 | P2:130 | «Even with fewshot, joint_eq_fewshot never approaches specialist_C (0.007-0.051).» — «approaches» + числа в скобках без единиц | «Even with 16 support examples, joint_eq_fewshot remains far above the specialist (rel-MSE 0.007–0.051).» |
| G12 | P1 | P1:56 | «CI-overlap comparisons between arms are therefore not valid significance tests» — хорошо, но «All ± values are **population** standard deviations … (ddof=0)» — ddof жаргон в основном тексте | «population standard deviations (divisor n, not n−1)»; ddof — в Reproducibility |
| G13 | P1 | P3:56 | «economically the channel loses to the cost-only policy at every λ» — «economically … loses» разговорно | «at every λ the channel is dominated once full scoring cost is included» — но осторожно: «dominated» только по cost-quality; точнее «the cost-only policy achieves lower total cost at every λ, with quality differences below δ» |
| G14 | P1 | P1:19 | «preferred the structurally violating solution (lower residual) in 83% of 64 matched comparisons when a structural identity is penalized rather than hard-wired into the architecture — a fraction of matched pairs, not a correlation coefficient; a lexicographic admissibility gate restores correct selection.» — 63-словное предложение с тремя оговорками | Разбить: «… in 83% of 64 matched comparisons (a share of pairs, not a correlation). A lexicographic admissibility gate restores correct selection.» |
| G15 | P2 | P2:63 | «but by the code it is an **MSE-ratio**» — «by the code» калька | «as implemented, it is an MSE ratio» |
| G16 | P2 | P1:33 | «exchange priority binance > bybit > okx» — «>» как prose | «exchange priority: Binance, then Bybit, then OKX» (и capitalized имена бирж) |
| G17 | P2 | P2:221 | «boston (OpenML 531, 506 x 11, target MEDV)» — строчные имена датасетов вперемешку с lowercase-кодом; «x» вместо × | «Boston (OpenML 531; 506 rows × 11 features; target MEDV)» — и единый стиль для всех четырёх |
| G18 | P2 | P3:15 | «tool costs are fixed values matching latency order (core_icl 1, knn 2, ridge 2, gp 6, arima 5, ode_solver 8 ms)» — «matching latency order» при значениях 1,2,2,6,5,8: порядок не монотонен (gp 6 > arima 5, но gp раньше в списке) — либо список не по порядку, либо «order» неточен | «tool costs are fixed proxies for latency (in ms): core_icl 1, knn 2, ridge 2, arima 5, gp 6, ode_solver 8» |
| G19 | P2 | P1:256 | «the gate margin should be re-checked — shipped margins are large … but this is an assumption, not a verified guarantee» — 90-словное предложение | Разбить на 2–3; «this is an assumption, not a verified guarantee» → «we have not verified this on CPU-only hardware» |
| G20 | P2 | все | Непоследовательные тире/дефисы в числовых диапазонах: «1.8-305x», «26–36%», «0.948-1.043» — mix of hyphen/en-dash; «x» vs «×» для кратности | Единый стиль: en-dash для диапазонов (1.8–305×), × для кратности; конвертер уже мапит ×, но в md-источнике унифицировать |

Бонус (P2): P1:223 «Let's Verify Step by Step (Lightman et al. 2023…)» — название работы без кавычек/italic сливается с prose; оформить *Let's Verify Step by Step*. P2:240 «TabPFN-3.5 to 100M+ [verified: corpus]» — «100M+» rows без единицы в том же предложении.

---

## 7. P1/P2 — Caption quality

### Figures (P1; единственный файл с фигурами)
Все 7 подписей заданы в `paper/latex/build_latex.py` FIGMAP и рендерятся как есть:

| Figure | Текущая подпись | Проблема | Предлагаемая self-contained подпись |
|---|---|---|---|
| fig1_D1_forest | «D1 per-seed forest (prices)» | D1 не определён в caption; «forest» жаргон без «plot»; нет estimand | «Per-seed verifier–correctness Pearson correlations on D1 (daily closes of 53 crypto assets), with 95% task-bootstrap CIs. All five seeds exclude zero.» |
| fig1_D2_forest | «D2 per-seed forest (simulated)» | то же | «Per-seed correlations on D2 (Lotka–Volterra trajectories), with 95% task-bootstrap CIs.» |
| fig3_D2_arms | «D2 verifier arms» | «arms» не определён; WITHDRAWN-аннотация только в тексте | «Verifier–correctness correlations for all D2 verifier variants. V_phys(H) (non-conserved quantity; original, withdrawn) vs V_phys(I) (true first integral; corrected, null). Bounds are means of per-seed bootstrap endpoints.» |
| fig4_X7_forest | «X7 Monash forest» | **X7 — внутренний audit-ID в подписи сабмита** | «External replication on six Monash datasets: per-dataset correlations with series-cluster 95% CIs; Holm-adjusted significance markers (inversion direction).» |
| fig5_metric_sensitivity | «Metric sensitivity» | ничего не говорит | «Verifier–correctness correlation under three correctness treatments (clipped, unclipped full-range, non-floored subset) on the six Monash datasets.» |
| fig6_X8_scale_sweep | «X8 scale sweep» | внутренний ID | «Controlled scale intervention: the same Monash series rescaled ×0.01/×1/×100; clipped-metric correlation per dataset and scale.» |
| fig7_X2_ts_sensitivity | «X2 ts sensitivity» | внутренний ID; **fig7 не referenced в теле P1** (только в status-футере) и относится к P2-эксперименту (RevIN) | Либо убрать fig7 из P1 (он про P2 NL/RevIN — чужой эксперимент), либо перенести в P2 с подписью «RevIN normalization probe on NL timeseries: rel-MSE before/after, four seeds.» |

**P0 structural (рендер):**
- **fig2 (per-tool) отсутствует в FIGMAP** — в P1:109 текст ссылается «(mean across 5 seeds; Figure 2)», но Figure 2 в PDF — это fig3_D2_arms (вторая включённая фигура после двух fig1). Все внутритекстовые «Figure N» смещены относительно фактического порядка float'ов. Проверено: includegraphics порядок = fig1_D1, fig1_D2, fig3_D2, fig4, fig5, fig6, fig7; ссылок на fig2/fig3_D1 в FIGMAP нет, хотя `fig2_D1_pertools.svg`, `fig2_D2_pertools.svg`, `fig3_D1_arms.svg` существуют в figures/. **Fix**: добавить fig2_D1/fig2_D2/fig3_D1 в FIGMAP, использовать `\ref{fig:...}` вместо хардкода «Figure N» в md (конвертер должен подставлять номера), пересобрать и сверить каждую ссылку.
- Подписи fig1_D1/fig1_D2 обе рендерятся как «Figure 1»/«Figure 2» (два float'а) — текст «Figure 1» имеет в виду обе панели. Рассмотреть subfigure (a)/(b).

### Tables
- P1 Table 1/2/3/4 captions содержат artifact-пути и version-маркеры (см. §1.1) — переписать по образцам там. Estimand-ноты (mean-of-bounds vs pooled CI; Holm direction; p=0.000 meaning) — **хорошие**, сохранить содержание, убрать provenance.
- P1:164,188 — безымянные «*Source: …*» вместо «Table N» — таблицы §3.5 не пронумерованы (две таблицы без номеров между Table 4 и Table 5). Пронумеровать сквозняком.
- P2 Tables 1–5: captions короткие и в целом self-contained («Mean rel-MSE over 3 seeds, timeseries»), но (а) source-пути убрать, (б) добавить маркер агрегации eq/sp (F3), (в) Table 5 «bold = row minimum» — хорошо; «ridge = target-trained ridge» — определить «trained on the target table's training split» (иначе путается с oracle, F1).
- P3 Table 1: caption хороший (определяет subset, wv, estimand в source-ноте); убрать `src/p3_run_p3.py`. Table 2: «Δ vs trained wv = 0 (0.4452)» — определить wv в caption или ссылке; «cost (chosen-only)» — раскрыть «cost of the selected tool only, excluding scoring of all candidates».
- **Неопределённые аббревиатуры в captions/tables**: MASE (нигде в трёх статьях не раскрыт как Mean Absolute Scaled Error — P1:31 «scaled by the naive-forecast error» описывает, но не называет; P2:63 явно противопоставляет rel-MSE «classical MASE» без раскрытия; P3:15 использует без раскрытия) — **P1, добавить при первом употреблении в каждой статье**. Также: DGP (P2:165), RevIN (P2:165), LODO (P2:30 — раскрыто «leave-one-dataset-out» ✓ в §4.5, но в Intro аббревиатура раньше раскрытия), ICL (P2:18 — не раскрыт; P1:31 раскрыт ✓), UNK (P2:40 — «learned UNK» без раскрытия «unknown-family token»), MC (P2:211 «Monte Carlo» ✓ рядом), MDE (P3:25 — раскрыто «minimum detectable effect» ✓), SCM (P1:31 ✓), RK45 (P1:35 — не раскрыт, но стандартный термин, допустимо), MPS (P1:256 — не раскрыт «Metal Performance Shaders»; для EN-аудитории добавить).

---

## 8. Приоритетный чек-лист перед сабмитом

**P0 (блокирует):**
1. Вычистить internal-artifact ссылки из тела всех трёх (инвентаризация §1); перепроверять на **сгенерированных .tex**, не на md (banner-stripping ≠ body cleaning).
2. Убрать все version-строки v0.\* из тела P1 (60 вхождений в tex) и заголовков разделов.
3. Убрать `~/lqm-prototype`, `lqm-evidence`, commit `19facf1`, «Russian source of record» note (P2:285) — de-anonymization vectors.
4. F1: ridge «fit on the evaluated answers» (P2:234) — фактическое противоречие.
5. F7: fred_md confirmatory-status (§7 vs §3.6 P1).
6. Figure numbering: fig2 отсутствует, fig7 orphan, хардкод «Figure N» (P1 рендер).
7. MASE раскрыть в каждой статье; G8/LODO/RevIN/DGP/UNK/ICL — при первом употреблении.
8. P3: убедиться, что `audits/` путь (P3:86) и `src/p3_run_p3.py::train_policy` (P3:64) убраны — ICBINB double-blind строгий.

**P1 (качество):**
9. Абстракты: P1 ≤250 слов, P2 ≤250 + исправить NL-агрегацию, P3 — определить wv/Δ.
10. P1 page budget: §6 целиком, §3.4, audit-хвосты §3.1/3.3/3.5/3.6, §5 items 7/10 → appendix (план §5).
11. F2/F3/F9: числовые несогласованности P2.
12. Lab-note регистр: переписки R1–R15 (§2).
13. Captions: переписать все 7 figure captions + table captions (§7).
14. TMLR: добавить keywords в P1/P3; P2 related work расширить.

**P2 (полировка):**
15. Top-20 grammar fixes (§6).
16. Унифицировать диапазоны/кратность (en-dash, ×), имена датасетов/бирж.
17. P3: разбить Reason for Failure на подпункты; рассмотреть 1 фигуру (бюджет позволяет).
18. Venue: мониторить ICBINB@ICLR 2027 acceptance 29.11.2026 (facts-файл); при выходе CFP — перепроверить формат и LLM-disclosure требования.

---

*Отчёт подготовлен без изменения файлов репозитория (кроме данного файла). Все file:line проверены против текущих версий P1-draft.md (v0.4.6), P2-draft-en.md (v0.4.4), P3-icbinb-en.md (v0.4.4) и сгенерированных latex/{p1,p2,p3}/*_body.tex.*
