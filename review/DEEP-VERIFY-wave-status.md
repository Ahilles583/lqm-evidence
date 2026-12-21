# DEEP-VERIFY — статус волны и смена исполнителя

Дата: 2026-12-18. Репозиторий: `<repo-root>` @ `7982c8c`.

## Хронология

1. **Волна 1 — Astra 6.3 (`deleg_f1c0f5e7`).** Заказчик явно разрешил OpenAI для этой волны. Маршрут: прямой OpenAI API (`OPENAI_API_KEY`), Responses API (chat/completions отвергает function tools + reasoning_effort → 400). `delegation.provider=openai-api`, модель `gpt-6.3-astra`, `max_spawn_depth=2`. Три оркестратора (FOUNDATIONS / IDEA / CONFIRMATION) породили 10 leaf-детей (3+3+4).
2. **Все 10 leaf-отчётов завершены** и лежат в `review/deepverify/` (foundations-A/B/C, idea-A/B/C, confirmation-A/B/C/D). Скрипты детей — в `audits/deepverify_{foundations,idea,confirmation}_scripts/`.
3. **Сбой биллинга.** Родительские оркестраторы погибли на исчерпании кредитов OpenAI: CONFIRMATION (task 3/3) — `failed`, 476.36s, `You have no credits remaining`. FOUNDATIONS и IDEA успели написать §§1–3, но §§4–5 пусты; CONFIRMATION остался скелетом (§1). Лист-слой при этом цел — инкрементальная запись (один раздел за call) спасла результаты детей.
4. **Волна 2 — glm-5.4 (`deleg_91eb7777`).** Заказчик разрешил передать остаток работы GLM5.4 / DeepSeek 4.1 flash 1214. Выбран **glm-5.4** (флагманский тир, проверенный критик прежних волн) через штатный шлюз qwencloud (`provider=alibaba`, chat_completions). `max_spawn_depth=1` — leaf-слой уже существует, детям порождать нечего; три задачи — синтез родительских отчётов + независимый арбитраж load-bearing находок. Restore-point прежнего бандла: `<scratch>/delegation_restore_point.json`.

## Независимый арбитраж ассистента (до и между волнами)

Пересчёты собственным кодом (`<scratch>/dv_recompute.py`, venv НИР):

- Δ_min/Δ_X = 2.288 / 1.191 / 1.437; Δ_min/Δ_placebo = 2.161 / 1.205 / 1.409 — совпали с публикацией.
- CI upper 8 рук против Δ_min=0.010: S1/S2 все <; S3/S4 все > — clause «только S3/S4» подтверждён.
- XV−placebo pre-registered и post-hoc placebo−X seed_mean — совпали до знака.
- max|P.delta − (J.X − J.placebo)| по 12 парам = **2.683e-18**; seed_mean.delta == mean(J.X−J.pl), diff ≤ 1.3e-18.
- seed_mean ci_lo/ci_hi == mean per-seed endpoints, diff = **0** (4 страты × 2) — caption «seed-mean of per-seed endpoint pairs» численно подтверждён; поле `ci_method` в JSON отсутствует, метод описан в docstring `audits/parent_r1_placebo_minus_x.py:29` (MINOR документирования, не дефект чисел).
- `make verify_manifest` → «MANIFEST: all OK»; `make r1_posthoc_check` → «ALL OK» (основное дерево, явный PY venv).
- **A4 (фолды) подтверждён по frozen-коду:** `run_r1.py:133` `tr = folds_rows != f` — валидируемый fold ИСКЛЮЧЁН из fit; фраза P1:399 «trains on the same calendar month of other years» fakticheski неверна; знак смещения «no smaller than measured» не идентифицирован. MAJOR, frozen verdict не меняется.
- **M4 (MASE) подтверждён по коду:** `src/p1_collect_real.py:96-99` base = mean|query − mean(support)| + 1e−6 (прогноз средним support НА QUERY), а P1:31,37 говорят «in-sample naive-forecast MAE». MAJOR: неверное определение, не неверный расчёт.
- **M5 (P2 коды) подтверждён:** `g0v3_verdict.json final.tabular = INCONCLUSIVE`, P2:141 INCONCLUSIVE, но P2:202,255 / ledger C12 «toy tabular NO-GO confirmed» — рассинхрон.
- **Registry TFUEL→REN:** top40[39]=RENUSDT (=ranked[39]), TFUEL=ranked[40]; deviations.log:18 говорит «TFUEL enters at rank 40», но коммит `36b3f1d` (EUR/PAX stable exclusion, pre-eval) уже даёт REN на 40-м. Текст deviation D:18 не соответствует финальному registry — передано на арбитраж FOUNDATIONS-синтезатору.
- **A2 (V_t и X):** `common.py:114-165` — X уже содержит sr/sb/so (verifier-like signals), V_t — 6 столбцов на инструмент; XV/placebo ridge 29 входов против 23. Подтверждено.

## Завершение (2026-12-18)

- **Волна 2 завершена 3/3** (glm-5.4, 472.63s суммарно): FOUNDATIONS §§4–5 (30 778 chars), IDEA §§4–5 (27 841 B), CONFIRMATION §§2–5 (20 256 chars). Все три слоя — **CONFIRMED WITH RESERVATIONS**.
- FOUNDATIONS: 3 релиз-блокера (B01 D1 train 530 записей в HEAD+ZIP; B02 S2-деривативы в git-истории; B03 FRED §II ML-training) + 8 majors. Уточнение: frozen diff НЕ пуст буквально (deviations.log +42 append-only, run_main_all.sh +13/−5 portability), но `*.py` интактны (exit 0).
- IDEA: B1 premise (универсальный pretrained verifier не показан; R1 обучает V внутри страты), B2 маршрут подачи (дублирование G8/R1 в P1/P2/P3 при TMLR-запрете); M6 новизна «полностью отсутствует» REFUTED (Wen 2410.05584v5 ICLR2025 Spotlight, 2609.37145v1, 2606.23448v1 — все живы).
- CONFIRMATION: 0 blockers; собственный bootstrap (PCG64(7103), 10k) воспроизвёл 8 Δ + 16 границ + 4 post-hoc CI с max err 3.47e-18; make recheck 77 OK / posthoc 52 OK / manifest all OK; C-1 переклассифицирован в ограничение переносимости корневого MANIFEST (4521 ignored-путь), не дефект ZIP.
- **Арбитраж родителя после волны 2** (`<scratch>/dv_final_checks.py` → dv_final_checks.txt; dv_b01_probe2.py; dv_m5_probe.py): B01 подтверждён прямым обходом (5×106 D1 train, 0 eval, HEAD + все 3 ZIP, ключи qy/ys/ym на месте); B02 подтверждён git ls-tree (7 cache_S2_* в e4eefe0, удалены к 772db3a); B5 подтверждён (4 series-HTML с observations в ZIP, VIXCLS вкл. 23.77); M02 timestamps D:43 19:16:21Z < verdict D:44 19:17:09Z; M4 train_b2.py:78; M5 g0v3/P2/C12; M6 arXiv abs ×3 не withdrawn; headline ratios/U-clause/hw совпали (3-я независимая реализация).
- **Единый вердикт: `review/DEEP-VERIFY-VERDICT.md`.** Численное ядро R1 подтверждено; оговорки — релиз-блокеры упаковки/лицензий + текстовые дефекты (числа не затронуты) + premise B1.
- Ничего не публикуется; внешние аккаунты не трогаются. Исправительный батч I и решение по релиз-блокерам — за заказчиком.