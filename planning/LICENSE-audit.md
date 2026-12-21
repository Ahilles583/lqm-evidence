# Аудит лицензий данных для публичного релиза (2026-11-20)

Статус: ЗАВЕРШЁН для всех датасетов, используемых в P1/P2/P3.
Метод: первоисточники (OpenML API v1, UCI API + HTML, HF README frontmatter,
Zenodo record через браузер — curl к Zenodo даёт 403). Значения не по памяти.

## 1. P2-A: OpenML tabular (data/p2a/, sources.json)

| ID | Имя | OpenML licence | Условия первоисточника | Вердикт |
|----|-----|----------------|------------------------|---------|
| 531 | boston | Public | Harrison & Rubinfeld (1978), J. Environ. Econ. Manage. 5:81-102; классический public benchmark | OK, атрибуция в карточке |
| 195 | auto_price | Public | UCI ML Repository (original_data_url: ics.uci.edu/~mlearn); донор Jeff Schlimmer, 1985 | OK, атрибуция UCI |
| 505 | tecator | Public | **Permission note Tecator AB**: public domain; редистрибуция разрешена ТОЛЬКО с приложенной permission note; при публикации упомянуть instrument/company (Tecator); просьба выслать preprint Karin Thente (адрес 1990-х, историческая) | OK с условиями: (а) приложить полный permission note к любому редистрибутируемому файлу, (б) упомянуть Tecator в P2 EN/RU §данные |
| 549 | strikes | Public | Bruce Western, StatLib 1999; явное «Permission is given by the author to freely use and redistribute these data» | OK, атрибуция Western |

Источник: `https://www.openml.org/api/v1/json/data/{531,195,505,549}` (fetched 2026-11-20,
полные descriptions в `~/.hermes/cache/scratch/lic2.txt`, `lic3.txt`).
Локальные `data/p2a/sources.json` уже содержат licence=Public и md5 — согласованы с API.

**Действие для Tecator:** permission note (текст из OpenML description §1) включить в
HF dataset card и в архив Zenodo рядом с dataset_505.pq; в P2 добавить упоминание
«Tecator Infratec Food and Feed Analyzer (Tecator AB)» в описание данных.
Просьба о preprint — историческая (адрес Tecator AB 1990-х), не блокер; noted.

**Boston ethics note (не лицензия):** датасет содержит признак B (расовый состав),
критикуется в литературе; в P2 используется только MEDV-таргет и числовые признаки.
В HF-карточке добавить стандартную оговорку об этическом использовании (как в sklearn).

## 2. Q0/M1/M4: UCI (data/expansion/, provenance.json)

| UCI ID | Имя | Лицензия | Проверка |
|--------|-----|----------|----------|
| 501 | Beijing Multi-Site Air Quality (Song Chen) | **CC BY 4.0** | HTML archive.ics.uci.edu/dataset/501 → creativecommons.org/licenses/by/4.0 [verified] |
| 275 | Bike Sharing | **CC BY 4.0** | HTML archive.ics.uci.edu/dataset/275 → creativecommons.org/licenses/by/4.0 [verified] |

UCI API (`/api/dataset?id=`) поля license не отдаёт (None) — лицензия взята с HTML-страницы
датасета (рендерится из того же реестра). Требуется атрибуция: Song Chen (501);
Fanaee-T & Gama (275, citation из UCI-страницы — добавить при подготовке карточки).
zip_sha256 зафиксированы в provenance.json — редистрибуция с атрибуцией OK.

## 3. P1 Monash (data/monash/, MANIFEST.json; HF-зеркало autogluon/chronos_datasets)

HF README frontmatter per-config license [verified 2026-11-20]:

| Config | Лицензия в HF README | Первоисточник |
|--------|----------------------|---------------|
| monash_tourism_monthly | CC BY 4.0 | zenodo.org/communities/forecasting |
| monash_hospital | CC BY 4.0 |zenodo.org/communities/forecasting |
| monash_cif_2016 | CC BY 4.0 | zenodo.org/communities/forecasting |
| monash_fred_md | CC BY 4.0 | zenodo.org/communities/forecasting |
| monash_m3_monthly | CC BY 4.0 | zenodo.org/communities/forecasting |
| nn5 (daily) | **(none) в HF README** | **Zenodo record 4656110 «NN5 Daily Dataset (with Missing Values)» (Godahewa, Bergmeir, Webb et al., Monash repository): Creative Commons Attribution 4.0 International [verified через браузер 2026-11-20]** |

HF-зеркало помечено `license: other` на уровне repo — per-config лицензии авторитетнее;
для nn5 лицензия подтверждена на оригинальном Zenodo-депозите (curl 403 → браузер).
Все 6 датасетов: **CC BY 4.0**, редистрибуция OK с атрибуцией Monash Time Series
Forecasting Repository (Godahewa et al. 2021, arXiv:2105.06643 — ID уточнить при
подготовке карточки, не вставлять по памяти).

## 4. Синтетические данные (P1 g0v3, P3 пулы, M1/M4)

Генерируются кодом репозитория (`src/train_g0v3.py`, `data_seed = seed*100 + gidx`).
Лицензия = лицензия нашего кода/данных — **ожидает решения пользователя**
(предложение: код MIT или Apache-2.0; синтетические данные CC BY 4.0 или CC0).

## 5. Итог и блокеры

- Все внешние датасеты (4 OpenML + 2 UCI + 6 Monash) — редистрибуция РАЗРЕШЕНА:
  Public/permission (OpenML), CC BY 4.0 (UCI, Monash).
- Обязательные условия: (1) Tecator permission note прикладывать к файлу + упоминание
  компании в статье; (2) атрибуция CC BY 4.0 для UCI/Monash во всех карточках и Zenodo;
  (3) атрибуция Harrison-Rubinfeld / UCI / Western для OpenML.
- Открыто: лицензия нашего кода и синтетики — решение пользователя.
- HF dataset card «license» для смешанного repo: `other` + per-source список в карточке
  (как у chronos_datasets) либо отдельные repo по лицензиям — решить при упаковке.

## 7. R1 real-domain replication — аудит лицензий (2026-12-18, data-licences critic F3)

Статус: ЗАВЕРШЁН для R1. Метод: первоисточники fetched 2026-12-18, sha256
зафиксированы ниже; файлы-источники в `planning/license-sources/`.
Этот раздел закрывает dead-reference из `LICENSE-NC-BINANCE` /
`LICENSE-NC-COINMETRICS` («see planning/LICENSE-audit.md», fetched 2026-12-01).

### 7.1 Binance Vision (S1 crypto)
- Terms URL (primary): https://raw.githubusercontent.com/binance/binance-public-data/master/TERMS_AND_CONDITIONS.md
  (GitHub-копия документа, на который ссылается data-портал; binance.com/en/legal/data-terms
  отдаёт 202 curl / 403 extractor — GitHub-копия treated as primary).
- Version: **1.0, Last Updated August 26, 2026** [verified: fetched 2026-12-18, HTTP 200, 9807 B].
- sha256: `99c4921dbe023cd68c1a447775707d621453cc78aec6ac0bfe2e6c06a5114ee0`
- §3.1: CC BY-NC-SA 4.0. §2.4: terms extend to ANY data derived/calculated/extracted
  (incl. models, derivative indicators). §4.5: redistributed derivatives must carry
  Binance Vision attribution AND remain CC BY-NC-SA 4.0.
- РЕШЕНИЕ: raw klines + все derivatives = CC BY-NC-SA 4.0, NC-only, no commercial trading.
  Per-file carve-out для 5 групп артефактов в main component (см. DATA-SOURCES §6,
  SUPPLEMENTARY-README, .zenodo.json, hf-evidence-card) — option A критика F1/F4.

### 7.2 Coin Metrics Community (S4 onchain)
- LICENSE URL (primary): https://raw.githubusercontent.com/coinmetrics/data/master/LICENSE
- Text: «This work by Coin Metrics, Inc is licensed under the Creative Commons
  Attribution-NonCommercial 4.0 International License» [verified: HTTP 200, 289 B].
- sha256: `197c6cdd1642545c2300d4353b1ec4be6a3b888073ad969079c224998cbc0732`
- coinmetrics.io/community-data/ отдаёт 403 non-browser [unverified directly], но
  repo LICENSE — собственная публикация Coin Metrics.
- РЕШЕНИЕ: CC BY-NC 4.0, NC-only, attribution Coin Metrics.

### 7.3 UCI 321 ElectricityLoadDiagrams20112014 (S3 energy)
- Page URL: https://archive.ics.uci.edu/dataset/321/electricityloaddiagrams20112014
- Licence: **CC BY 4.0** [verified: HTTP 200, 75024 B; «Creative Commons Attribution 4.0
  International» на странице]. DOI 10.24432/C58C86. Author: Artur Trindade.
- sha256 (page): `16accccfd6ee47f98018b49eec49451f13a405b67c1cd53b50bac512334ae620`
- РЕШЕНИЕ: CC BY 4.0, may ship in main component; attribution file `LICENSE-UCI321`.
- ПРИМЕЧАНИЕ: UCI 360 Air Quality в R1 НЕ используется (0 references); фактический
  air-quality датасет репо — UCI 501 Beijing (DATA-SOURCES §2, CC BY 4.0). Предположение
  brief «360 research-only» ошибочно и не пропагандируется.

### 7.4 FRED ×4 (S2 macro) — КРИТИЧЕСКОЕ ОГРАНИЧЕНИЕ
- Terms URL: https://fred.stlouisfed.org/legal/terms-of-use
  [verified: HTTP 200, 132203 B, fetched 2026-12-18 — ранее критиком помечен [unverified],
  теперь доступен]. sha256: `05eeab4d6db144c0113bfee9ecc567e12a403b6aad4bbe92e18e933f1e328e7f`
- **§II Prohibited Use (применяется КО ВСЕМУ использованию, включая non-commercial/
  educational/personal):** запрещено использовать FRED Content «in connection with the
  development or training of any software program or system or machine learning, including
  … large language models, deep learning, generative artificial intelligence, or any other
  program or process commonly known as artificial intelligence». Также запрещено
  коммерческое перераспределение third-party proprietary content без письменного разрешения.
- **§III Copyright status (per-series):**
  - VIXCLS: © 2016 CBOE (Chicago Board Options Exchange), «Copyrighted: Citation required»
    (archived series page; Notes: «Copyright, 2016, Chicago Board Options Exchange, Inc.
    Reprinted with permission»). Требуется атрибуция, НЕ pre-approval. Ранняя версия
    этого аудита ошибочно маркировала VIXCLS как «Pre-approval required» — исправлено
    по архивной странице (recheck-licenses critic N1, 2026-12-18).
    sha256 (page): `8cf47c7bac255559a1ce7c48874c52736f4d809bbb9718836da83c12097cb138`
  - DGS10: Public Domain (Board of Governors of the Federal Reserve System, H.15).
    sha256: `f0b8ad300b732f1409fefbb28ec2bc4457f03f5f7b44d61f65cd166503276a67`
  - DCOILWTICO: Public Domain (U.S. Energy Information Administration).
    sha256: `8a0c0c8e6b131cd2cc2159918955b8434961753e9912bf9490f9e9a434634c6d`
  - DTWEXBGS: Public Domain (Board of Governors, H.10).
    sha256: `ceb4dc2a95186a301998574241eff13e407b73ff2e3be03a02e27cdc8eebdc0d`
- **РЕШЕНИЕ (консервативное, data-licences critic F3):** raw FRED series **НЕ публикуются**
  ни в main component, ни в NC deposit. §II ML-training prohibition покрывает использование
  FRED для обучения MLP- и ridge-голов верификатора (DEEP-VERIFY B03: раньше упоминался только ridge). VIXCLS — «Citation required» (атрибуция CBOE,
  не pre-approval); §II prohibition applies regardless of per-series copyright status.
  S2 остаётся **underpowered descriptor** (вердикт INCONCLUSIVE не меняется); в статьях
  раскрывается, что S2 macro-данные не редистрибутируются из-за FRED terms §II/§III.
  Provenance (url + sha256 + fetched_at) сохраняется локально; regenerable caches не ship.
  Атрибуция при любом цитировании: «Source: [series owner] via FRED, Federal Reserve Bank
  of St. Louis». FRED terms of use — governing text; per-series public-domain статус не
  отменяет §II prohibition на ML-training use.
- **УТОЧНЕНИЕ (verification-critic M3, 2026-12-18, batch H):** no-redistribution решение
  покрывает raw series и regenerable feats/preds/tasks caches. Per-task derived statistics
  S2 (`cache_S2_seed*_d.npz`, `r1_choices_S2_seed*.json` — парные разности/индексы инструментов/
  verifier scores, не сырые ряды) ship в main component как derived statistics с FRED-атрибуцией;
  они нужны для публичной верификации post-hoc контраста (`parent_r1_placebo_minus_x.py`,
  `make r1_posthoc_check`). Ранее лицензионные тексты утверждали «only aggregate S2 result
  JSON ships» и относили S2-файлы к Binance carve-out — документальное рассогласование,
  исправлено во всех текстах (DATA-SOURCES, LICENSE-DATA, nc-README, hf-card, .zenodo.json,
  SUPPLEMENTARY-README template).
- **ОТМЕНА УТОЧНЕНИЯ M3 (B03, решение пользователя 2026-12-19):** derived-statistics
  исключение для S2 ОТМЕНЕНО. S2 полностью исключается из публичной поставки
  (pack-time strip: caches/choices/логи + S2-блоки агрегатов с маркером `not_shipped`).
  Причина: FRED Terms §II ML-training prohibition покрывает обучение MLP + ridge голов;
  право на обучение и на CC BY-лицензирование S2-деривативов не установлено — disclosure
  не снимает риск. Локальный repo сохраняет исторические артефакты; вердикты и frozen-код
  не меняются; в поставке recheck 58 OK / posthoc 40 OK (локально 77/48).
  Тексты синхронизированы: DATA-SOURCES §6, LICENSE-DATA, hf-card, .zenodo.json,
  SUPPLEMENTARY-README template, P1 v0.4.21 / P2 v0.4.17 / P3 v0.4.18, review/*.
  nc-deposit README/LICENSE-FRED не редактировались в B03 (raw-политика не менялась).
- **УТОЧНЕНИЕ (DEEP-VERIFY batch I, 2026-12-18):** (B03) S2-pipeline обучает MLP **и** ridge
  головы — §II prohibition покрывает обе; право на обучение и на CC BY-лицензирование
  S2-деривативов НЕ установлено (релиз-блокер, решение пользователя). (M07) четыре
  архивные series-страницы FRED (`planning/license-sources/fred-{VIXCLS,DGS10,DCOILWTICO,DTWEXBGS}.html`)
  содержат таблицы observations и исключены из review-ZIP (builder EXCLUDE); terms-страница
  без observations ship. (m04) provenance url/sha256/fetched_at присутствует в review-ZIP
  для аудируемости — это метаданные, не редистрибуция рядов; формулировка «local only»
  относится к политике публичного релиза (DATA-SOURCES.md §6 синхронизирован).
- **B02 (2026-12-21): исключение S2/FRED распространено на git-историю.** Все 27
  raw S2/FRED путей (caches/choices/логи, series-HTML, `fred-terms.html`,
  `release/nc-deposit/LICENSE-FRED`) удалены из каждого коммита (`git filter-repo`);
  S2-блоки агрегатов, S2-ключи `q1_inventory`/`q2_power` и S2-строки recheck
  вычищены из всех исторических blob'ов (`tools/s2_strip.py` — единый канонический
  набор правил, общий с supplementary builder). Публичный clone нативно даёт
  recheck 58 OK / posthoc 40 OK; локальное рабочее дерево сохраняет полные
  оригиналы (77/48) через `skip-worktree` + `.gitignore`. **Судьба `LICENSE-FRED`:**
  файл purged из git (не ship), локальный оригинал сохранён (ignored) для аудита;
  решение no-redistribution зафиксировано здесь (§7.4) и в DATA-SOURCES §6,
  terms цитируются по live-URL. nc-deposit README не редактировался (raw-политика
  не менялась); ссылки на purged файлы в frozen-аудитах (`audits/deepverify_*`)
  сохранены как исторические снимки. Вердикты и frozen-код не менялись.

### 7.5 Blockchain.com (cross-check)
- Terms: https://blockchain.com/legal/api-terms — «shall not … provide the Blockchain Content
  … to any third parties», «shall not commercialize … copy, store or cache».
- РЕШЕНИЕ: **never redistributed anywhere**; local cross-check only; provenance = url +
  sha256 without the data file (1 запись `blockchain_com`). Подтверждено критиком.

### 7.6 Итог R1 licence architecture
- Main CC BY 4.0 component: scripts/logs/protocol + 5 Binance-derived групп под
  per-file CC BY-NC-SA 4.0 carve-out (§2.4/§4.5). UCI 321 derivatives — CC BY 4.0.
- Separate NC deposit: Binance raw (CC BY-NC-SA 4.0), CoinMetrics raw (CC BY-NC 4.0),
  UCI 321 raw (CC BY 4.0). **FRED raw НЕ ship** (§II ML prohibition + VIX © CBOE).
- Never ship: blockchain.com.
- Licence files в `release/nc-deposit/`: LICENSE-NC-BINANCE, LICENSE-NC-COINMETRICS,
  LICENSE-UCI321, LICENSE-FRED (decision: no-redistribution), README (license: other +
  per-part table, F5).
