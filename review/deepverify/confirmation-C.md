# DEEP-VERIFY CONFIRMATION C — воспроизводимость и поставка

Commit: `db49c87d2fcf5333ffd9538fee6ee180df0a647d` | 2026-12-18 | gpt-6.3-astra | Субагентов: 0

## 1. Скоуп и метод

Сравниваю поставку с tracked-снимком, а не с локальными кэшами. Все make-цели — в одноразовой копии под `C/` (`C` далее означает `audits/deepverify_confirmation_scripts/c`), без hardlinks, внешних данных и открытия eval. Критерии различны: `reproduce` включает post-hoc и ledger gate, но не полный `r1_recheck` и не `verify_manifest` (`Makefile:7–21,43–45,67–75`). Поэтому фиксирую каждый exit и вывод отдельно, различаю проверку исходной и перегенерированной поставки. Исторический лог не считаю новым прогоном (`review/DEEP-VERIFY-briefing.md:29,56–60`).

## 2. Проверки

### 2.1. Изолированный прогон

`C/run_make.py:8–45` — `git ls-tree` для указанного commit, 689 обычных копий, SHA-256 исходника и копии равны, `st_nlink=1`, нет `data/r1/raw/`; свой HOME/TMPDIR, `PY=/Users/sergeiklishin/lqm-prototype/.venv/bin/python`, timeout 3 600 с на цель. `C/runs.json → tracked,single_link_equal_bytes,raw_dir,runs.*.{argv,exit,seconds,sha256},temp_deleted,tracked_diff` фиксирует команды, длительность, exit и хеши объединённых stdout/stderr, удаление копии и пустой tracked diff. Exit обёртки не подменяет exit целей.

| Цель в порядке запуска | Exit make | Результат и первичный вывод |
|---|---:|---|
| `verify_manifest` до изменений | 2 | FAIL: 4 521 недоступный путь (`C/verify_before.log:13565–13566`). |
| `reproduce` | 0 | OK за 60.854 с, но D1 берётся из frozen, C7 WEAKENED; не 14 безоговорочных подтверждений (`C/reproduce.log:1–4,318–319`; `C/runs.json → ledger.{claims,all_artifacts_present}`). |
| `r1_recheck` | 2 | Только `OK protocol-sha`, затем мой запрет чтения `tasks_S1.json.gz` (`C/r1_recheck.log:2–9,18–19`; `C/runs.json → r1_recheck_mode000`). Ни 77 новых OK, ни обнаруженного расхождения метрик. |
| `r1_posthoc_check` | 0 | 52 строки `^OK` и `ALL OK`, отдельная цель (`C/r1_posthoc_check.log:2–54`; `C/runs.json → runs.r1_posthoc_check.ok_lines`). |
| `verify_manifest` после прогона | 2 | 4 521 недоступный путь **и** 31 изменённая сумма (`C/verify_manifest.log:13597–13599`). Счётчик `failed_lines` — только буквальные вхождения в смешанном потоке; использую сводку `shasum` и собственный diff, а не grep перемежающихся строк (`C/verify_manifest.log:9070–9071`; `Makefile:45`). |

Для полного recheck на время этой цели только в копии поставлен mode 000 на task bundles и eval-кэши: скрипт сразу после проверки protocol извлекает `tasks.eval`, вызывает `load_query_map` и читает eval preds (`C/run_make.py:46–53`; `audits/r1_scripts/recheck.py:24–35`; `audits/r1_scripts/tasks.py:212–219`). Даже независимо от защиты tracked-снимок не содержит нужных raw и `tasks_S2`/`cache_S2_eval_preds` (`C/package.json → root.missing_groups`; `audits/r1_scripts/run_r1.py:30–36`; `Makefile:16–21`).

### 2.2. Покрытие корневого MANIFEST

**FAIL для clean checkout, OK для пересечения.** Строгий разбор уникальных путей и независимый `hashlib` по всем tracked-файлам дают 5 201 запись, 680 совпадений, 0 неверных сумм доступных файлов, 4 521 путь вне Git, все 4 521 игнорируются. Из них 4 143 raw (4 105 Binance, 32 CoinMetrics, 4 FRED, по 1 UCI и blockchain_com), 370 `uci321_hourly` и 8 S2 caches/tasks. Это разные группы: 8 — не число raw CSV FRED (`C/package.json → root.{entries,matched,mismatch,missing,missing_ignored,missing_groups}`; `.gitignore:15–27`; `MANIFEST:294–303,4463–4466,4470`).

| Проверенные файлы | SHA-256 (первые 16 hex в порядке строк) | Источник, результат |
|---|---|---|
| `parent_r1_placebo_minus_x.json`, `recheck.log` | `a3815e0ee225d514`, `56e9d72513488b22` | `MANIFEST:120,169` OK |
| EN P1, P2, P3 | `228e4ddd38217d34`, `d772f81f22510e1d`, `b61ccad49af35509` | `MANIFEST:4843,4846,4849` OK |
| `paper/latex/p{1,2,3}/main.pdf` | `66bda8bf71189f9d`, `cebf491189b91d05`, `ec4338a944aeb77c` | `MANIFEST:4918,4935,4953` OK |
| R1 protocol, claim ledger, preds_real | `5718ffd3b431bccf`, `f66be628c1489987`, `d1d3db47bc4ce1a7` | `MANIFEST:5024,5060,5062` OK |
| R1 result, appD | `843017598df50f74`, `2696aaf096ad6486` | `MANIFEST:5089,5135` OK |

Полные пары и номера строк: `C/hashes.json → [путь].{line,expected,actual}`; `actual:null` значит «не tracked», не «на компьютере отсутствует». Обратная разность — MANIFEST и восемь tracked-файлов `release/` (`C/package.json → root.unlisted`). Генератор обходит весь диск под repo без фильтра Git, исключая `.git`, `.venv`, `__pycache__`, `.ipynb_checkpoints`, `.DS_Store`, `*.pyc`, MANIFEST, `reproduce.log`, `release/`, три `paper/latex/pN-preprint/` (`src/p1_build_manifest.py:17–40`). Поэтому для самих ZIP сравнение с корневым списком **не применимо**, а не OK (`.gitignore:8–13`).

### 2.3. Три supplementary ZIP

Имена, SHA-256 контейнеров и проверка **каждого** внутреннего MANIFEST по распакованным байтам без записи на диск (`C/package.json → archives.p{1,2,3}.{path,bytes,sha256,internal,duplicates}`; `C/package.py:33–50`; ожидаемая отдельная область — `tools/build_supplementary.py:260–290`):

| `release/` | SHA-256 контейнера | Совпадения / записи без MANIFEST |
|---|---|---|
| `p1-supplementary.zip` | `fa8550aaf7b1342f6a4f7b4e5d70986a5dace8baa8cd0d40e5d47eb4acf9dab3` | 543/543 OK |
| `p2-supplementary.zip` | `15bf69581ef6e9b5c3a4e46f66b97d7ed186fc89f87ba56b1955aa1ecfc63a3f` | 543/543 OK |
| `p3-supplementary.zip` | `fa78f90c5a6d18f3d53b47db9fa5200603bbd29b807ef7e4ddc31cc5f1db1b4d` | 543/543 OK |

Во **всех трёх** по 56 793 224 байта, 544 записи без дубликатов, пропусков и лишних членов. Проверено ещё по 45 вложенных элементов ZIP/NPZ. Проверки ниже относятся к каждому архиву, а не только к P1 (`C/package.json → archives.*`).

- S2: по три `cache_S2_seed{0,1,2}_d.npz` и три `r1_choices_S2_seed{0,1,2}.json`, байты совпадают с Git. В каждом seed по 543 конечных `d_X`, `d_placebo`, 543 cluster labels (57 уникальных), 543 task IDs и по 543 choices для XV/X/placebo. Это **per-task derived**, не только агрегаты (`C/package.json → archives.*.s2`; `DATA-SOURCES.md:97,116–126`; `LICENSE-DATA:41`).
- Ни raw FRED, ни закрытых S2-кэшей по путям, характерным заголовкам CSV и 12 эталонным SHA (четыре CSV + восемь S2); FRED в именах — лог и страницы лицензий. Нет файла `parent_r1_xv_placebo_contrast` также в tracked и корневом MANIFEST (`C/package.py:26–49`; `C/package.json → root.twin,archives.*.{raw_hits,raw_block_hashes,fred_in_names,twin,R1_data}`).
- `results/p1/preds_real.json → seeds.seed{0..4}.eval[*].domain`: D1 **0**, D2 150 на seed; D1 train **106** на seed остались. Хеш файла совпал с Git; C2 честно отмечает `NOT_SHIPPED_NC` (`C/package.json → archives.*.{domains,D1_eval,preds_same}`; `results/p1/claim_ledger.json:52`; `src/p1_run_replication_v2.py:83–87`).
- Переданные в ZIP 15 PDF рисунков отличаются от Git побайтно, но во всех трёх архивах совпали по пикселям при 144 dpi (`C/package.json → archives.*.vs_root`; `C/papers.json → papers.*.archive_pixels_vs_repo`). Это не три `main.pdf` из репозитория.

### 2.4. Версии, C14, PDF и Appendix D

| Работа | Версия в шапке / ledger / C14 | Страниц PyMuPDF | CJK / Cyr (MD, TeX, PDF) | Шапка в PDF, стр. 1 |
|---|---|---:|---|---|
| `paper/P1-draft.md:3` | v0.4.18 OK | 29 | 0 / 0 | нет |
| `paper/P2-draft-en.md:3` | v0.4.14 OK | 14 | 0 / 0 | нет |
| `paper/P3-icbinb-en.md:3` | v0.4.16 OK | 9 | 0 / 0 | нет |

Сверены актуальные версии, не первое историческое упоминание в шапке (`C/papers.py:10–27`; `C/papers.json → papers.*.{header_context,ledger_version,publication,protocol_ref,pages,min_chars,md_scripts,tex_scripts,pdf_scripts,banner_pdf}`; `results/p1/claim_ledger.json:4–5,308`). Внутри PDF нет `Version history` или `deleg_`, но поиск `v0.4.*` по **всем** страницам дал 37/2/0 совпадений; это не нулевая частота внутренних версий (§3). Результат побайтового сравнения `paper/P1-draft.md:380–403` с `review/R1-p1-appD-en.md:1–24`, включая переводы строк: **равны**, 13 520 байт, SHA-256 `2696aaf096ad6486ea23f78a3d5895037da185f1432eb760352ca005c1be2826` (`C/papers.json → appD`).

**C14.** Все 11 префиксов SHA совпадают, C14 идентичен после `reproduce`, исходный ledger тот же в 3 ZIP, все 11 артефактов в каждом прошли сравнение (`C/papers.json → C14.{artifacts,same_as_rebuilt,version_exact}`; `C/package.json → archives.*.{ledger_same,C14_wrong_or_missing}`; `results/p1/claim_ledger.json:292–315`). Ссылки соответствуют Appendix D / limitation 10 / Table 6 (`paper/P1-draft.md:380`, `paper/P2-draft-en.md:259`, `paper/P3-icbinb-en.md:150`). SHA-256 протокола `5718ffd3b431bccff8cac2776aad01bd50d50c03e74103bbbb56e7ce176bde5c` совпал с result, provenance и MANIFEST (`C/papers.json → protocol`; `MANIFEST:5024`).

Из 12 `results/r1/r1_choices_S*_seed*.json → delta` усреднил по трём seeds, затем применил порог и проверку L из `protocols/R1-protocol.md:81–82` со **сохранёнными** `results/r1/r1_result.json → strata.*.L`. Δ_X S1…S4: +0.00437, −0.00604, +0.00840, +0.00696; Δ_placebo: +0.00463, −0.00377, +0.00830, +0.00710. Максимум |ошибки| относительно JSON 8.67e−19, четыре INCONCLUSIVE; 0.010/Δ_X на S1/S3/S4 = 2.288/1.191/1.437. Все четыре сохранённых post-hoc CI содержат ноль (`C/papers.py:42–50`; `C/papers.json → C14.strata`; `audits/parent_r1_placebo_minus_x.json → strata.*.seed_mean`).

**Исторические 77 подтверждены как содержимое лога.** Сравнил мультимножество имён с ожидаемыми: 1 protocol-sha + по 19 на S1–S4 (3 × 4 per-seed, 2 aggregate, 4 границы и 1 verdict), 77 уникальных, затем `ALL OK`, `RECHECK_EXIT=0` (`audits/r1_scripts/recheck.log:1–79`; `C/papers.py:36–41`; `C/papers.json → historical`). Это не результат текущего запуска.

## 3. Находки

1. **MAJOR — корневой `verify_manifest` непереносим.** 4 521 ignored path ломает проверку уже до `reproduce` (`src/p1_build_manifest.py:17–40`; `C/verify_before.log:13565–13566`; `C/package.json → root`). Родителю: строить публичный список из tracked allowlist с явными исключениями, локальный provenance хранить отдельно. Не добавлять raw для «починки».
2. **MAJOR — обещание в каждом ZIP шире исполнения.** `release/SUPPLEMENTARY-README.md:13`, `tools/build_supplementary.py:214–215`, `C/package.json → archives.*.readme_statement.13`: «every reported number … and the sha256 MANIFEST». Фактически `Makefile:7–8,67–75` не вызывает `verify_manifest`, пропускает WEAKENED, D1 не пересчитывает (`C/reproduce.log:3,318`); post-hoc перезапускает contrast, но absolute levels и blindness проверяет структурно (`audits/parent_r1_posthoc_check.py:26–75`; ср. `paper/P1-draft.md:403`). Явно разделить `make verify_manifest` **до** расчётов, shipped recompute и требующий локальных данных full recheck.
3. **MINOR — недетерминированные байты.** После прогона отличны 30 PDF рисунков (отрендеренные пиксели все совпали при 144 dpi) и ровно один JSON (`C/runs.json → changed,changed_types`; `paper/figures_to_pdf.py:11–20`). Вторая чистая копия, только `make p1_ledger`, воспроизвела SHA `59b47b3507e38e32…` полного прогона: единственный diff C7, `−2495951s` → `−0s` из-за локальных mtime. Текст «AFTER» противоречит `strict before-data: True` уже в поставке (`C/ledger_diff.json → same_as_full_run,diff`; `results/p1/claim_ledger.json:139–152`; `src/p1_build_claim_ledger.py:144–149`). Не делать из времени копирования вывод о регистрации; отделить live-диагностику от неизменяемого ledger и выводить рисунки вне эталонного дерева.
4. **MINOR — C14 проверяет меньше, чем пишет.** `src/p1_build_claim_ledger.py:252–260,267–269` ищет подстроку `ALL OK`, литералами вставляет `77 OK` и `exit 0`; проверка совпадения опирается на четыре сохранённых verdict. Нынешний лог действительно полный (§2.4). Родителю: валидировать точный набор, отсутствие FAIL и финальный exit; разделить historical/live. В `results/p1/claim_ledger.json:293` заменить «adds nothing» на «не отделён от нуля»: включение нуля в CI не доказывает равенство (`C/papers.json → C14.strata.*.posthoc_contains_zero`).
5. **MINOR — чистая шапка не означает PDF без меток правок.** P2 стр. 14 оставляет «Version note … (v0.4.14)» (`paper/P2-draft-en.md:288`; `paper/latex/p2/main.tex:624`); P1 стр. 6 — «Note (v0.4.7, W3 S2)» (`paper/P1-draft.md:91`; `paper/latex/p1/main.tex:213`). Если требуется отсутствие внутренних меток во всём PDF, вынести их в changelog, сохранив содержательные пояснения; проверить все страницы (`C/papers.json → papers.*.banner_pdf`).

## 4. Границы проверки

Полный пересчёт из eval, восстановление D1, запросы к FRED, выгрузка NC и перегенерация ZIP не выполнялись: проверялась именно доступная поставка (`review/DEEP-VERIFY-briefing.md:54–58`; `Makefile:10–21`). Код ошибки защищённого `r1_recheck` не выдаю за код неограниченного прогона; для повторения 77 проверок здесь **INSUFFICIENT EVIDENCE**. Для PDF проверены текстовый слой и исходники, не OCR графики; для FRED исключены известные имена, хеши и CSV-сигнатуры, не доказано отсутствие произвольно переупакованных данных или право на их использование (`C/papers.py:10–33`; `C/package.py:30–49`). Внутренние MANIFEST доказывают согласованность, но не аутентичность внешних контейнеров.

Повторить из корня в указанном venv: `python -B audits/deepverify_confirmation_scripts/c/run_make.py`, затем из того же каталога репозитория аналогично `ledger_diff.py`, `package.py`, `papers.py` с тем же префиксом пути. Проверки рассчитаны на исходный commit; временные копии удалены (`C/runs.json → temp_deleted`; `C/ledger_diff.json → deleted`).

## 5. Вывод

**Verdict: CONFIRMED WITH RESERVATIONS.** `reproduce` и post-hoc завершились успешно, версии и C14 синхронны, три ZIP внутренне целы (`C/runs.json → runs`; `C/papers.json → C14`; `C/package.json → archives.*.internal`). Полная воспроизводимость из одного tracked-снимка не подтверждена: 77 OK установлены по историческому логу, а не новым открытием eval (`C/papers.json → historical`; `C/r1_recheck.log:2–19`). Обещание автоматической проверки всех чисел и манифеста опровергнуто (`release/SUPPLEMENTARY-README.md:13`; `Makefile:7–8`; `C/reproduce.log:3,318`). Главные изменения перед поставкой — отделить публичный MANIFEST от локального и точно описать границы `reproduce` (§3, пп. 1–2).
