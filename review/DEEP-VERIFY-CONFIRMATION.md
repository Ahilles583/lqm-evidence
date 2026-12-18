# DEEP-VERIFY CONFIRMATION — числа R1 и воспроизводимость поставки
Verdict: CONFIRMED WITH RESERVATIONS

Commit: db49c87 | 2026-12-18 | Модель: gpt-6.3-astra | Субагентов: 4

## 1. Скоуп и метод

Проверяю, следуют ли опубликованные оценки и решения из поставленных парных разностей, и что может повторить получатель. Это не новое обучение или независимая выборка. Основа — `protocols/R1-protocol.md:81–82`, `results/r1/r1_result.json → strata`, `data/r1/cache_S*_seed*_d.npz` и `audits/parent_r1_placebo_minus_x.json → strata`. Ни повторного открытия eval, ни правок frozen. В частности, полный `audits/r1_scripts/recheck.py:31–54` требует eval; защищённый запуск, исторический лог и независимый пересчёт по производным не взаимозаменяемы.

Четыре независимых направления: [A — числа](deepverify/confirmation-A.md), [B — метод](deepverify/confirmation-B.md), [C — поставка](deepverify/confirmation-C.md), [D — тексты](deepverify/confirmation-D.md). Далее `V/` = `audits/deepverify_confirmation_scripts/`, `R` = R1 result, `H` = JSON placebo−X выше. Сверяю отчёты с источниками сам; `make reproduce` выполняется в копии без hardlinks (`V/c/run_make.py`), поскольку меняет результаты. Для расчётов используется `/Users/sergeiklishin/lqm-prototype/.venv/bin/python -B` из корня репозитория.

## 2. Таблица проверок

Пересчёт родителем-ассистентом (glm-5.4) — собственной реализацией, без импорта audit-модулей: `audits/deepverify_confirmation_scripts/parent/recompute.py` → `parent/recompute.json`, `parent/recompute.log`; упаковка — `parent/bundle_check.py` → `parent/bundle_check.json`. Вход: `results/r1/r1_result.json` (R), `audits/parent_r1_placebo_minus_x.json` (H), `data/r1/cache_S*_seed*_d.npz` (только `d_X`/`d_placebo`/`clusters` — производные парные разности; eval-сплиты не открывались). Bootstrap: кластерные средние с равным весом кластера, усреднение трёх seed-векторов, PCG64(7103), 10 000 выборок кластеров с возвращением, общий draw для обоих контролей, percentile-квантили α/m (m=2 для S1, m=8 для S2–S4), seeds не ресэмплируются. Make-цели запускались в основном дереве с `PY=/Users/sergeiklishin/lqm-prototype/.venv/bin/python`.

| # | Claim | Метод | Пересчитано | Источник | Статус |
|---|---|---|---|---|---|
| 1 | Δ_X / Δ_placebo, все 8 ячеек | mean of per-seed R.`strata.S.per_seed`; bootstrap по d.npz | S1 +0.004370/+0.004627; S2 −0.006043/−0.003773; S3 +0.008395/+0.008300; S4 +0.006957/+0.007095; max abs err vs R 3.47e-18 | R.`strata.*.delta`; `parent/recompute.json → bootstrap` | OK |
| 2 | 8 CI [L,U] | cluster bootstrap из d.npz, PCG64(7103) | все 16 границ совпали; max abs err 3.47e-18 (S1 X/pl, S2 pl, S3 X/pl, S4 X/pl) | R.`strata.*.{L,U}`; `recompute.json → bootstrap` | OK |
| 3 | Δ_min/Δ_X «1.2–2.3×» | 0.010/Δ, положительные Δ | S1 2.288292, S3 1.191148, S4 1.437376 → 1.2–2.3× | `recompute.json → ratios`; `paper/P1-draft.md:214,397` | OK |
| 4 | Δ_min/Δ_placebo «1.2–2.2×» | 0.010/Δ_placebo | S1 2.161112, S3 1.204852, S4 1.409388 → 1.2–2.2× | `recompute.json → ratios`; `P1:214,397` | OK |
| 5 | Clause «U > 0.010 только S3/S4» | U − 0.010 по 8 ячейкам | S1_X −0.003313, S1_pl −0.003074, S2_X −0.002904, S2_pl −0.005451 (<); S3_X +0.001829, S3_pl +0.001649, S4_X +0.000624, S4_pl +0.000836 (>) | `recompute.json → ci_upper`; `P1:395` | OK |
| 6 | XV−placebo pre-registered = Δ_placebo с L>0 на S1/S3/S4 | R.`delta/L/U.placebo` | S1 +0.004627 [+0.002281, +0.006926]; S3 +0.008300 [+0.005476, +0.011649]; S4 +0.007095 [+0.003543, +0.010836]; L>0 верно на всех трёх | `recompute.json → xv_placebo`; `P1:395`; `protocols/R1-protocol.md:81–82` | OK |
| 7 | Post-hoc placebo−X, seed_mean Δ | mean of per-seed H.`per_seed.*.delta`; альтернативно R.`delta.X − delta.placebo` | S1 −0.000257175, S2 −0.002269430, S3 +0.000095490, S4 −0.000138156; max abs err vs H 0.0 (по per-seed) / 1.30e-18 (по R-агрегату) | `recompute.json → posthoc`; H.`strata.*.seed_mean` | OK |
| 8 | Post-hoc CI = seed-mean of per-seed endpoint pairs | mean of per-seed H.`per_seed.*.ci_lo/ci_hi` | S1 [−0.000782, +0.000270] h=0.000526; S2 [−0.012025, +0.005639] h=0.008832; S3 [−0.000378, +0.000574] h=0.000476; S4 [−0.000994, +0.000706] h=0.000850; max abs err 0.0; все содержат 0 | `recompute.json → posthoc`; `P1:395`; `R1-p1-appD-en.md:16` | OK |
| 9 | Контраст placebo−X = d_X − d_placebo, 12 пар | per-seed R.`X − placebo` vs H.`per_seed.delta` | max abs diff 2.683e-18 (S3/seed0) | `recompute.json → pairs,max_pair_err` | OK |
| 10 | seed_mean endpoints == mean per-seed endpoints | прямое среднее трёх значений | diff = 0.0 по всем 8 концам (4 страты × 2) | `recompute.json → posthoc.*.{err_lo,err_hi}` | OK |
| 11 | INCONCLUSIVE ×4 | правило `protocols/R1-protocol.md:81–82`: PASS iff Δ ≥ 0.010 AND L > 0 для обоих контролей | S1/S2/S3/S4 — ни один контроль не выполняет оба условия → INCONCLUSIVE ×4, совпадает с R.`verdict` | `recompute.json → misc.verdicts`; `run_r1.py:383–396` | OK |
| 12 | Protocol sha256 | sha256(`protocols/R1-protocol.md`) | `5718ffd3b431bccff8cac2776aad01bd50d50c03e74103bbbb56e7ce176bde5c` == R.`protocol_sha256` == MANIFEST:5024 (через spot-проверку 12/12) | `recompute.json → sha`; `MANIFEST:5024` | OK |
| 13 | recheck.log 77 OK = 4×19 + 1 | подсчёт `^OK` и разложение по стратам | 77 уникальных, S1..S4 по 19, protocol-sha 1, `ALL OK`, `RECHECK_EXIT=0` | `audits/r1_scripts/recheck.log`; `recompute.json → misc` | OK |
| 13a | Живой `make r1_recheck` в основном дереве | запуск с PY=venv | exit 0, 77 OK, `ALL OK`; имена OK-строк побайтно == историческому логу | `/tmp/r1_recheck_main.log` vs `recheck.log` | OK |
| 13b | `make verify_manifest` (основное дерево) | запуск с PY=venv | exit 0, «MANIFEST: all OK» (5201 строка) | `/tmp/verify_main.log`; `Makefile:43–45` | OK |
| 13c | `make r1_posthoc_check` | запуск с PY=venv | exit 0, 52 `^OK`, `ALL OK` | `/tmp/r1_posthoc_main.log` | OK |
| 13d | `make reproduce` в изолированной копии | подтверждено по C.`runs.json` (копия без hardlinks, 689 файлов, exit 0, 60.9 c) | exit 0; post-hoc и ledger gate прошли; NOT re-run родителем (см. §4) | `audits/deepverify_confirmation_scripts/c/runs.json → runs.reproduce` | OK (по C) |
| 14 | MANIFEST ≥10 файлов | sha256 12 tracked-файлов vs MANIFEST | 12/12 OK: protocol, r1_result, placebo_minus_x, recheck.log, P1/P2/P3 md, appD, claim_ledger, 3×`latex/main.pdf` | `recompute.json → manifest` | OK |
| 15 | 3 ZIP ~56.8 MB, внутренний MANIFEST, 0 raw FRED, 0 S2 raw | ZipFile + hashlib по каждому члену | 56 793 224 B ×3; 544 члена, 543 записи MANIFEST, 0 mismatch, MANIFEST покрывает всех членов; `data/r1/raw/` — 0 файлов, CSV — 0; S2 raw-кэши (dev/eval/train) — 0; S2 derived (`cache_S2_seed{0,1,2}_d.npz`, `r1_choices_S2_seed*.json`) — 6 файлов; twin `parent_r1_xv_placebo_contrast` — 0; README == репо | `parent/bundle_check.json → zips`; sha256 ZIP: `fa8550aa…`/`15bf6958…`/`fa78f90c…` | OK |
| 16 | Версии P1 v0.4.18 / P2 v0.4.14 / P3 v0.4.16 | шапки md | совпадают; ledger `draft_version` «P1 v0.4.18 / P2 v0.4.14 / P3 v0.4.16» | `bundle_check.json → versions`; `P1:3`, `P2:3`, `P3:3` | OK |
| 17 | appD == P1:380–403 | побайтовое сравнение | True, 13 520 B, sha256 `2696aaf0…be2826` | `bundle_check.json → appD`; `P1:380–403` ↔ `R1-p1-appD-en.md:1–24` | OK |
| 18 | CI caption main = seed-pooled (4 места) | чтение строк | `P1:386` и `appD:7`: полный эталон «single seed-pooled cluster-bootstrap interval — seeds pooled within each cluster, not resampled, conditional on seeds 0/1/2 — not a mean of per-seed endpoint pairs»; `replication:5`: тот же эталон дословно; `P3:150` — сокращённая форма «single seed-pooled cluster-bootstrap intervals, seeds pooled within cluster, not resampled» без слов про conditional/endpoints, инверсии нет | строки указаны слева | OK (P3 кратче — NIT) |
| 18a | Post-hoc caption = seed-mean of per-seed endpoint pairs | чтение строк | `P1:395` и `appD:16`: «two-sided 95% cluster-bootstrap CI, frozen RNG seed 7103, n_boot = 10000, seed-mean of per-seed endpoint pairs»; `P3:159` и `replication:14` — числа без описания способа усреднения | `P1:395`, `appD:16`, `P3:159`, `replication:14` | OK по смыслу (NIT) |
| 19 | Поле `ci_method` отсутствует в H | проверка ключей JSON | ключа нет; метод описан в поле `ci` (строка) и docstring `audits/parent_r1_placebo_minus_x.py:29` «endpoints averaged over seeds 0/1/2 (seed effect not resampled)» | `parent_r1_placebo_minus_x.json` top-level keys; `.py:29` | MINOR (документирование) |
| 20 | Frozen code не менялся после заморозки | `git diff --stat cc7f585..HEAD -- audits/r1_scripts/{run_r1,common,tasks,recheck}.py` | пусто — 4 файла анализа не менялись; НО `deviations.log` (+42) и `run_main_all.sh` (+13/−5) менялись (append-only log + portable-драйвер) | git; briefing §3 | OK для кода; NIT к формулировке briefing |
| 20a | Bootstrap с другим seed не меняет решений | по B.`checks.json` | PCG64(20261218): все 8 интервалов воспроизведены, решения и знаки L/стороны U vs 0.010 не изменились (max сдвиг границы 2.03e-4) | `review/deepverify/confirmation-B.md §3` | OK (по B) |
| 21 | Pooled descriptive | равное среднее 4 Δ | X +0.003419935, placebo +0.004062253 — совпадает с R | `recompute.json → pooled` | OK |
| 21a | Дети A/B/C/D self-report перепроверены | сличение таблиц детей с собственным пересчётом | таблицы A/B/D по headline-числам == родительскому пересчёту (все 8 Δ/L/U, 4 post-hoc, 12 пар, ratios, U-clause, verdict) | `confirmation-A.md §2`, `-B.md §3`, `-D.md §2` | OK |

## 3. Находки

Арбитраж: находки детей сверены с источниками; ниже — только то, что подтверждено родителем (число/строка) и/или переклассифицировано.

### 3.1. Арбитраж находки C-1 — «manifest 4521 missing / recheck fail в изолированной копии» → артефакт изолированного прогона, НЕ дефект поставки

- В основном дереве `make r1_recheck` даёт **exit 0, 77 OK, ALL OK**, имена OK-строк побайтно совпадают с историческим `audits/r1_scripts/recheck.log` (§2, стр. 13a). `make verify_manifest` — exit 0, «MANIFEST: all OK» (13b).
- В копии C PermissionError возник на `data/r1/tasks_S1.json.gz` (`c/r1_recheck.log:18–19`) — этот файл C сам поставил в mode 000, чтобы не открыть eval (`c/run_make.py:46–53`; `runs.json → r1_recheck_mode000`). Это самозащита от нарушения дисциплины, а не дефект поставки. Файл `tasks_S2.json.gz` в tracked-снимке отсутствует вовсе (C §2.1) — то же верно для clean checkout: 77 OK требуют локальные eval-кэши, которые намеренно не поставляются (NC-данные; `Makefile:14–18`). Это задокументированное ограничение (`P1:399`, `DATA-SOURCES.md §6`), а не скрытый дефект.
- «manifest 4521 missing» в копии: MANIFEST содержит 5201 запись, 4521 из них — ignored-пути (raw Binance/CoinMetrics/FRED, S2-кэши), которых нет в git-снимке (`c/package.json → root`; `MANIFEST:294–303`). В основном дереве все 5201 присутствуют и проходят. Значит для получателя ZIP (где MANIFEST внутренний, 543 записи, все OK — §2, стр. 15) дефекта нет; **воспроизводимость `verify_manifest` из чистого git-checkout не подтверждена и не должна была быть подтверждена** — MANIFEST корневой описывает локальное рабочее дерево, а не снимок. Классификация: C-1 — реальное ограничение переносимости корневого MANIFEST (подтверждено), но **не** артефакт поломки поставки; воспроизведение 77 OK из snapshot — INSUFFICIENT EVIDENCE (требует локальных данных). Родителю: в `SUPPLEMENTARY-README.md` явно разделить «public ZIP MANIFEST» и «local full recheck», не чинить добавлением raw.

### 3.2. m5 — отсутствие поля `ci_method` в `parent_r1_placebo_minus_x.json` → MINOR (документирование), числа не затронуты

- Ключа `ci_method` в JSON нет; top-level keys: `kind, rng_seed, n_boot, contrast_definition, ci, source, strata` (§2, стр. 19). Метод описан строкой в поле `ci` («endpoints averaged over seeds 0/1/2 (seed effect not resampled)») и docstring `audits/parent_r1_placebo_minus_x.py:29`.
- Численно: `seed_mean.ci_lo/ci_hi` == mean of per-seed endpoints с diff = 0.0 по всем 8 концам (§2, стр. 10). Caption `P1:395` / `appD:16` «seed-mean of per-seed endpoint pairs» этому соответствует, перепутанных подписей нет. Это дефект документирования (нет машинно-читаемого поля), не дефект чисел. Родителю: добавить `ci_method: "mean-of-per-seed-endpoints"` в JSON.

### 3.3. CI captions — перепутанных подписей нет

- Main (4 места): полный эталон в `P1:386`, `appD:7`, `replication:5`; `P3:150` — сокращённая форма без «conditional on seeds 0/1/2 — not a mean of per-seed endpoint pairs» (NIT). Post-hoc (`P1:395`, `appD:16`) — явно «seed-mean of per-seed endpoint pairs»; `P3:159` и `replication:14` — числа без способа усреднения (NIT). Инверсии нет ни в одном из 6 мест.

### 3.4. Арбитраж детей: что подтверждено, что понижено, что добавлено

| ID | Severity (родитель) | Где | Evidence | Арбитраж |
|---|---|---|---|---|
| P-1 | **MAJOR** | `paper/P1-draft.md:399`, `review/R1-p1-appD-en.md:20`, `review/R1-main-results.md:74` | P1:399 утверждает, что OOF «trains … on the same calendar month of other years»; в `run_r1.py:211–218,239–246` fold = month-**number** mod 5, все январи получают один fold, из fit исключаются все строки этого fold (`run_r1.py:129–139`) — OOF января не может обучаться на январях других лет. Знак смещения не идентифицирован (B §6; D3). | Подтверждено (B MAJOR, D3 MAJOR). Фактическая ошибка объяснения; на числа/verdict не влияет. Фикс: убрать неверную причину, знак оставить гипотезой. |
| P-2 | **MAJOR** | `release/SUPPLEMENTARY-README.md:79`, `tools/build_supplementary.py:239–245`, `LICENSE-DATA:41` vs `DATA-SOURCES.md:113–134` | README/шаблон генератора и LICENSE-DATA перечисляют 2 группы S1-исключения, DATA-SOURCES — 5 групп; все 3 ZIP несут README с 2 группами; `R1-main-results.md:108` — обратная ошибка (wildcard без ограничения S1). | Подтверждено (D1 MAJOR). Рассогласование заявленных лицензий; на числа не влияет. Фикс: синхронизировать 5 групп в шаблоне/LICENSE-DATA, ограничить wildcard RU. |
| P-3 | **MAJOR** | `src/p1_build_manifest.py:17–40`, `Makefile:43–45` | MANIFEST корневой содержит 4521 ignored-путь, которых нет в git-снимке; `verify_manifest` из clean checkout даёт FAIL до `reproduce`. | Подтверждено как ограничение переносимости корневого MANIFEST (C-1); не дефект поставки ZIP (внутренний MANIFEST 543/543 OK). Фикс: публичный MANIFEST из tracked allowlist. |
| P-4 | **MINOR** | `paper/P1-draft.md:384,395`, `paper/P3-icbinb-en.md:159`, `review/R1-replication-section-en.md:14` | band «≈0.0005–0.001» vs точные 0.000476–0.000850; post-hoc границы в P3/replication без описания способа усреднения; S3 включён в «S2/S3/S4 end 2026-11-xx» при фактическом окне 2013–2014. | Подтверждено (A NIT, B MINOR, D4/D6). Фикс: «≈0.00048–0.00085; S2 ≈0.00883», добавить способ усреднения, исключить S3 из 2026-11. |
| P-5 | **MINOR** | `paper/P1-draft.md:384`; `protocols/R1-protocol.md:90` | «achieved MDE» вычислен из dev sd при m=2; для правила PASS (два условия) при истинном Δ=0.010 P(PASS) ≤ 1/2, а не ≥0.8. | Подтверждено (B MINOR, §5). Фикс: называть per-contrast projected MDE, не вероятность PASS. |
| P-6 | **MINOR** | `paper/P1-draft.md:378,384`, `paper/P3-icbinb-en.md:148–150`, `review/R1-replication-section-en.md:3–5` | сокращение «m=8» скрывает 2×m=2 (S1) + 6×m=8 (S2–S4); `R.strata.*.m_bonferroni`. | Подтверждено (B MINOR). Фикс: указать обе роли множественности. |
| P-7 | **MINOR** | `paper/P1-draft.md:395`, `paper/P3-icbinb-en.md:159` | post-hoc «95% CI» — это средние границы трёх per-seed интервалов, не единый CI для seed-mean. | Подтверждено (B MINOR, D5). Фикс: «mean of per-seed 95% bootstrap endpoints (descriptive)». |
| P-8 | **MINOR** | `results/p1/claim_ledger.json:293` («adds nothing»), `paper/P1-draft.md:397` | CI содержит ноль ≠ доказательство равенства; S2 допускает [−0.0120, +0.0056]. | Подтверждено (C MINOR п.4, D5). Фикс: «no detectable gain over X». |
| P-9 | **MINOR** | `review/R1-main-results.md:110,147` | RU: «S2 = aggregate JSON only» — устарело (поставляются per-task derived); «1.2–2.3×» приписан placebo, тогда как 2.288 — это Δ_X. | Подтверждено (D2 MINOR, D4 MINOR). Фикс: пометить superseded, взять обе подписи из P1:214. |
| P-10 | **NIT** | `review/DEEP-VERIFY-briefing.md:40` | briefing §3 утверждает, что `git diff cc7f585..HEAD -- audits/r1_scripts/` пуст; фактически дифф непуст: `deviations.log` +42 (append-only), `run_main_all.sh` +13/−5 (portable-драйвер). 4 файла анализа (`run_r1/common/tasks/recheck.py`) не менялись — дифф по ним пуст. | Подтверждено. Формулировка briefing неточна; заморозка кода анализа не нарушена. |

### 3.5. Что опровергнуто / не доказано

- **Опровергнуто:** «OOF тренируется на том же календарном месяце других лет» (`P1:399`) — см. P-1.
- **Опровергнуто:** «placebo подтверждает знак fold-bias» (`R1-main-results.md:129`) — placebo переставляет V, не меняет folds (`run_r1.py:216–227`), знак не идентифицирован.
- **Не доказано:** устойчивость вердикта при исправленных folds (требует refit, запрещён single-open); воспроизведение 0 raw FRED в ZIP по содержимому (проверено по путям/CSV-сигнатурам, не по разбору всех байт); полная воспроизводимость 77 OK из tracked-snapshot (требует локальных eval-кэшей, не поставляются).
- **Подтверждено:** все headline-числа R1, все 8 CI, 4 post-hoc CI, 12 пар, INCONCLUSIVE ×4, 3 ZIP, MANIFEST, версии, appD, caption-инвариантность.

## 4. Что НЕ проверено и почему

- **Повторное обучение / refit.** Не выполнялся: single-open rule (`protocols/R1-protocol.md:83`) запрещает переоткрытие eval; пересчёт — на замороженных d.npz (производные парные разности), т.е. проверена арифметика, а не устойчивость к новым seeds/init или исправленным folds (F1).
- **Полный 77-check recheck из tracked-снимка.** `make r1_recheck` в основном дереве — 77 OK (живой прогон), но он читает локальные eval-кэши (`data/r1/cache_S*_eval_preds.npz`, `tasks_S*.json.gz`), которые намеренно не поставляются (NC-данные, `Makefile:14–18`). Из чистого git-checkout воспроизведение 77 OK — INSUFFICIENT EVIDENCE, и это задокументированное ограничение поставки, а не скрытый дефект.
- **Сам eval не открывался.** Родитель не читал `*_eval_*` / `tasks_*` напрямую (только через make-цель `r1_recheck`, как предписано briefing §5).
- **Содержимое ZIP — только по путям/сигнатурам.** Отсутствие raw FRED CSV проверено по именам, суффиксам и отсутствию `data/r1/raw/`; побайтовый разбор всех 56.8 MB не проводился (C выполнял проверку по 12 эталонным SHA — Confirmed).
- **`make reproduce` не перезапускался родителем.** Подтверждён по изолированному прогону C (`c/runs.json → runs.reproduce`: exit 0, 60.9 c, копия без hardlinks); повторный запуск в основном дереве запрещён (меняет результаты).
- **Юридическая правомерность FRED/Binance/CoinMetrics.** Не оценивалась — это выходит за рамки слоя CONFIRMATION (отнесено к FOUNDATIONS/LICENSING).
- **PDF-слой.** Тексты сверены по markdown-строкам и побайтовому appD; вёрстка/OCR PDF не проверялись (C проверял текстовый слой и версии в PDF — Confirmed).
- **Внешние копии (Obsidian vault).** Не сверялись.
- **Полнота bootstrap-покрытия.** Смена RNG (B) и block-bootstrap (B) не меняют решений, но это чувствительность на фиксированных d, а не валидация номинального покрытия при новых данных.

## 5. Bottom line

Все load-bearing числа R1 независимо воспроизведены из поставленных парных разностей (`d.npz` + JSON): 8 Δ, все 16 границ CI, 4 post-hoc CI, 12 пар placebo−X, ratios 1.2–2.3×/1.2–2.2×, U-clause «только S3/S4» и INCONCLUSIVE ×4 — с max abs err 3.47e-18. Bootstrap с другим seed и блочный вариант не меняют ни одного решения (B). Живые `make r1_recheck` / `verify_manifest` / `r1_posthoc_check` в основном дереве проходят (77 OK / all OK / ALL OK), три ZIP внутренне целы и не содержат raw FRED и S2 raw-кэшей, версии P1/P2/P3 и appD синхронны. Подтверждённые дефекты — текстовые и упаковочные, не численные: (i) P1:399/appD:20 неверно объясняет fold-смещение («тот же месяц других лет» — опровергнуто кодом), знак смещения не идентифицирован; (ii) README поставки/LICENSE-DATA сужают S1-исключение до 2 групп против 5 в DATA-SOURCES; (iii) корневой MANIFEST непереносим (4521 ignored-путь), но это ограничение локального прогона, не дефект ZIP. Вердикт слоя: **CONFIRMED WITH RESERVATIONS** — числа и решения R1 надёжны, перед публикацией должны быть исправлены текст P1/appD о F1 и лицензионные тексты поставки.

