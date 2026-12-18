# DEEP-VERIFY briefing — всестороннее независимое подтверждение НИР LQM/R1

**Дата:** 2026-12-18. **Заказчик:** пользователь. **Исполнитель волны:** Astra 6.3 (gpt-6.3-astra), оркестраторы с правом порождать leaf-субагентов (depth 2).
**Репозиторий:** `<repo-root>` @ `db49c87` (worktree clean). **Vault (копии):** `<home>/Obsidian Vault/LQM-Research/`.
**Python для расчётов:** `<home>/lqm-prototype/.venv/bin/python` (numpy/scipy есть). Системный `python3` = 3.9 без пакетов — не использовать для расчётов.

## 1. Что за НИР и что проверяем

Программа «универсальные предобученные LQM (learned quality models / верификаторы)». Рамка: **predictiveness ≠ utility** — верификатор может статистически значимо улучшать предсказания, но не дотягивать до порога полезности. Финальный эксперимент **R1**: 4 страты (S1 крипто, S2 макро FRED, S3 energy, S4 onchain), три руки (XV = обученный верификатор, X = контроль, placebo = перемешанный верификатор), 3 сида (0/1/2), pre-registered протокол, порог полезности Δ_min = 0.010, множественность m=8 (Bonferroni).

**Текущие вердикты (проверить, не принять на веру):** R1 INCONCLUSIVE ×4 страты. Ранее: Q0–Q2 FAIL/STOP по мощности; M1 full NEGATIVE, M1-v2 Δ=0; M4-REDUNDANT; P2/P3 INCONCLUSIVE; продукт DEMAND-INCONCLUSIVE / NICHE-NO-GO; A/B панель G8: A PASS, B INCONCLUSIVE.

Три слоя проверки (по одному оркестратору на слой):
- **FOUNDATIONS (основы):** постановка задачи, pre-registration и его целостность, данные/провенанс/лицензии, дисциплина single-open/frozen-code, честность deviations.
- **IDEA (идея):** гипотеза и рамка predictiveness≠utility, новизна против ближайшей prior work, корректность интерпретации INCONCLUSIVE (не «доказано отсутствие эффекта»), publishability.
- **CONFIRMATION (подтверждение):** независимый пересчёт ВСЕХ headline-чисел собственными реализациями, статистика (bootstrap/CI/Bonferroni), реплицируемость (make-цели, MANIFEST, zip), синхронность версий/текстов.

## 2. Headline-числа R1 (КАЖДЫЕ пересчитать из JSON; таблица — не источник истины)

Источник: `results/r1/r1_result.json`, `audits/parent_r1_placebo_minus_x.json`, `audits/r1_scripts/recheck.log`.

- Δ_min/Δ_X: S1 **2.288**, S3 **1.191**, S4 **1.437** → «1.2–2.3×»; Δ_min/Δ_placebo: S1 **2.161**, S3 **1.205**, S4 **1.409** → «1.2–2.2×».
- CI upper vs Δ_min=0.010: S1_X +0.00669, S1_pl +0.00693, S2_X +0.00710, S2_pl +0.00455 (все <); S3_X **+0.01183**, S3_pl **+0.01165**, S4_X **+0.01062**, S4_pl **+0.01084** (все >).Clause «U>0.010 только S3/S4» — проверить.
- XV−placebo (pre-registered): S1 +0.00463 [+0.00228,+0.00693]; S3 +0.00830 [+0.00548,+0.01165]; S4 +0.00710 [+0.00354,+0.01084].
- Post-hoc placebo−X seed_mean: S1 −0.000257 [−0.000782,+0.000270]; S2 −0.002269 [−0.012025,+0.005639]; S3 +0.000095 [−0.000378,+0.000574]; S4 −0.000138 [−0.000994,+0.000706]. Half-widths: 0.00053 / 0.00883 / 0.00048 / 0.00085 → band «0.0005–0.001 / 0.0088».
- Контраст placebo−X = d_X − d_placebo; пересчёт == seed_mean.delta, max|diff| ~1e-18 (12 пар).
- CI caption (эталон, 4 места): «single seed-pooled cluster-bootstrap interval — seeds pooled within each cluster, not resampled, conditional on seeds 0/1/2 — not a mean of per-seed endpoint pairs». Post-hoc placebo−X CI — наоборот, seed-mean of per-seed endpoint pairs. Проверить, что подписи не перепутаны.
- Прочее: choice-overlap 81–99% / 52–75%; pooled descriptive 0.00342/0.00406; месячная дисперсия S2 17% vs ≤2.5%; SE-ratio 0.975–0.994; медианные margin 0.009–0.018; доля различающихся задач XV 14–34% / placebo 7–26%; arm X побитно идентичен (1.0000).
- Protocol sha256 `5718ffd3…de5c` == r1_result.json == MANIFEST. recheck.log: **77 OK = 4×19 + 1 protocol-sha**.
- Eval-окна: S1 2022-01-04→2026-10-30, S2 →2026-11-19, S4 →2026-11-25, S3 2013–2014. Seed: init MLP + PCG64(SeedSequence(7103+seed)).

## 3. Раскрытые дефекты (уже задокументированы; проверить честность раскрытия, не «исправлять»)

- **F1:** OOF-фолды не временные: `folds = int(month_of(tk)[5:7]) % 5` в frozen `audits/r1_scripts/run_r1.py`; правильный `common.temporal_folds` импортирован, но не используется. Смещение оптимистично для V_oof; направление смещения на eval НЕ установлено (валидируемый фолд исключается целиком, `tr = folds_rows != f` — DEEP-VERIFY A4/M01; прежний тезис «против XV» отозван). Раскрыто в deviations.log + P1.
- **F2:** query только в train (`run_r1.py:92`), tasks.py docstring расходится.
- **F3:** `stage_choices` не идемпотентен vs `stage_open`.
- **M6/B01:** D1 eval вырезан из shipped `preds_real.json`; DEEP-VERIFY B01: D1 **train**-записи (5×106) обратимы той же формулой (qy_raw = qy*ys+ym) и также вырезаны (batch I stage 2); ledger C2 = NOT_RECOMPUTABLE_FROM_SHIPPED (M08: match=false при n_seeds=0, не рефутация).
- **N7:** superseded twin `parent_r1_xv_placebo_contrast` удалён из git и zip.
- **M3/H3:** S2 d.npz/choices (FRED-derived per-task статистики, НЕ raw ряды) остаются в поставке; лицензионные тексты говорят «aggregate JSON + per-task derived statistics»; raw FRED-кэши (8 файлов) вне git (.gitignore), regenerable. FRED Terms §II ML-training prohibition, §III Copyright; VIXCLS «Copyrighted: Citation Required».
- Frozen code: `audits/r1_scripts/*.py` не менялись после заморозки (`git diff --exit-code cc7f585 HEAD -- 'audits/r1_scripts/*.py'` → 0); менялись только `deviations.log` (append-only, +42 строки) и `run_main_all.sh` (+8/−5, коммит 4274398) — уточнение DEEP-VERIFY (NIT). Процессные дефекты раскрыты как deviations, не исправлены в frozen.

## 4. Карта репозитория (ключевое)

- `protocols/R1-protocol.md` — pre-registration; `results/r1/r1_result.json` — главный результат; `results/r1/q1_inventory.json`.
- `audits/r1_scripts/{run_r1,common,tasks,recheck}.py`, `recheck.log`, `deviations.log` — FROZEN, только читать.
- `audits/parent_r1_placebo_minus_x.{py,json}`, `audits/parent_r1_posthoc_check.py` — публичные проверки (можно читать и запускать, свои пересчёты писать ОТДЕЛЬНО).
- `paper/P1-draft.md` (v0.4.18, EN, 29 стр. PDF), `paper/P2-draft-en.md` (v0.4.14, 14 стр.), `paper/P3-icbinb-en.md` (v0.4.16, 9 стр.); `paper/latex/{p1,p2,p3}/main.pdf`; `paper/P1-related-work.md`.
- `review/R1-p1-appD-en.md` (синхронизирован из P1 строки 380..403), `review/R1-replication-section-en.md`, `review/R1-p3-insert-en.md`, `review/R1-main-results.md` (RU).
- `results/p1/claim_ledger.json`, `src/p1_build_claim_ledger.py`, `src/p1_build_manifest.py`, `MANIFEST`, `Makefile`.
- `tools/build_supplementary.py`, `release/{p1,p2,p3}-supplementary.zip` (~56.8 MB каждый), `release/nc-deposit/`, `release/hf-evidence-card.md`, `.zenodo.json`, `LICENSE-DATA`, `DATA-SOURCES.md`, `planning/LICENSE-audit.md`, `planning/license-sources/fred-*.html`.
- Предыдущие волны критиков (читать и атаковать, не доверять): `review/R1-critic-glm54-*.md/json`, `review/ASTRA-*.md`, `review/SOL62-*.md`, `review/W2-*.md`, `audits/*verdict*.md`, `audits/parent_revision_X*.md`.
- Make-цели: `make reproduce`, `make r1_recheck` (77 OK), `make r1_posthoc_check`, `make verify_manifest`, `make p1_ledger`, `make p1_manifest`. Все локальные, $0.

## 5. Дисциплина (обязательна для всех детей)

1. **Только читать** tracked-файлы. Писать разрешено ТОЛЬКО: свой отчёт `review/deepverify/<имя>.md`, свои скрипты/JSON в `audits/deepverify_<layer>_scripts/<подтема>/`. Никаких git add/commit, никаких правок paper/review/protocols/results/release. Не менять frozen code. **Eval-сплиты не открывать.** Ничего не публиковать, внешних аккаунтов не трогать.
2. **Независимость:** пересчёты — собственной реализацией формул (не импорт audit-скриптов как оракула; запускать make-цели можно и нужно, но «проверить число» = пересчитать из сырых JSON/npz своим кодом и напечатать результат).
3. **Инкрементальная запись:** скелет отчёта + первый готовый раздел на диск СРАЗУ, затем ровно ОДИН раздел за tool-call (patch/append). Не komponировать весь отчёт в памяти — гигантская генерация убивает стрим. Каждый факт с inline-источником `file:line` или JSON-путь.
4. **Язык:** отчёты по-русски, термины EN. Verdict обязателен: CONFIRMED / CONFIRMED WITH RESERVATIONS / REFUTED / INSUFFICIENT EVIDENCE. «It's complicated» — не результат.
5. **Находки:** severity (BLOCKER/MAJOR/MINOR/NIT) + file:line + evidence (число/цитата). Отделять «не доказано» от «опровергнуто». Предложенные фиксы — родителю, не применять самим.
6. **Литература (только IDEA):** web_search/web_extract; load-bearing источники — полный текст arXiv `/html/<id>` (не abstract); проверять comments на withdrawn; 429 ≠ invalid ID (fallback curl). Не более ~12 источников, не зацикливаться на одном.
7. **Субагенты (оркестраторы):** у вас есть delegate_task (depth 1 → ваши дети leaf, depth 2). Разбивайте слой на 2–4 disjoint подзадачи, каждому — свой файл отчёта и папка скриптов, briefing читать первым. Self-report ребёнка — не факт: load-bearing числа перепроверьте сами. Итоговый отчёт слоя — ваш, с таблицей проверок и verdict.
8. **Бюджет:** эффективно, без бесконечных циклов сбора. Если источник не верифицируется за 2 попытки — пометить unverified и идти дальше.

## 6. Скелет итогового отчёта слоя

```
# DEEP-VERIFY <LAYER> — <название>
Verdict: <...>
Commit: db49c87 | Дата | Модель: gpt-6.3-astra | Субагентов: N
## 1. Скоуп и метод
## 2. Таблица проверок (claim → метод → пересчитанное значение → источник → OK/FAIL)
## 3. Находки (severity, file:line, evidence, предложенный фикс)
## 4. Что НЕ проверено и почему
## 5. Bottom line (3–6 предложений: что подтверждено, что под вопросом, что опровергнуто)
```

Файлы детей: `review/deepverify/<layer>-<subtopic>.md`. Итоговые: `review/DEEP-VERIFY-FOUNDATIONS.md`, `review/DEEP-VERIFY-IDEA.md`, `review/DEEP-VERIFY-CONFIRMATION.md`.