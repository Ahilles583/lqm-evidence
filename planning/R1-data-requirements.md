# R1 — расширение на реальные домены: требования к данным и верифицированная карта источников

Статус: **Q0 ЗАМОРОЖЕН** — `protocols/R1-protocol.md` (freeze 2026-12-01, sha256 в provenance и коммите). Домены и NC-вариант (a) утверждены пользователем 2026-12-01. Разведка источников: все пробы 2026-12-01, HTTP-коды и глубина истории — фактические. База: `2e27285`.

## 1. Что расширение может и чего не может

- **Может**: дать НЕЗАВИСИМУЮ репликацию A-канала (V-as-input reranking после полной покупки; PASS на G8 — та же панель, не репликация). Реальные ряды вне синтетики — единственный способ заявить переносимость.
- **Может**: расширить P1 metric-sensitivity новыми якорями (крипта D1 уже была; нужны домены с другой структурой шума).
- **Не может**: отменить P3-экономику (провал в cost-модели 24 vs 2.12, не в домене) и не является торговым результатом. В любую публикацию — явная оговорка no-utility: correctness прогноза ≠ PnL.
- **Урок Q2 (Beijing/Bike STOP, power 0.417/0.117)**: много строк ≠ мощность. Считать ЭФФЕКТИВНЫЕ кластеры (календарные блоки, общие шоки), а не rows.

## 2. Требования к данным (заморозить в Q0)

1. Задача та же, что в G8/B2: прогноз окна H по контексту L; correctness = clip(1 − MASE, 0, 1), base = mean|q − mean(support)| (`src/train_b2.py::correctness`). Для 1h-панелей: L=48, H=6 (54h на непересекающуюся пару).
2. Пул инструментов реальных рядов: {naive, seasonal-naive, AR(p), ridge-lags, knn-lags, gp} — 6 инструментов, зеркало G8; `ode_solver` исключается (нет ODE-структуры), `core_icl` — отдельный arm (вопрос переноса, не смешивать). Cost-карты заморозить в Q0.
3. Кластерный bootstrap по КАЛЕНДАРНЫМ блокам (неделя для 1h, месяц для daily), синхронным по активам — общий рыночный/погодный фактор не даёт независимости между активами внутри недели.
4. Выбор активов — ДО eval и без исходов: frozen registry, листинг до cutoff, ликвидность по pre-eval периоду, исключить стейблкоины и leveraged-токены. Eval-период открывается один раз.
5. Пропуски не сплайсить: пара eligible только если все часы присутствуют. DST-артефакты (UCI 321) — исключать переходные дни.
6. Первичный estimand и пороги — те же, что в prereg A/B: Δ ≥ 0.010 против X и placebo, Bonferroni, PASS против каждого контроля. Мощность ≥ 0.8 на Q2-пилоте, иначе STOP.

## 3. Домены и верифицированные источники

### D-A. Крипто-перпы/спот (primary, новый домен для A-канала)

| Источник | Endpoint / маршрут | Верифицировано 2026-12-01 | Глубина 1h |
|---|---|---|---|
| Binance vision (bulk) | `data.binance.vision/data/{spot,futures/um}/monthly/klines/{SYM}/1h/{SYM}-1h-YYYY-MM.zip` + `.CHECKSUM` | spot BTCUSDT 2017-08 = 200; um 2020-01 = 200 (744 бара, sha256 совпал с CHECKSUM); um 2019-12 = 404; um 2026-10 = 200 | spot с 2017-08; USDⓈ-M futures с 2020-01 |
| Binance spot REST | `GET api.binance.com/api/v3/klines` (limit ≤ 1000, weight 2, startTime/endTime UTC) | BTCUSDT 1h startTime=2017-08-17 → данные с 2017-08-17, HTTP 200 | с 2017-08 |
| Bybit v5 | `GET api.bybit.com/v5/market/kline?category=linear&interval=60` (limit ≤ 1000, start/end ms, порядок обратный) | earliest: BTCUSDT 2020-03-25, ETHUSDT 2021-03-15, XRPUSDT 2021-05-13, SOLUSDT 2021-10-15 | короче Binance; роль — cross-exchange robustness |
| OKX v5 | `GET www.okx.com/api/v5/market/history-candles` (limit ≤ 100, after/before, bar=1H/1Hutc; rate 20 req/2s) | BTC-USDT-SWAP 1H after=2020-01-01 → бары 2019-12-31 (code 0) | ≥ 2019-12; вторичный |

Дизайн-предложение: Binance spot USDT-пары, листинг до 2020-01-01, top-40 по медианному quote-volume 2020–2021 (pre-eval), exclude stables/leveraged. Train/dev 2020–2021, eval 2022-01 → 2026-11 (один раз). Объём: ~40 активов × 84 мес × ~35 KB ≈ 120–150 MB zip. Timestamps spot-архивов с 2025-01-01 — МИКРОСЕКУНДЫ (README), нормализовать.

**ЛИЦЕНЗИЯ — флаг**: Vision Dataset Terms v1.0 (обновл. 2026-08-26) — **CC BY-NC-SA 4.0**, §2.4: производные данные тоже под этими terms. README repo «MIT» — только код. Следствие: сырые и производные крипто-артефакты НЕЛЬЗЯ выпускать под нашим общим CC BY 4.0; варианты: (a) отдельный компонент под cc-by-nc-sa-4.0 с attribution на HF/Zenodo (NC-SA совместим с некоммерческим исследованием), (b) крипто-артефакты только локально + fetch-скрипты и checksums в релизе. Решение — за пользователем ДО Q0. **РЕШЕНО 2026-12-01: вариант (a)** — отдельный NC-компонент релиза (см. §6.2 и `protocols/R1-protocol.md` §9).

### D-B. Макро/финансы daily (второй независимый домен)

| Серия | Источник | Верифицировано | История |
|---|---|---|---|
| VIXCLS | `fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS` (без ключа) | 9 629 набл. | 1990-01-02 → 2026-11-27 |
| DGS10 | там же | 16 931 набл. | 1962-01-02 → 2026-11-25 |
| DCOILWTICO | там же | 10 668 набл. | 1986-01-02 → 2026-11-24 |
| DTWEXBGS | там же | 5 449 набл. | 2006-01-02 → 2026-11-20 |
| BAMLH0A0HYM2 | там же | **791 набл., с 2023-12-01** — история обрезана (лицензия ICE), НЕ использовать | — |
| FRED-MD | уже локально `data/monash/fred_md/fred_md.json` | 107 серий × 728 monthly | ~1959–2019 |

API с ключом (опционально, бесплатно): `api.stlouisfed.org/fred/series/observations`, регистрация fredaccount.stlouisfed.org/apikeys. fredgraph.csv работает без ключа — аккаунт НЕ обязателен. Лицензии FRED — per-series (госданные public domain, VIX — CBOE copyright): аудит по сериям до релиза. Дизайн: daily L=60/H=5 рабочих дней, кластер = месяц; отдельный frequency-stratum, окна не пулить с 1h.

### D-C. Энергопотребление (третий домен, много «клиентов»)

- **UCI 321 ElectricityLoadDiagrams20112014**: 370 клиентов, 15-мин 2011–2014, файл LD2011_2014.txt 678.1 MB, **CC BY 4.0** (проверено на странице), DOI 10.24432/C58C86. Нет пропусков; kW (kWh = /4); DST-артефакты: март — нули 01:00–02:00, октябрь — агрегация двух часов → исключать переходные дни. Агрегация в hourly → ~35k строк/клиент. Клиенты делят погоду/календарь → эффективные кластеры ≈ недели (~208).
- Опция: EIA APIv2 (`api.eia.gov/v2/electricity/...`, hourly RTO demand) — бесплатный ключ, требует регистрации пользователем; НЕ обязателен для R1.

### D-D. Среда/сенсоры (уже частично локально)

| Набор | Статус | Лицензия (верифицирована на странице UCI) |
|---|---|---|
| Beijing 501 (420 768 h, 12 станций, 2013-03→2017-02) | локально `data/expansion/beijing` (39 MB) | CC BY 4.0, DOI 10.24432/C5RK5G |
| Bike 275 (2011–2012 hourly) | локально `data/expansion/bike` | CC BY 4.0, DOI 10.24432/C5W894 |
| Appliances 374 (19 735 × 10-min, ~4.5 мес, один дом) | нет локально; 11.4 MB CSV | CC BY 4.0, DOI 10.24432/C5VC8G; слабый (один дом, короткий) — опционально |
| Air Quality 360 (9 358 h, −200 = missing) | нет локально | **research-only, коммерческое исключено**; citation De Vito et al. 2008 обязателен — только если решим брать |

Beijing/Bike уже дали STOP по мощности как ОДИН домен — в R1 их роль: дополнительные якоря metric-sensitivity (exploratory, отдельная маркировка), не primary-панель A-репликации.

### D-F. Onchain по блокчейнам (новый домен, утверждён пользователем 2026-12-01)

Задача: daily-прогноз сетевой активности (TxCnt / AdrActCnt / BlkCnt / HashRate / SplyCur), отдельный frequency-stratum как макро; кластер = месяц. Это НЕ цены — новая структура шума (рост сети, халвинги, комиссии), новый якорь metric-sensitivity.

| Источник | Endpoint | Верифицировано 2026-12-01 | Лицензия |
|---|---|---|---|
| CoinMetrics Community API (primary) | `community-api.coinmetrics.io/v4/timeseries/asset-metrics`, без ключа, 10 req/6s | BTC TxCnt с 2010-01-01; ETH TxCnt+AdrActCnt с 2015-08-08; LTC/DOGE/XMR 2015 подтверждены; page_size до ~2193 (BTC 2020–2026 целиком за 1 запрос); FeeTotUSD(ETH) и SOL → 403 (Pro-only, исключить) | **CC BY-NC 4.0** (docs + repo README) |
| coinmetrics/data GitHub CSV | `raw.githubusercontent.com/coinmetrics/data/master/csv/{coin}.csv` | BTC 6 351 строк 2009-01-03→2026-05-24; ETH 3 952 с 2015-07-30; LTC 5 344 с 2011-10-07; DOGE 4 551 с 2013-12-08; XRP/DASH/ZEC/ETC/ADA/XMR/TRX полные; **архив заморожен 2026-05-24** (last commit) → только cross-check, свежее — из API | CC BY-NC 4.0 (README, явно) |
| Blockchain.com charts | `api.blockchain.info/charts/n-transactions?timespan=all&sampled=false` | **6 521 daily-точка 2009-01-17→2026-11-27** (sampled=true даёт лишь 1 631 — ловушка) | legal/terms: personal non-commercial, redistribution запрещён → только локальный cross-check BTC против CM, в релиз НЕ входит |
| DefiLlama free API | `api.llama.fi/v2/historicalChainTvl/Ethereum`, `stablecoins.llama.fi/stablecoincharts/all` | ETH TVL 3 352 daily с 2017-09-27; USDT 3 289 с 2017-11-29; 426 chains | Terms 24.06.2025 §8: republish/mirror запрещены, damages до $100k/violation → в R1 НЕ берём (DeFi-стоимость ≠ сетевая активность + юридический риск) |
| Etherscan daily stats | `dailytx`, `dailynewaddress` и др. | все помечены **PRO** (платный Standard+); free tier 3 calls/s без PRO | отклонено: $0 бюджет |
| Glassnode API | docs.glassnode.com | API только Professional/Advanced (платные); Light API = 14 дней истории | отклонено |

Дизайн-предложение D-F: 12 активов с глубокой историей (btc, eth, ltc, doge, xrp, dash, xmr, zec, etc, bch, ada, trx), метрики TxCnt+AdrActCnt (+HashRate для PoW), daily L=60/H=5, train/dev 2015–2021 (по листингу), eval 2022-01→2026-11 один раз ≈ 59 месячных кластеров. Fetch: CM API с пагинацией + rate-limit, GitHub CSV как checksum-cross-check на перекрытии. Активы и метрики фиксируются в Q0 по фактической доступности community-тира (403-метрики исключаются до freeze).

**Мощность честно**: onchain-ряды делят общий крипто-фактор → эффективные кластеры ≈ месяцы (~59), сами по себе 0.8 не дадут. Ценность: (1) квази-независимый доменный блок в мультидоменном пуле, (2) новый якорь metric-sensitivity на сетевой активности, (3) локальный cross-check BTC (CM vs Blockchain.com) как data-quality gate.

### Что НЕ берём (вне доменной схемы)

- Локальный screener: 427 файлов свечей (1h медиана 8 771 бар с 2025-10-20, ~13 мес), funding_history 900 строк (~2 мес) — мало истории; БД read-only, не трогаем. Использовать только как источник списка символов-кандидатов (не как данные).
- Kaggle M5 — нужен аккаунт, тяжело, retail уже покрыт Monash локально (tourism 366 / hospital 767 / nn5 111 / m3 1428 / cif 72).
- Платные API (Kaiko, CoinAPI, Amberdata) — не нужны, бюджет $0.

## 4. Арифметика мощности (честная, до пилота)

- 1h, L=48/H=6: 8 760 h/год → ~162 непересекающиеся пары/актив/год; окон много, НО eval-кластер = календарная неделя: крипто 2020-01→2026-11 ≈ **360 недель**, UCI 321 ≈ 208 недель, Beijing ≈ 208 (дал power 0.417).
- Общий фактор сжимает эффективное N до числа недель; 360 против 208 — лучше, но НЕ гарантия 0.8. Мультидоменное пулирование (крипто + макро + energy) добавляет квази-независимые блоки — главный рычаг мощности.
- Решение принимает Q2-пилот по наблюдённому sd парных разностей; если power < 0.8 — STOP + feasibility report, без подгонки порогов.

## 5. План получения данных (после утверждения доменов и NC-решения)

1. **Q0**: freeze `protocols/R1-protocol.md` (arms, cost-карты, registry-правило, estimand, пороги, bootstrap) + sha256 в provenance; коммит ДО скачивания.
2. **Fetch**: `src/r1_fetch.py` — Binance vision monthly zips (spot primary, um secondary) с обязательной sha256-проверкой `.CHECKSUM`, нормализация µs→ms с 2025; FRED fredgraph.csv; UCI 321 zip; CoinMetrics community API (12 активов, TxCnt/AdrActCnt/HashRate, пагинация ≤2193/запрос, rate 10 req/6s) + GitHub CSV cross-check на перекрытии до 2026-05-24; Blockchain.com BTC daily — локальный cross-check. Всё в `data/r1/` + `provenance.json` (url, sha256, fetched_at, license). Rate-limit: vision — статика, REST — weight 2/запрос, паузы; повторные попытки с backoff.
3. **Q1**: eligibility-инвентарь (timestamps/missingness, БЕЗ исходов): пары и недельные блоки на актив/клиент/серию; frozen registry top-40.
4. **Q2**: dev-pilot на dev-периоде, проекция MDE/power → GO/STOP.
5. **Main**: только после явного «да» по итогам гейта; eval один раз; choices до вскрытия меток; независимый recheck.

Стоимость: $0 API, локальный compute (M5, минуты–часы), OpenAI-бюджет не трогается.

## 6. Решения пользователя ДО Q0

1. **Домены — УТВЕРЖДЕНО (2026-12-01)**: D-A крипто (primary) + D-B макро + D-C energy + **D-F onchain** (добавлен по команде пользователя); D-D как exploratory-якоря.
2. **NC-лицензии — УТВЕРЖДЕНО пользователем 2026-12-01: вариант (a), отдельный NC-компонент** («согласен с рекомендацией (a)»). Обоснование:
   - Ограничение NC — на ИСПОЛЬЗОВАНИЕ, не только на редистрибуцию: вариант (b) «только локально» не даёт никаких дополнительных коммерческих прав, но ломает воспроизводимость для рецензентов (зависит от живых эндпоинтов).
   - Наблюдённый риск гниения архивов: coinmetrics/data заморожен 2026-05-24; Binance terms обновлены 2026-08-26. Снапшот под текущими terms + checksums надёжнее ссылки на эндпоинт.
   - Структура: основной репо (код Apache-2.0, статьи CC BY 4.0, синтетика + CC-BY/Public-domain данные) НЕ меняется; отдельный компонент (HF dataset repo + Zenodo deposit) с двумя подпапками: Binance raw+derived под **CC BY-NC-SA 4.0** (§2.4: производные — предсказания/лейблы из Binance-данных — тоже NC-SA, в основной CC-BY компонент не класть) и CoinMetrics под **CC BY-NC 4.0**; attribution обязателен в обоих.
   - Blockchain.com — НИКОГДА не редистрибутировать (terms запрещают): только локальный cross-check, в provenance — url+sha256 без файла данных.
   - Fetch-скрипты + checksums включаются в релиз ВСЕГДА (поверх (a), не вместо).
   - TMLR supplementary (≤100 MB, анонимный): полный Binance-набор ~120–150 MB не влезает → в supplementary скрипты + checksums + downsampling-подвыборка eval-периода под NC-лицензией; полный NC-компонент — на Zenodo/HF после решения журнала (порядок релиза уже утверждён).
   - Оговорка на будущее: NC-данные и их производные нельзя использовать в коммерческом трейдинге; если R1-артефакты когда-нибудь понадобятся для торговой деятельности — переобучение на коммерчески лицензированных данных или письменное разрешение правообладателя. Код и наши модели — Apache-2.0, это ограничение только на данные.
3. **FRED API-ключ — принять (не блокирует).** fredgraph.csv без ключа верифицирован и покрывает базовый план; ключ даёт доступ к vintage-наблюдениям (`realtime_start/realtime_end`) — point-in-time данные без ревизионного look-ahead, что соответствует нашей дисциплине no-leakage. Передача: пользователь САМ добавляет строку `FRED_API_KEY=...` в `~/.hermes/.env`; ассистент проверяет только «задан / не задан», значение не печатает и не принимает в чат. EIA — опционально, не требуется для R1.
