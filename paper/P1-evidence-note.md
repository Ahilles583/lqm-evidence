# P1 — Evidence Note: Verifier inversion replicates on real numerical domains

> **⚠️ HISTORICAL / SUPERSEDED (2026-11-20, Astra full-review wave, P1-11).** Эта записка сохранена как исторический документ упаковки от 2026-11-17 и НЕ является текущим источником claims. §2 (boundary claim, H как инвариант, r = +0.188) **ОТОЗВАН**: величина H не сохраняется системой (дрейф 2.47 ± 0.05 support-std), ledger C5 = refuted/withdrawn; корректный первый интеграл даёт V_phys_I = −0.0074 ± 0.0366 (null). Актуальные формулировки — `paper/P1-draft.md` v0.4.6 (§3.3, §3.6: инверсия НЕ универсальна на Monash, 2/6; Pearson ≠ ранжирование) и `results/p1/claim_ledger.json`. Числа D1/D2 (§1) и learnability (§3) подтверждены повторными аудитами и остаются в силе.

Дата: 2026-11-17. Статус: evidence note для packaging статьи P1 (TMLR). Все числа — из предрегистрированного прогона `~/lqm-prototype/results/p1_replication/` ($0, локально), вердикт **P1-CLAIM-HOLDS**, claim ledger 8/8 артефактов на месте, независимый пересчёт бит-в-бит.

## 1. Claim (scoped)

Верификаторы «old-class» (boundedness + inter-tool agreement, без структурного знания домена) для числовых решателей **систематически инвертированы**: corr(verifier score, correctness) < 0. Эффект:
- **синтетика (G8, 6 семейств):** r = −0.158 ± 0.029, 3/3 сида;
- **реальные дневные close 53 крипто-активов (D1):** r = **−0.306 ± 0.067**, 5/5 сидов; primary — pooled asset-cluster CI [−0.362, −0.250] (X1); seed-sensitivity mean-of-bounds [−0.432, −0.188] — вторичный диапазон, не CI (W3 D3); per-seed task-bootstrap и asset-cluster интервалы см. `results/p1/replication.json`;
- **реальные Lotka–Volterra траектории (D2, RK45 rtol=1e-9, шум N(0,0.02)):** r = **−0.362 ± 0.054**, 5/5 сидов; primary pooled asset-cluster CI [−0.400, −0.323]; seed-sensitivity mean-of-bounds [−0.445, −0.275] — вторичный диапазон (W3 D3).

Инверсия на реальных доменах **сильнее** синтетики. Механизм «confident-wrong»: |r_fail| > |r_pass| (D1 −0.188/−0.080; D2 −0.166/−0.140).

## 2. Граница эффекта (boundary claim)

На D2 **physical-invariant verifier** (дрейф интеграла движения LV H = b·prey − ln prey + a·pred − ln pred) даёт **r = +0.188 ± 0.022** — положительный там, где old-class инвертирован. Инверсия — свойство верификаторов **без структурного знания домена**, не данных. (V_phys использует oracle-predator и истинные a,b — верхняя граница подхода, disclosed.)

## 3. Learnability

Learned MLP-verifier на нециклических признаках (без correctness/qy в фичах): D1 **+0.589 ± 0.072**, D2 **+0.943 ± 0.014**. Инверсия old-class не означает «верификация невозможна» — означает «наивные верификаторы контрпродуктивны».

## 4. Per-tool структура (D2, seed0)

| tool | r(V_old_real, correctness) |
|---|---|
| lv_solver («правильный» для LV) | **+0.206** |
| gp | −0.019 |
| arima | −0.262 |
| knn | −0.350 |
| ridge | −0.376 |
| ode_solver (logistic surrogate) | **−0.462** |

Agreement-верификатор вознаграждает consensus неправильных тулзов; единственный структурно-правильный тулз — положительный. Доля failed-выходов: D1 92%, D2 81% (реальные домены сложнее синтетики → инверсия сильнее).

## 5. Методологический вклад (verifier-audit протокол)

1. Предрегистрация ДО сбора (protocol.md, deviations-лог до метрик).
2. Декомпозиция corr на fail/pass подвыборки (механизм).
3. Per-tool корреляции (структура эффекта).
4. Инвариант-контроль (V_phys) как boundary-тест.
5. Task-cluster и asset-cluster bootstrap (2000 реп).
6. Независимый пересчёт headline-чисел из сырых preds (совпадение бит-в-бит).
7. Claim ledger: каждый claim → {артефакт+SHA, скрипт, строка протокола}.

## 6. Связь с P3 (redundancy)

Инверсия old-class + положительный learned verifier + Δrouting +0.0004 (G8-usefulness NO-GO) → «verifier predictiveness ≠ routing utility»: даже хороший верификатор не улучшает routing, если тулз-пул вырожден. P1 и P3 — одна история с двух сторон.

## 7. Limitations (в статью)

- D1: 53 актива (пробелы данных, deviations), перекрывающиеся окна; рыночный фактор → asset-cluster CI приведён.
- D2: LV — математическая система, не природные данные; V_phys oracle-компонент.
- core_icl исключён ($0, нет претрейна на реальных доменах) — 5 классических тулзов + lv_solver.
- correctness = clip(1−MASE) — сопоставимо с G8/B3, но не direction-accuracy.
- Один класс инварианта (LV H); обобщение на другие conservation laws — future work.

## 8. Артефакты (воспроизводимость)

`results/p1_replication/`: protocol.md (предрегистрация + deviations), collect_real.py (26s), run_replication.py (28s, Run ONCE), preds_real.json (22 MB сырых предсказаний), replication.json (метрики+вердикт), build_claim_ledger.py → claim_ledger.json (8 claims, SHA артефактов, independent recheck match=true), RESULTS.md, collect.log, replicate.log.
Бейзлайн-синтетика: `results/g8_verifiers.json`, `results/G8-protocol.md`, `src/g8_verifiers.py:69–81`.

## 9. Позиционирование для TMLR

- Критерий TMLR «claims supported by evidence» выполнен: предрегистрация, 5 сидов, CI∌0, независимый пересчёт, claim ledger.
- Negative/discovery result + methods-вклад (audit-протокол) + boundary — ровно тот тип, который TMLR сертифицирует без significance-гейта.
- Related work: RLVR (verifier design), numerical tool orchestration (ToolBench/BFCL), calibration (Guo 2017), conformal (Barber 2022) — инверсия old-class верификаторов для числовых решателей в литературе не описана (проверить при packaging: survey RLVR verifiers 2024–2026).