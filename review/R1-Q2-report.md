# R1 — Q1 инвентарь и Q2-пилот мощности (dev-only)

Дата: 2026-12-01. Протокол: `protocols/R1-protocol.md`, sha256 `5718ffd3b431bccff8cac2776aad01bd50d50c03e74103bbbb56e7ce176bde5c` (frozen). Все числа — из `results/r1/q1_inventory.json`, `results/r1/q2_power.json`, `data/r1/tasks_*.json.gz`. Eval-исходы НЕ вскрывались; main ждёт явного «да» (§8.5).

## Q1: данные и eligibility

| Стратум | Источник | train | dev | eval | eval-кластеры (Q1) |
|---|---|---|---|---|---|
| S1 | D-A крипто (Binance spot top-40) | 9200 | 3160 | 28092 | 252 |
| S2 | D-B макро (FRED 4 серии) | 1302 | 162 | 543 | 57 |
| S3 | D-C energy (UCI 321 top-40) | 8606 | 3118 | 12441 | 105 |
| S4 | D-F onchain (CoinMetrics 12 активов) | 13550 | 1863 | 10726 | 57 |

Факты покрытия:

- Binance: 4 105 monthly 1h zips, sha256 `.CHECKSUM` verified. Monthly 2026-11 ещё не опубликован (HEAD 404) → S1 eval фактически до 2026-10-31. Делистинги (EOS/MATIC/OMG/XMR и др.) — пропуски с конца истории, окна через дыры невалидны (без сплайсинга). BTCUSDT: 31 пропущенный час в 15 maintenance-дырах 2020–2023.

- Реестр S1: top-40 по медианному quote-volume 2020–2021; pre-eval фикс исключения EURUSDT/PAXUSDT (стейблы) — `registry-stable-exclusion-fix`.

- FRED/CM: последние наблюдения 2026-11-20..29; S2 имеет 5 и S4 155 полных ноябрьских eval-окон.

- S2: US federal holiday calendar (`src/r1_calendar.py`) — праздник = ожидаемое отсутствие, не дыра; до фикса строгая Mon–Fri сетка давала 5 dev-задач/2 кластера.

- UCI 321: DST-дни исключены целиком; top-40 по медианной нагрузке 2011–2012.


## Q2: пилот мощности (dev only, головы на train)

MDE_80 = 2.8016 · sd_cluster / √N_eval_clusters; гейт ≤ 0.010.

| Стратум | dev-задач | dev-кластеров | MDE_80 X | MDE_80 placebo | Гейт |
|---|---|---|---|---|---|
| S1 | 3160 | 27 | 0.00308 | 0.00305 | PASS |
| S2 | 162 | 20 | 0.01730 | 0.01875 | FLAG (underpowered) |
| S3 | 3118 | 26 | 0.00275 | 0.00283 | PASS |
| S4 | 1863 | 10 | 0.00410 | 0.00464 | PASS |

- Формальный гейт §8.4 привязан к N eval-кластеров S1 (252): **PASS**, запас ×3.2.

- S2: мощность не продемонстрирована (MDE 0.0173/0.0188 > 0.010). Пороги НЕ менялись. Варианты: (i) S2 в main как underpowered replication-descriptor с явной оговоркой; (ii) исключить S2 из main; (iii) STOP + feasibility. Решение — за пользователем.

- S3/S4: PASS с запасом ×3.6 / ×2.2.


## Код-фиксы до eval (все pre-eval, deviations.log)

`q1-window-defect` (full-grid presence), `q1-s2-interpretation` → `q1-s2-business-calendar` (holiday calendar), `q1-window-enumeration` + `task-set-stride` (inventory = upper bound, tasks = stride 54/5), `placebo-stream-spec`, `train-query-inline`, `registry-stable-exclusion-fix`, `eval-window-truncation` (+refined), `q2-s1-cluster-count-fix`, `folds-placebo-month-fix` (calendar month of target).


## Следующий шаг

Main (§8.5): choices → freeze JSON → OPEN-EVAL (один раз) → Δ/L/U bootstrap (N=10 000, Bonferroni m=2 primary / m=8 secondary) → вердикт; seeds 0/1/2; независимый `recheck.py`. Ждёт явного «да» пользователя.
