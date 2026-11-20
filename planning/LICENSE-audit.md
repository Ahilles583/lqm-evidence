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
