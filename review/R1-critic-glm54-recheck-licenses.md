# R1 data-licences recheck (adversarial, GLM-5.4) — 2026-12-18

Repo: lqm-evidence @ dc62831 (+ uncommitted: Makefile `r1_recheck`, deviations.log, p1_build_manifest.py).
READ-ONLY review; единственный созданный файл — этот отчёт.

## Verdict: REVISE (pass 1 @ dc62831) → PASS WITH FIXES (pass 2 @ a70ca03, см. «Второй проход» в конце)

---

F1–F5 исправлены частично. Первоисточники и sha256 верны (все 8 файлов
`planning/license-sources/` сверены `shasum -a 256`; Binance и CoinMetrics
перепроверены live: HTTP 200, sha256 совпадают). FRED-находка родителя
подтверждается текстом §II/§III. Но (а) carve-out не попал в генерируемый
`SUPPLEMENTARY-README.md` и в `LICENSE-DATA` — оба shipped в архиве рядом с
NC-SA-файлами; (б) решение по FRED сформулировано как запрет *редистрибуции*,
тогда как §II — запрет *использования*, и утверждение «ships only aggregate S2
result JSON» фактически неверно; (в) record-level `license` для main-компонента
остался `cc-by-4.0`; (г) P1-D1 `preds_real.json` содержит восстанавливаемые
raw closes 53 активов с exchange-priority binance>bybit>okx и без записи
exchange per asset.

## Подтверждение исправлений F1–F5

| F | Статус | Проверено |
|---|---|---|
| F1/F4 carve-out | ЧАСТИЧНО | DATA-SOURCES §6, .zenodo.json notes, hf-evidence-card §R1, P1 AppD (стр. 394), P3 (стр. 161), replication (стр. 18) — 5 групп перечислены одинаково, attribution Binance Vision / binance-public-data есть. **НЕТ** в `release/SUPPLEMENTARY-README.md` (0 hits `BY-NC-SA`/`carve-out`), **НЕТ** в `LICENSE-DATA` и `README.md` (см. M2, M3). |
| F2 HF card | OK | `release/hf-evidence-card.md:72-103` — R1/NC split + carve-out + FRED + blockchain.com. Front-matter `license: cc-by-4.0` не менялся (см. M4). |
| F3 licence files | OK с MINOR | `LICENSE-UCI321`, `LICENSE-FRED` существуют, текст корректен; `LICENSE-audit.md` §7.1–7.6 содержит URL/дату/размер/sha256; все sha256 совпали. Остаток F3(c): `LICENSE-NC-BINANCE:20-21` и `LICENSE-NC-COINMETRICS:16-17` по-прежнему ссылаются на URL, которые не были fetched, с датой «2026-12-01» (m1). |
| F5 NC card | OK с MINOR | front-matter `license: other`, `license_name: lqm-r1-nc-mixed`, per-part таблица корректна. `license_link: LICENSE-NC-BINANCE` — относительный путь; HF ожидает URL (m4). |
| FRED no-redistribution | Подтверждено текстом, но решение неполное | См. ниже и M1. |

### FRED — сверка с архивом `planning/license-sources/fred-terms.html`
(sha256 `05eeab4d…` совпадает; HTTP 200 при fetch родителя не перепроверял, текст
читал из архива.)

- §II: «All use of FRED data—including non-commercial, educational, and personal
  use—is subject to the following prohibitions. You may NOT … Use the FRED®
  Services or FRED® Content in connection with the development or training of any
  software program or system or machine learning, including … artificial
  intelligence». — **Запрет использования (ML-training) подтверждён**, включая
  NC/educational.
- §III: «Copyrighted: Pre-approval required … without first obtaining the express
  written permission of the copyright holder, the information may only be used for
  non-commercial educational or personal use»; «Public Domain: Citation Requested
  … may be used without permission, provided you do not engage in any prohibited
  use». — Подтверждено: public-domain статус DGS10/DCOILWTICO/DTWEXBGS **не**
  отменяет §II.
- Страницы серий: VIXCLS «Copyright, 2016, Chicago Board Options Exchange, Inc.
  Reprinted with permission»; DGS10/DCOILWTICO/DTWEXBGS — «Public Domain: Citation
  Requested». Подтверждено.
- Консервативное решение «raw FRED не ship нигде» корректно и консистентно в
  DATA-SOURCES §6, LICENSE-FRED, LICENSE-audit §7.4, HF card, P1, P3, replication,
  deviations.log:56. НО см. M1: §II запрещает *use*, а не только redistribution.

## Находки

### M1 — MAJOR — FRED §II: решение адресует redistribution, а текст запрещает use; «only aggregate S2 result JSON» — неверно
- `release/nc-deposit/LICENSE-FRED:19-25`: «R1 trains ridge verifier heads on these series, which falls under this prohibition» — репозиторий сам признаёт, что *использование* попало под запрет. Не-распространение raw не снимает это: S2-вердикт (r1_result.json strata.S2) — результат запрещённого use.
- `DATA-SOURCES.md:97` и `:131-133`, `LICENSE-FRED:48-52`, `hf-evidence-card.md:84-85`, `P1-draft.md:394`, `P3:161`, `replication:18`: «only aggregate S2 result JSON ships in the main component, no raw series». Фактически в main-компонент (zip + MANIFEST) входят S2-derived артефакты: `data/r1/cache_S2_seed{0,1,2}_d.npz` (per-task d_X/d_placebo + cluster), `results/r1/r1_choices_S2_seed*.json` (543 eval_task_ids с series+start+cluster, d_by_cluster, tool_scores ≈200 KB ridge-head predictions, placebo_perm), `results/r1/q1_inventory.json` §S2, `results/r1/q2_power.json` §S2, `data/r1/provenance.json` (FRED url+sha256). Это не «aggregate result JSON only».
- Почему дефект: (1) фактическая неточность disclosure в 7 файлах; (2) все эти файлы — производные запрещённого use; и они не покрыты никаким licence-статусом (не CC BY, не NC — FRED terms не дают права перераспространять Content/производные без разрешения).
- Правка: (a) либо получить письменное разрешение St. Louis Fed (terms предполагают contact) и задокументировать; (b) консервативно — убрать S2-derived файлы из shipped-компонента целиком (d.npz S2, r1_choices_S2_*, q1/q2 §S2, strata.S2 в r1_result.json — или оставить r1_result.json с S2-блоком, помеченным «withdrawn: FRED §II»), обновить MANIFEST/zip, записать в deviations.log; (c) в P1 AppD/P3/replication переформулировать: «FRED Terms §II prohibit ML-training use; S2 results are reported for transparency from a single pre-registered run and all S2 artifacts except the aggregate verdict are withheld; no FRED content or derivative is redistributed under any licence». Вердикт INCONCLUSIVE не меняется.

### M2 — MAJOR — F1 не исправлен там, куда указывал критик: генерируемый SUPPLEMENTARY-README без carve-out; ложная cross-reference
- `tools/build_supplementary.py:222-226` (строка-шаблон README): «Generated data artifacts: CC-BY-4.0 (`LICENSE-DATA`). Third-party datasets keep their upstream licences…» — без carve-out. `release/SUPPLEMENTARY-README.md:4598-4600` — то же; в архиве `p1-supplementary.zip` SUPPLEMENTARY-README.md: 0 hits `BY-NC-SA`/`carve-out`.
- `DATA-SOURCES.md:125-126`: «The same carve-out is mirrored in `release/SUPPLEMENTARY-README.md`, `.zenodo.json` notes and `release/hf-evidence-card.md`» — для SUPPLEMENTARY-README **ложь**. `audits/r1_scripts/deviations.log:56` повторяет то же утверждение.
- `build_supplementary.py:38` и README-строка `:4594`: «(Binance, CoinMetrics Community, UCI 321) carries NC/research-only upstream terms» — UCI 321 = CC BY 4.0, не research-only (LICENSE-audit §7.3 сам фиксирует, что «360 research-only» было ошибкой).
- Смягчение: DATA-SOURCES.md *внутри* zip (пересобран 12:30) carve-out содержит (4 hits).
- Правка: добавить в шаблон README (после «## Licences») абзац carve-out + «FRED raw and S2 derivatives: see LICENSE-FRED / DATA-SOURCES §6» + «blockchain.com never redistributed»; исправить «UCI research-only» → «UCI 321 CC BY 4.0»; пересобрать zip/MANIFEST.

### M3 — MAJOR — `LICENSE-DATA` и `README.md` объявляют все производные CC BY 4.0 без carve-out
- `LICENSE-DATA:6-8`: «synthetic datasets, derived metrics, raw prediction dumps, figures and audit artifacts produced by the code in this repository are licensed under CC BY 4.0»; таблица scope-limit (`:33-37`) не содержит R1-строк. Файл shipped в zip рядом с `cache_*_d.npz`, `registry.json`, `r1_choices_*`.
- `README.md:84-93`: «Synthetic data and derived artifacts generated by this repository: CC-BY-4.0» — R1 не упомянут.
- Правка: в LICENSE-DATA scope-limit добавить строки: «R1 S1 Binance-derived (5 groups, DATA-SOURCES §6) — CC BY-NC-SA 4.0, attribution Binance Vision»; «R1 S4 CoinMetrics-derived — CC BY-NC 4.0» (см. M5); «R1 FRED — not redistributed, see release/nc-deposit/LICENSE-FRED». В README — одна строка-указатель.

### M4 — MAJOR — Record-level license main-компонента остался `cc-by-4.0`; `license_link` NC-карты не URL
- `.zenodo.json:10` `"license": "cc-by-4.0"`; `release/hf-evidence-card.md:2` `license: cc-by-4.0`. Оба депозита теперь содержат NC-SA-файлы. Логика F5 (`license: other` для mixed) применена к NC-карте, но не к main. Пользователь, берущий `r1_result.json` по метаданным записи, получит CC BY 4.0 — прямое противоречие с Binance §4.5 «remains licensed under the identical CC BY-NC-SA 4.0 terms».
- `release/nc-deposit/README.md:4` `license_link: LICENSE-NC-BINANCE` — HF валидирует `license_link` как URL; относительное имя файла невалидно. Правка: `https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode` (или URL файла после публикации).
- Правка по main: либо (a) перенести 5 групп в NC-депозит (main хранит только те артефакты, которые нужны для paper-чисел без NC-контента — тогда r1_result.json тоже NC-SA и остаётся в NC), либо (b) Zenodo `license: other` + `license_name`/notes с mixed-таблицей, HF front-matter `license: other` + `license_name: lqm-main-mixed`.

### M5 — MAJOR — Carve-out смешивает страты: S4 (CoinMetrics) без attribution, S3 (UCI) over-restricted, S2 (FRED) под CC-лицензией
- Glob-группы `data/r1/cache_*_seed*_d.npz`, `results/r1/r1_choices_*.json`, `results/r1/q1_inventory.json`, `results/r1/r1_result.json` содержат S1/S2/S3/S4. Текст carve-out (DATA-SOURCES:113-121, zenodo notes, HF card:89-98) attributирует их целиком Binance Vision и лицензирует CC BY-NC-SA 4.0.
- S4: те же классы артефактов — производные CoinMetrics Community (CC BY-NC 4.0). По консервативной логике, применённой к Binance, они тоже derivatives → требуется attribution Coin Metrics (CC BY-NC 4.0 §3(a)(1)); в main-компоненте attribution только Binance. S3: UCI CC BY 4.0 derivatives помечены NC-SA — over-restrictive, но неточно. S2: FRED-derived помечены CC-лицензией, на которую репозиторий не имеет права (см. M1).
- Правка: per-stratum под-таблица внутри carve-out: S1 → CC BY-NC-SA 4.0 (Binance Vision); S3 → CC BY 4.0 (UCI 321, Artur Trindade); S4 → CC BY-NC 4.0 (Coin Metrics); S2 → withheld / no licence (FRED). Если файл смешивает страты (r1_result.json, q1_inventory.json) — указать «mixed; dominant restriction CC BY-NC-SA 4.0; attribution: Binance Vision, Coin Metrics, UCI ML Repository 321».

### M6 — MAJOR (неопределённость) — P1-D1 `preds_real.json` содержит восстанавливаемые raw daily closes; exchange provenance не записан
- `results/p1/preds_real.json` (22 MB, shipped в zip): каждая запись D1 имеет `sy`, `qy` (normalized), `ym`, `ys`. Raw close = `ym + ys*value` — точное восстановление дневных закрытий 53 активов (train ×2 + eval ×1 × 5 seeds). Пример seed0/1000PEPE: sy[0]=1.9896, ym=0.00343, ys=0.000459 → close ≈ 0.00426.
- `DATA-SOURCES.md:65-70`: «Those raw candles are **not redistributed here**» — фактически неверно: они перераспределяются в обратимом виде.
- `src/p1_collect_real.py:122`: `prio = {"binance": 0, "bybit": 1, "okx": 2}` — приоритет Binance; per-asset `exchange` в `preds_real.json` не сохраняется (только в памяти коллектора), значит нельзя определить, какие из 53 активов — Binance.
- Почему дефект: (1) statement DATA-SOURCES §4 неточен; (2) если часть closes — из Binance (vision или REST), main-компонент содержит Binance-derived данные под CC-BY-4.0 — тот же класс F4, для P1; (3) по Bybit/OKX terms редистрибуция их данных под CC BY 4.0 также не проверялась.
- Не проверено: каким API собирался screener DB и распространяются ли Vision Dataset Terms на REST-API данные (§1.2: Vision Terms supplemental к Binance Terms of Use; §2.1 охватывает data.binance.vision «and associated endpoints»). Отсюда MAJOR-неопределённость, не BLOCKER.
- Правка: (a) записать per-asset exchange в provenance D1 (повторный запуск `p1_collect_real.py` не нужен — достаточно лога/снимка screener DB, если он сохранился; иначе явно задокументировать «exchange per asset unrecorded»); (b) для Binance-derived активов применить тот же per-file carve-out (CC BY-NC-SA 4.0) к `preds_real.json` — или заменить `sy/qy/ym/ys` на необратимые производные, если `make reproduce` это допускает (`p1_run_replication_v2.py:27-28` использует `ym/ys/sy` в `make reproduce` — простое удаление полей сломает reproduce; вариант — ship `sy/qy` без `ym/ys` и держать `ym/ys` в NC-депозите, либо распространять весь `preds_real.json` под CC BY-NC-SA 4.0 с attribution Binance Vision); (c) исправить §4: «raw candles are redistributed only in normalised form that is exactly invertible (ym, ys shipped)».

### m1 — MINOR — LICENSE-NC-* ссылаются на не-fetched URL с датой «fetched 2026-12-01»
- `LICENSE-NC-BINANCE:20-21`: binance.com/en/legal/data-terms — по §7.1 отдаёт 202/403, primary = GitHub-копия (fetched 2026-12-18). `LICENSE-NC-COINMETRICS:16-17`: coinmetrics.io/community-data/ — 403 non-browser, primary = GitHub LICENSE (2026-12-18). Остаток F3(c)/F10. Правка: заменить URL/даты на те, что в §7.1/§7.2, добавить sha256.

### m2 — MINOR — `data/r1/provenance.json` (shipped) FRED-записи: `license: "per-series (audit before release)"` — аудит завершён, поле не обновлено
- Правка: `NO-REDISTRIBUTION (FRED ToU §II/§III, decision 2026-12-18)`; то же для пояснений в `LICENSE-FRED`.

### m3 — MINOR — CoinMetrics: данные брались из community-api, а LICENSE — из GitHub CSV-репозитория
- `R1-data-requirements.md:71-72`: primary = `community-api.coinmetrics.io`, GitHub CSV — только cross-check. Лицензия CC BY-NC 4.0 взята из `coinmetrics/data` LICENSE (verified), но страница community-data, которая лицензирует API-данные, не заархивирована (403). Правка: в `LICENSE-NC-COINMETRICS` явно: «data obtained from Coin Metrics Community API; licence statement taken from the Coin Metrics-published LICENSE of coinmetrics/data; community-data page not archived (403)».

### m4 — MINOR — NC card `license_link` не URL — см. M4.

### NIT
- В zip shipped HTML-страницы FRED (5 × 76–132 KB) с site chrome; не секрет, но FRED-страницы — не CC-контент. Достаточно text-extract + sha256. Скан на секреты: только `_ga` cookie-clearing JS; csrf/session/api-key/email/author-name — 0 hits. OK.
- `git status`: uncommitted `Makefile` (`r1_recheck` target), `deviations.log`, `p1_build_manifest.py` — не лицензионные, но deviations.log:56 содержит ложное «SUPP-README» (M2); править до коммита.

## Что проверено и чисто
- sha256 всех 8 файлов `planning/license-sources/` совпадают с §7 (binance 99c4921d…, coinmetrics 197c6cdd…, fred-terms 05eeab4d…, VIXCLS 8cf47c7b…, DGS10 f0b8ad30…, DCOILWTICO 8a0c0c8e…, DTWEXBGS ceb4dc2a…, UCI 16accccf…).
- Live refetch: Binance TERMS_AND_CONDITIONS.md (200, 9807 B, sha совпал), CoinMetrics LICENSE (200, 289 B, sha совпал). Версия 1.0 / Last Updated 2026-08-26, §2.4, §3.1, §4.5 — цитаты в репо точные.
- UCI 321: страница содержит «licensed under a Creative Commons Attribution 4.0 International (CC BY 4.0) license», DOI 10.24432/C58C86, Artur Trindade — LICENSE-UCI321 корректен.
- Binance raw (`data/r1/raw/`), FRED csv, tasks_*.json.gz, feats/preds caches — отсутствуют в `p1-supplementary.zip` (EXCLUDE_PREFIXES + .gitignore:16-18). blockchain_com — только url+sha256 в provenance.
- Fetch-логи (`fetch_fred.log`, `fetch_cm.log`) — без ключей/токенов.
- `R1-protocol.md` §9 (frozen) не правлен — решение зафиксировано в deviations.log.

---

# ВТОРОЙ ПРОХОД (recheck, @ a70ca03, 2026-12-18)

Задача: проверить, закрыты ли M1–M6/m1–m4 и F1–F5 после исправлений родителя
(`56ea472` → `fe230cb` → `a70ca03`), и найти новые дефекты. READ-ONLY.

## Verdict (pass 2): PASS WITH FIXES

F1–F5 как формулированы родителем закрыты корректно в 7 документах, все 8 sha256
совпадают, первоисточники Binance/CoinMetrics/UCI/FRED сверены с архивом и
(для FRED VIXCLS) с live-страницей. НО: из шести MAJOR первого прохода после
родительских правок **не закрыт ни один** — M1–M6 и m1–m4 воспроизводятся на
`a70ca03` без изменений; плюс одна новая фактическая ошибка в FRED-находке
(N1). Deposits (HF/Zenodo) создавать нельзя, пока M1/M2/M3/M4/M6 не закрыты.

## Повторная проверка первого прохода на a70ca03

| ID | Статус | Что проверено сейчас |
|---|---|---|
| M1 FRED §II = запрет use; «only aggregate S2 result JSON» неверно | **ОТКРЫТ** | `release/p1-supplementary.zip` (пересобран 12:47) по-прежнему содержит `results/r1/r1_choices_S2_seed{0,1,2}.json` (271 KB каждый: 543 eval_task_ids, tool_scores, placebo_perm, fold_months) и `data/r1/cache_S2_seed*_d.npz`; `r1_result.json` содержит `strata.S2` с per_seed/delta. Это не «aggregate result JSON only». `LICENSE-FRED:19-25` по-прежнему сам признаёт, что R1 trains ridge heads on these series. |
| M2 SUPPLEMENTARY-README без carve-out; ложная cross-reference | **ОТКРЫТ** | `release/SUPPLEMENTARY-README.md:85-87` (секция Licences): 0 hits `carve-out`/`BY-NC-SA`/`FRED`; внутри zip — то же (0 hits). `DATA-SOURCES.md:125-126` и `deviations.log` (запись critic-finding-F1-F4) по-прежнему утверждают, что carve-out «mirrored in release/SUPPLEMENTARY-README.md», `hf-evidence-card.md:103` — «see release/SUPPLEMENTARY-README.md (Licences)». Шаблон `tools/build_supplementary.py:36-38, 210`: «UCI research-only» не исправлено (UCI 321 = CC BY 4.0), carve-out в шаблон не добавлен. |
| M3 LICENSE-DATA / README без carve-out | **ОТКРЫТ** | `LICENSE-DATA` (grep `R1\|Binance\|FRED\|carve`) — 0 hits; scope-limit таблица содержит только OpenML/UCI 501/275/Monash. `README.md` — 0 hits. Оба файла shipped в zip рядом с NC-SA-файлами. |
| M4 record-level license main = cc-by-4.0; NC `license_link` не URL | **ОТКРЫТ** | `.zenodo.json:10` `cc-by-4.0`; `release/hf-evidence-card.md:2` `license: cc-by-4.0`; `release/nc-deposit/README.md:4` `license_link: LICENSE-NC-BINANCE` (относительный путь). |
| M5 carve-out смешивает страты (S4 CoinMetrics без attribution; S3 over-restricted; S2 под CC) | **ОТКРЫТ** | `hf-evidence-card.md:89-98`, DATA-SOURCES:113-121, zenodo notes — glob-группы `cache_*_seed*_d.npz`, `r1_choices_*.json`, `q1_inventory.json`, `r1_result.json` по-прежнему атрибутируются целиком Binance Vision и лицензируются CC BY-NC-SA 4.0, хотя содержат S1/S2/S3/S4. Coin Metrics в attribution NC-депозита есть (`:86`), в carve-out — нет. |
| M6 preds_real.json обратим; exchange per asset не записан | **ОТКРЫТ, подтверждён по данным** | `results/p1/preds_real.json` (21.97 MB, в zip): записи D1 содержат `sx/sy/qx/qy` + `ym`/`ys` → `close = ym + ys·y` точно восстанавливает дневные закрытия 53 активов × 5 seeds. Поля `exchange` нет ни в одной записи; `src/p1_collect_real.py:122` `prio = {"binance": 0, "bybit": 1, "okx": 2}`, `:151` сохраняет exchange только в памяти коллектора. DATA-SOURCES §4 «raw candles are not redistributed here» фактически неверно. |
| m1 LICENSE-NC-* ссылаются на не-fetched URL с датой 2026-12-01 | **ОТКРЫТ** | `LICENSE-NC-BINANCE:20-21` → binance.com/en/legal/data-terms «fetched and archived 2026-12-01»; архив фактически `planning/license-sources/binance-TERMS_AND_CONDITIONS.md` (GitHub-копия, 2026-12-18, sha256 99c4921d…). `LICENSE-NC-COINMETRICS:16-17` → coinmetrics.io/community-data «archived 2026-12-01»; архив этой страницы не существует, есть только GitHub LICENSE. |
| m2 provenance.json `license: "per-series (audit before release)"` | **ОТКРЫТ** | `data/r1/provenance.json` (tracked, в zip): все 4 FRED-записи по-прежнему `"per-series (audit before release)"`. |
| m3 CoinMetrics API vs GitHub LICENSE | **ОТКРЫТ** | без изменений. |
| m4 NC `license_link` | **ОТКРЫТ** | = M4. |

F1–F5 (в объёме, который заявлял родитель): подтверждено. DATA-SOURCES §6,
hf-evidence-card:72-103, zenodo notes, nc-deposit/README:1-14/36-46, P1:394,
P3:161, replication:18 — пять групп, CC BY-NC-SA 4.0, attribution Binance
Vision / binance-public-data; противоречий «CC BY 4.0» для этих пяти групп
в этих файлах нет.

## Новые находки pass 2

### N1 — MAJOR — VIXCLS: класс авторских прав указан неверно («Pre-approval required» → фактически «Copyrighted: Citation Required»)

- Где: `planning/LICENSE-audit.md:127-128`; `release/nc-deposit/LICENSE-FRED:29-33`; `DATA-SOURCES.md:97`; `release/hf-evidence-card.md:82`; `release/nc-deposit/README.md:34,64-66`; `.zenodo.json` notes; `paper/P1-draft.md:394`; `review/R1-replication-section-en.md:18`; `protocols/R1-protocol.md:100` (frozen — не править).
- В репо: VIXCLS «Copyrighted: Pre-approval required».
- Первоисточник (архив `planning/license-sources/fred-VIXCLS.html`, sha256 8cf47c7b… — совпадает): метка **«Copyrighted: Citation Required»** (4 вхождения в raw html), **0** вхождений «Pre-approval». Notes: «Copyright, 2016, Chicago Board Options Exchange, Inc. Reprinted with permission.» Live fetch `https://fred.stlouisfed.org/series/VIXCLS` 2026-12-18 — та же метка. (Замечание pass 1 в строке 46-48 этого файла цитировало только notes, метку не сверяло.)
- Почему дефект: FRED §III различает три класса с разными условиями; репо в «verified»-файле указывает класс, которого нет в источнике. Правило родителя «значения из документации считать авторитетными» нарушено.
- Меняет ли решение: **нет**. §II запрещает ML-training use любого FRED Content независимо от класса; VIXCLS — third-party copyright © CBOE; «Reprinted with permission» на FRED не даёт нам права onward redistribution. No-redistribution остаётся корректным.
- Правка: во всех 8+ местах заменить на: *VIXCLS — FRED copyright label "Copyrighted: Citation Required"; © Chicago Board Options Exchange, Inc.; series note "Reprinted with permission". FRED does not grant onward redistribution rights.* Основание решения: §II + third-party copyright, не класс «pre-approval».

### N2 — MINOR — паттерн `cache_*_d.npz` в NC-карте неточен

- `release/nc-deposit/README.md:60` пишет «`cache_*_d.npz`»; фактические файлы — `cache_S{1..4}_seed{0,1,2}_d.npz` (12 шт.), glob `cache_*_seed*_d.npz` раскрывается ровно в них (проверено). `cache_S1_d.npz` не существует. Правка: единый литеральный вид `data/r1/cache_S{1..4}_seed{0,1,2}_d.npz (12 files)`.

### N3 — MINOR — NC-карта: «regenerable caches may be included» без исключения S2

- `release/nc-deposit/README.md:53-55`. Для Binance/CoinMetrics/UCI 321 корректно; для S2 (FRED-derived) противоречит `LICENSE-FRED:9`. Правка: добавить «S2 (FRED-derived) feats/preds/tasks caches are excluded and must not be added to this deposit».

### N4 — MINOR — FRED-derived caches tracked в git под repo-level CC-BY-4.0

- `git ls-files data/r1/cache_S2*` → 10 файлов (`cache_S2_{train,dev,eval}_{feats,preds}.npz`, `cache_S2_train_labels.npz`, `cache_S2_seed*_d.npz`) + `data/r1/tasks_S2.json.gz`. `cache_S2_train_feats.npz` = X 7812×23, вычислен из четырёх FRED-серий. Ни carve-out (только `cache_*_seed*_d.npz`), ни FRED-исключение их не покрывают; публичный GitHub-репозиторий (`.zenodo.json`/`CITATION.cff` → github.com/Ahilles583/lqm-evidence) распространяет их под CC-BY-4.0. Subset of M1 (use vs redistribution) с точки зрения git-компонента; закрывается решением M1.

## Проверено и чисто (pass 2)

- sha256: все 8 `planning/license-sources/*` совпадают с LICENSE-audit §7 и MANIFEST (`shasum -a 256`).
- Binance TERMS: v1.0, Last Updated 2026-08-26; §2.4 «derived from, calculated with, or extracted from»; §3.1 CC BY-NC-SA 4.0; §4.5 attribution + identical licence — цитаты точны.
- FRED terms §II (line 520 архива): prohibition дословно подтверждена; вводная строка «All use of FRED data—including non-commercial, educational, and personal use—is subject to the following prohibitions». «Public Domain: Citation requested … may be used without permission, provided you do not engage in any prohibited use» — public-domain статус DGS10/DCOILWTICO/DTWEXBGS не отменяет §II. Решение no-redistribution консервативно и корректно; его следует формулировать как terms-of-use ограничение, а не copyright.
- CoinMetrics LICENSE — CC BY-NC 4.0, как процитировано. UCI 321 — CC BY 4.0, DOI 10.24432/C58C86, Artur Trindade, подтверждено в архиве страницы.
- Секреты/identity в `planning/license-sources/*`: key/secret/token/password — только boilerplate-текст FRED ToU; csrf/session/api-key/email/author-name — 0 hits. `sergei/klishin` — 0 hits.
- `release/nc-deposit/LICENSE-NC-*` содержат «Copyright 2026 Sergei Klishin» — корректно для именованного NC-депозита; в `p1-supplementary.zip` этих файлов нет (0 matches) — anon-утечки нет.
- `p1-supplementary.zip` не содержит `data/r1/raw/`, `uci321_hourly/`, NC licence files, `LICENSE-FRED`.
- `.zenodo.json` top-level `cc-by-4.0` + carve-out в notes — единственная опция Zenodo для mixed deposit; notes корректны. Но см. M4: метаданные записи и HF front-matter всё ещё обещают CC BY 4.0 для всего депозита.
