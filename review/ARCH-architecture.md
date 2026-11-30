# Архитектура evidence repository: что именно воспроизводится

## Граница проверки
Решение о выпуске артефакта следует отделять от научного verdict: проверка байтов, пересчёт из shipped inputs и повтор исходного эксперимента отвечают на разные вопросы. Здесь оцениваются первые две гарантии; научные verdict не пересматриваются (`planning/ARCH-A00-briefing.md`).

## Reproduce и переносимость
[verified] Проверял копию рабочего дерева в каталоге с пробелом, без `.git`, `.venv`, `release`, без override `LQM_EVIDENCE_ROOT`, с `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib`. Это перенос checkout внутри одной macOS, не fresh install и не проверка Linux. `PY_VENV` ниже обозначает запрошенный абсолютный путь к Python в sibling venv (путь обезличен). Фрагменты фактического stdout/stderr в порядке запуска:

```text
$ make verify_manifest
tools/build_supplementary.py: FAILED
shasum: WARNING: 1 computed checksum did NOT match
$ make reproduce PY="$PY_VENV"
claim ledger: all artifacts present, independent rechecks match
=== reproduce complete ===
$ make verify_manifest
paper/figures/p3_f2_quality_cost.pdf: FAILED
tools/build_supplementary.py: FAILED
shasum: WARNING: 31 computed checksums did NOT match
```

Exit codes соответственно 2, 0, 2; пересчёт занял 43,5 с. До запуска уже расходился hash packager; после добавились PDF, а не новые ошибки scientific JSON. Byte drift не доказывает изменение рисунка. `p1_collect` требует внешних candles и не входит в `reproduce`; не входят также `verify_manifest`, сборка TeX и ZIP (`Makefile`).

`src/_repo_root.py:find_root` ищет пару маркеров вверх, но принимает env override без проверки. `REPO` вычисляется через stack inspection; напротив, `tools/portable_paths.py:BOOTSTRAP` вставляет копию поиска от `__file__` в каждый мигрируемый файл. Это снимает зависимость от имени checkout, но исправление helper не исправит старые копии. P1: единая функция с явным `start=__file__`, проверкой обоих маркеров и тестами для неверного override, внешнего cwd и чистого venv.

## Ownership и claim ledger
[verified] У `.bib` чёткая граница ответственности: `tools/build_bib.py:main` читает `planning/bib-verified.json`, отвергает неизвестные и непроверенные записи, пишет submission/preprint `.bib` и `planning/bib-citekeys.json`. `paper/latex/build_latex.py` обрабатывает Markdown через pandoc, проверяет наличие figure PDF и отказывается подменять отсутствующую или placeholder-библиографию. Это проверка происхождения по локальному store, не повторная проверка издателя. Непустой, но устаревший `.bib` пройдёт такой guard. P1: собрать bibliography в пустом staging, проверить соответствие cite keys и parse/render PDF до публикации; не редактировать сгенерированный TeX.

В вычислительной части контракт слабее: `src/p1_run_replication_v2.py` пишет `results/p1/replication.json`; `src/p1_build_claim_ledger.py` читает артефакты, вычисляет rechecks и сокращённые fingerprints. В `Makefile` ledger, parent checks, figures и verify — соседи, а не цепь зависимостей. Даже последовательно ledger строится до `p2a_check` и `x2ts_check`, то есть может читать вчерашние parent outputs; при `make -j` возможна гонка с writers. Нужны file targets: inputs → parent checks → ledger → verify, а figures — от соответствующих JSON. Проверка: удалить только generated intermediates в копии и сравнить последовательную и parallel сборки.

`results/p1/claim_ledger.json`, C7: `protocol_before_data_strict=false`, `status=weakened`, поля `match` нет. Это полезное ограничение, а не подтверждение строгой хронологии. `Makefile:verify` принимает отсутствие recheck или `match` по умолчанию за успех; `assert` ещё и отключается при Python optimization. P0: явная схема по типу claim (`matched`, `weakened`, `not_checked`, `failed`), обязательный boolean для численного recheck и обычный nonzero exit при нарушении; выводить weakened отдельно, сохраняя исходный verdict.

## Manifest и supplementary
[verified] `src/p1_build_manifest.py` сортирует пути, считает полный SHA-256 по байтам дерева и исключает сам MANIFEST, caches, `release/`, preprint builds и `reproduce.log`. Это filesystem walk, не список shipped inputs: новый локальный файл попадёт при регенерации, но `Makefile:verify_manifest` не заметит его при проверке старого списка. Digest обнаруживает drift относительно доверенного списка, не удостоверяет автора. Не лечить исходный mismatch слепым rebuild: сначала проверить изменение `tools/build_supplementary.py`.

[verified] Сопоставление `release/p1-supplementary.zip` с его **внутренним** `MANIFEST`: 438 членов, 515 записей списка, 79 перечисленных путей отсутствуют; оба `LICENSE*` отличаются по hash, а `SUPPLEMENTARY-README.md` не перечислен. Причина в разных объектах проверки: `tools/build_supplementary.py` исключает LaTeX и private metadata, преобразует лицензии, но копирует корневой список без изменения. Reviewer не может проверить целостность этой поставки заявленной командой. P0: manifest финального staging после анонимизации; сравнить множество членов ZIP с manifest плюс сам manifest, затем проверить каждый digest из ZIP.

`tools/build_supplementary.py` сохраняет attribution и C9 input, проверяет aliases, но basename fallback может принять одноимённый чужой файл. Состав включает untracked non-ignored; `startswith` применяется даже к именам отдельных файлов. Identity scan выполняется до упаковки по extension allowlist и фиксированному regex; пропускает имена членов, Makefile, PDF metadata и ошибки чтения. Это контроль известных маркеров, не доказательство анонимности. Размер сверх cap лишь печатается, не меняя exit status. P0: положительный список поставки, точные canonical paths вместо basename, fail closed при пропуске/ошибке/превышении cap, проверка текстов, имён и PDF metadata в готовом временном ZIP; публиковать через atomic rename только после PASS. Negative fixtures: подложить одноимённый файл, identity marker в имени и заведомо малый size cap; каждый случай должен блокировать выпуск.

## Решение и appendix
Рекомендация: не объявлять supplementary проверенным по SHA-256 до устранения P0. Научные verdict оставить без изменений.

| Приоритет | Приёмочный опыт | Что меняет |
|---|---|---|
| P0, до передачи reviewer | В пустой каталог распаковать точный release ZIP; сверить собственный manifest **до** запуска, прогнать negative fixtures для ledger, утечки и размера. | Разрешает утверждать целостность именно переданного пакета. |
| P1, до заявления clone-reproduce | В чистом venv без sibling checkout выполнить serial/parallel rebuild; сравнить JSON, декодированные страницы PDF и отдельно byte hashes. Зафиксировать версии и запретить undeclared inputs. | Отделяет переносимость среды от совпадения байтов; текущий прогон проверил только путь checkout. |
| P2, для сопровождения | Завести таблицу `output → owner → inputs → consumers → equivalence`; убрать glob-копирование неиспользуемых PDF (`paper/figures_to_pdf.py`) в пользу списка нужных фигур. | Снижает риск переноса stale outputs между статьями. |

Все предложенные опыты локальные, API $0; оценка wall-time после реализации fixtures: минуты для ZIP, несколько минут для пары rebuild при готовых зависимостях (измеренный одиночный запуск выше); cold install не измерен.

**Что вынести в appendix.** Для P1 показать цепочку `preds → replication → claim → independent recheck` с примером `C7` как ограничения, а не PASS (`results/p1/claim_ledger.json`). Для P2 отдельно назвать recheck из shipped per-row predictions, не retraining; для P3 развести routing и within-task diagnostic (`Makefile:p2a_check,p3_routing,p3_diag`). В общем reproducibility statement указать точку входа и границу: исходные predictions поставляются, сбор данных опционален, проверка hash списка отдельна. Внутренний design bibliography и правила упаковки уместнее описать в artifact README, чем выдавать их за научный вклад.
