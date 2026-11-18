# Родительская независимая ревизия находок X1 и X3 (2026-11-18)

Проверка load-bearing claims критиков GLM-батча родителем — собственной реализацией, без импорта кода детей/пайплайна (формулы выведены заново из чтения `src/`). Python: `/Users/sergeiklishin/lqm-prototype/.venv/bin/python` (numpy/scipy).

## X1 P0-1 — V_phys построен на не-инварианте (C5 / Contribution 3): ПОДТВЕРЖДЕНО

Система `make_d2_task`: x'=a·x−b·x·y, y'=−c·y+d·x·y, c=0.8, d=0.4.
- Истинный интеграл **I = d·x − c·ln x + b·y − a·ln y** (dI/dt сокращается тождественно).
- Кодовый **H = b·x − ln x + a·y − ln y** (`p1_run_replication.py:76`) — НЕ сохраняется этой системой.

Мой пересчёт (`audits/parent_x1_vphys_check.py` → `.json`, `.log`), 5 сидов, mean±std:

| Величина | Значение |
|---|---|
| drift H вдоль истинных траекторий (support-std units) | **2.47 ± 0.05** |
| drift I (истинный интеграл) | **0.0006 ± 0.0000** |
| V_phys(H) vs clipped corr — «бумажный» | +0.1876 ± 0.0218 |
| **V_phys(I) vs clipped corr — истинный инвариант** | **−0.0074 ± 0.0366** (3/5 сидов <0) |
| V_phys(H) без нормировки std(H_support) | +0.0854 ± 0.0309 |

Вывод: boundary-claim «V_phys>0 там, где V_old инвертирован» **не воспроизводится** с корректным инвариантом. Нормировка std(H_support) удваивает r (+0.085→+0.188), а H не сохраняется → std — случайная task-level величина. **C5 опровергнут; Contribution 3 и «Musah-convergence» аннулируются.** P1-CLAIM-HOLDS держится только на learnability-пути (дизъюнкция), что черновик не проговаривает.

Расхождение с X1 по абсолютному drift (у X1 8.7σ, у меня 2.47σ) — разная нормировка/усреднение (X1 median 4.7σ); знак и вывод идентичны: H не инвариант, I инвариант. Это не меняет вердикт.

## X1 P0-2 — инверсия зависит от clipped correctness: ПОДТВЕРЖДЕНО

Мой пересчёт V_old (собственная реализация `v_old_real`) vs clipped/unclipped correctness:

| Домен | r(V_old, clipped) | r(V_old, unclipped 1−MASE) | доля corr=0 |
|---|---|---|---|
| D1 | **−0.3062** | **+0.2623** | 0.262 |
| D2 | **−0.3618** | **+0.0034** | 0.361 |

Инверсия существует только в clipped-мире; unclipped знак меняется на D1 и исчезает на D2. «Systematically inverts / stronger on real domains» — свойство клиппинга при 26–36% floored outputs, не доменов. **P0 для framing Abstract/§3.1.** Требуется correctness-sensitivity таблица (clip/unclip/non-floored × D1/D2/G8).

## X3 — reference==tool leak + family-prior доминирование: ПОДТВЕРЖДЕНО

1. **reference_pred == инструмент** (`g8_verifiers.py::reference_pred`): для TIME_FAMS {AR,ODE,SW} возвращает `arima_predict(p=3)`, иначе `ridge_predict`. Мой bit-exact тест на `g8_preds.json` seed0 eval: **300/300** совпадений (atol 1e-10). Признаки `sr`/`|pred−ref|` — идеальные tool-identity флаги. Эффект на pooled r мал (X3 ablation: −0.006), но факт должен быть в §2.2/Limitations (G8 гордится «non-cyclic»).

2. **family-prior предиктор** (константа = train-mean corr по (fam,tool), без instance-знания), мой независимый пересчёт (`audits/parent_x3_family_prior_check.json`), 3 сида AGG:

| Метрика | family-prior (мой) | X3 | V_learn (черновик) |
|---|---|---|---|
| r_within_centered | **0.8023** | 0.802 | 0.928 |
| greedy argmax corr | **0.4471** | 0.4471 | 0.4683 |
| oracle | 0.5103 | 0.5103 | 0.5103 |
| frac best | 0.5122 | 0.512 | 0.571 |

Вывод: **86% within-task «сигнала» V_learn — family-профиль инструментов** (0.802 из 0.928), который политика уже извлекает из task-features (trained wv=0 = 0.4452 ≈ prior 0.4471). Instance-компонент даёт лишь +0.021 argmax-corr. Родительская правка №1 («сигнал верификатора силён и реален») **пере-приписала заслуги**: сильный within-r — это семейственный профиль, не знание верификатора. Интерпретацию §4.1 надо дополнить V-prior таблицей.

## Итог по вердиктам

- **P1:** headline-инверсия (C2/C3/C4/C6) воспроизводится бит-в-бит; **C5 (boundary) опровергнут**; C7 (pre-registration) не доказан mtime; framing метрика-зависим. Вердикт X1 **LIMITED-REWRITE-REQUIRED** — родитель согласен. P1-CLAIM-HOLDS формально держится на learnability, но Contribution 3 и Abstract-overclaim требуют правки до сабмита.
- **P3:** числа и вердикт INCONCLUSIVE корректны; механизм §4.2 («cost-доминирование») неверен — узкое место policy-class collapse к family-prior (X3 wv=1.0 probe: corr не меняется). «Strong verifier r=0.908» — на 98% task-conditioned lookup. P0-блокеров нет, 6 P1-правок.
- **P2:** ожидает финального отчёта X2 (агент ещё работает); промежуточный probe уже подтверждает X4-02 (specialist/ridge held-out test50 = 4.14 → in-sample преимущество исчезает вне выборки).

Артефакты родителя: `audits/parent_x1_vphys_check.{py,json,log}`, `audits/parent_x3_family_prior_check.json`, `audits/parent_x4_d1_overlap_impact.{py,json,log}`, `audits/parent_revision_X4.md`.