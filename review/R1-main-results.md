# R1 — main-прогон: результаты (eval вскрыт один раз)

- Протокол frozen sha256: `5718ffd3b431bccff8cac2776aad01bd50d50c03e74103bbbb56e7ce176bde5c`
- Дата прогона: 2026-12-17 (сессия); choices → freeze → OPEN-EVAL → verdict, seeds 0/1/2.
- Estimand: равновесное среднее по eval-кластерам от средних парных разностей d = corr(XV) − corr(control); точечная Δ = равное среднее per-seed Δ; CI = **seed-pooled кластерный bootstrap** (внутри кластера объединяются наблюдения всех трёх seed'ов; seed-эффект не ресэмплируется — CI условен на этих seeds), n_boot=10000, one-sided Bonferroni α/m; порог Δ_min=0.01.
- Все числа ниже — из shipped `results/r1/r1_result.json`, `q2_power.json`, `q1_inventory.json`.

## Вердикты

| Стратум | Роль | Кластеры | m | Δ vs X | L | U | Δ vs placebo | L | U | Вердикт |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | primary | 252 | 2 | 0.00437 | 0.00199 | 0.00669 | 0.00463 | 0.00228 | 0.00693 | **INCONCLUSIVE** |
| S2 | replication-descriptor | 57 | 8 | -0.00604 | -0.02288 | 0.00710 | -0.00377 | -0.01266 | 0.00455 | **INCONCLUSIVE** |
| S3 | replication-descriptor | 105 | 8 | 0.00840 | 0.00556 | 0.01183 | 0.00830 | 0.00548 | 0.01165 | **INCONCLUSIVE** |
| S4 | replication-descriptor | 57 | 8 | 0.00696 | 0.00347 | 0.01062 | 0.00710 | 0.00354 | 0.01084 | **INCONCLUSIVE** |

**Итог: ни один стратум не прошёл гейт utility (Δ ≥ 0.010 против обоих контролей при L > 0). R1 = INCONCLUSIVE по всем четырём доменам.**

## Интерпретация (без подгонки порогов)

- **S1 (крипто, primary)**: Δ_X = 0.00437, CI [0.00199, 0.00669] — эффект статистически положительный (L > 0), но в ~2.3 раза ниже предрегистрированного порога практической полезности 0.010. Placebo-контроль даёт Δ_placebo = +0.00463 (нижняя Bonferroni-граница L = +0.00228 > 0) — прирост XV над placebo статистически обнаружим, но в ~2.2 раза ниже Δ_min = 0.010. Пост-хок контраст placebo−X (descriptive, не предрегистрационный) содержит ноль; предрегистрационный контраст XV−placebo напечатан выше. Формулировка «placebo воспроизводит почти весь прирост» отозвана (I1, 678c693).
- **S3 (energy)**: Δ_X = 0.00840, CI [0.00556, 0.01183] — положительный, ниже порога; placebo ≈ X (0.00830).
- **S4 (onchain)**: Δ_X = 0.00696, CI [0.00347, 0.01062] — положительный, ниже порога; placebo ≈ X (0.00710).
- **S2 (макро)**: Δ_X = -0.00604 — отрицательный; стратум был flagged по мощности на Q2 (MDE > порога), результат — underpowered-descriptor, не evidence против.
- Pooled descriptive (не вердикт): X 0.00342, placebo 0.00406.

Ключевое наблюдение репликации: на реальных доменах **выученный верификатор даёт малый, статистически обнаружимый прирост над placebo-перемешанным V на S1/S3/S4, но он ниже порога полезности**. Предрегистрационный контраст XV−placebo (Δ_placebo = corr(XV) − corr(placebo)) статистически положителен на S1/S3/S4 (нижние Bonferroni-границы +0.00228/+0.00548/+0.00354 > 0), но каждый ниже Δ_min = 0.010. Post-hoc descriptive контраст **placebo-arm минус X** (= d_X − d_placebo = corr(placebo) − corr(X), XV сокращается; `audits/parent_r1_placebo_minus_x.{py,json}`, two-sided 95% cluster-bootstrap CI, frozen RNG 7103, n_boot=10000, вне семейства m=8) содержит ноль на всех стратумах: S1 −0.00026 [−0.00078, +0.00027], S2 −0.00227 [−0.01202, +0.00564], S3 +0.00010 [−0.00038, +0.00057], S4 −0.00014 [−0.00099, +0.00071] — то есть **прирост перемешанного верификатора поверх отсутствия верификатора не продемонстрирован** (CI содержат ноль — отсутствие обнаруженного эффекта, не доказательство точного нуля) (полуширина ≈ 0.0005–0.001 на S1/S3/S4; на S2 — 0.0088). **Коррекция (glm-5.4 integration critic I1, верифицировано родителем):** прежняя версия аудита ошибочно маркировала этот контраст как «XV−placebo»; алгебраически d_X − d_placebo сокращает XV и равно placebo−X, поэтому формулировка «специфичность над placebo не обнаружена» была неверна и отозвана. Настоящий XV−placebo — предрегистрационный Δ_placebo выше. Механически: placebo-arm выбирает тот же инструмент, что X, на 81–99% задач (S1 93.4%, S2 80.8%, S3 98.5%, S4 95.1%) и тот же, что XV, на 52–75% — ridge-голова на [X, V_perm] в основном воспроизводит выбор X, поэтому Δ_placebo ≈ Δ_X частично структурно; малый обнаружимый зазор XV−placebo — это верификатор-специфичный сигнал, переживающий перестановку. Это согласуется с выводом программы «predictiveness ≠ utility»: малый положительный сдвиг есть и статистически обнаружим, но порог полезности не достигнут.

Сопоставление с A/B на панели G8 (синтетика): там A PASS с Δ_X = +0.0149 [0.0100, 0.0202]. Реальная репликация порог не подтвердила — расхождение synthetic→real зафиксировано как есть, без пересмотра порогов.

## Per-seed (Δ vs X / placebo)

| Стратум | seed | Δ X | Δ placebo |
|---|---|---|---|
| S1 | 0 | 0.00390 | 0.00414 |
| S1 | 1 | 0.00450 | 0.00459 |
| S1 | 2 | 0.00471 | 0.00516 |
| S2 | 0 | -0.00922 | -0.00682 |
| S2 | 1 | -0.00246 | -0.00288 |
| S2 | 2 | -0.00644 | -0.00162 |
| S3 | 0 | 0.00867 | 0.00850 |
| S3 | 1 | 0.00785 | 0.00801 |
| S3 | 2 | 0.00866 | 0.00839 |
| S4 | 0 | 0.00657 | 0.00704 |
| S4 | 1 | 0.00785 | 0.00809 |
| S4 | 2 | 0.00645 | 0.00615 |

## Q2-мощность (dev-only, до вскрытия eval)

| Стратум | MDE_80 X | MDE_80 placebo | Гейт ≤0.010 |
|---|---|---|---|
| S2 | 0.01730 | 0.01875 | FLAG (underpowered) |
| S3 | 0.00275 | 0.00283 | PASS |
| S4 | 0.00410 | 0.00464 | PASS |
| S1 | 0.00308 | 0.00305 | PASS |

## Независимая перепроверка (§8.5)

`audits/r1_scripts/recheck.py`: пересчёт spend, всех парных разностей и bootstrap из frozen choices (без refit/re-choice), сверка с `r1_result.json` — **77 проверок OK, ALL OK, exit 0** (`audits/r1_scripts/recheck.log`).

## Отклонения и фиксы (deviations.log; все pre-outcome, кроме bootstrap-join фикса D:43 — применён после join, до verdict D:44, раскрыт как post-hoc timing, DEEP-VERIFY M02)

- eval-окно S1 усечено до 2026-10-31: Binance monthly 2026-11 не опубликован (HEAD 404); пропуски не сплайсились.
- Реестр: EUR/PAX добавлены в exclusion pegged-стейблов, top-40 пересчитан из кеша (pre-eval).
- S2: US federal holiday calendar — праздник = ожидаемое отсутствие (pre-eval); мощность всё равно FLAG.
- Folds/placebo-блоки по календарному месяцу таргета (фикс cluster[:7] для ISO-недель).
- `boot_ci_clusters`: masked padding для кластеров с неравным числом задач; RNG seed 7103, n_boot, α/m не менялись; фикс до первого вердикта.
- `stage_open` идемпотентен (skip при rewards_joined) — повторный запуск не вскрывает eval дважды.

## Ревью критиков (glm-5.4) и ограничения — верифицировано родителем 2026-12-18

Полные отчёты: `review/R1-critic-glm54-statistician.md` (1 MAJOR + 7 MINOR), `review/R1-critic-glm54-engineer.md` (1 MAJOR + 7 MINOR). Оба подтверждают: вердикт INCONCLUSIVE арифметически корректен и устойчив; повторный прогон запрещён (eval вскрыт один раз). Принятые ограничения:

1. **OOF-фолды: month-NUMBER mod 5 вместо month-INDEX mod 5 (engineer F1 MAJOR; statistician F6).** Протокол §5 требует индекс месяца train-периода mod 5; реализация (`run_r1.py:216`, `:244`) использует календарный номер месяца mod 5 (зафиксировано pre-eval в deviations.log 2026-11-30T21:32 как fix). Фолды не являются временными блоками: OOF-верификатор обучается на будущих месяцах train и на том же календарном месяце других лет → V_oof оптимистичен. Направление смещения на eval **не установлено** (DEEP-VERIFY A4/M01): валидируемый фолд исключается целиком (`tr = folds_rows != f`, все годы одного календарного номера месяца), поэтому прежний тезис «смещение против XV / истинный эффект не ниже измеренного» отозван; количественная оценка неизвестна без повторного прогона (запрещён single-open). `common.temporal_folds` (index-based) импортирован, но не вызывается — мёртвый код. Вердикт не меняется (разрыв до порога 1.2–2.3×). При любом повторном использовании пайплайна — исправить фолды на index-based.
2. **Placebo-интерпретация (statistician F1 MAJOR; затем integration critic I1 BLOCKER) — исправлено дважды.** Первая правка смягчила формулировки и добавила пост-хок контраст, ошибочно маркированный «XV−placebo». Integration-критик (glm-5.4) показал, что `d_X − d_placebo` алгебраически = placebo−X (XV сокращается); родитель верифицировал по коду и shipped JSON. Аудит переименован в `audits/parent_r1_placebo_minus_x.{py,json}` (добавлено поле `contrast_definition`); формулировка «no detected specificity over placebo» отозвана во всех статьях. Настоящий XV−placebo = предрегистрационный Δ_placebo, L>0 на S1/S3/S4 (малый обнаружимый прирост, ниже Δ_min). Механическая оговорка про 81–99% совпадения placebo с X сохранена.
3. **Абсолютные уровни (statistician F3) — родительский пересчёт** `audits/parent_r1_absolute_levels.{py,json}` (cluster-balanced, seed-mean; correctness пересчитана как в stage_open; `tool_scores` в choices — предсказания ridge-головы, НЕ correctness): S1 XV 0.4616 < naive 0.4700; S2 XV 0.5113 < naive 0.5195; S3 XV 0.7161 > snaive 0.7114; S4 XV 0.2667 > naive 0.2481. На S1/S2 все головы хуже лучшего фиксированного инструмента; на S3/S4 XV превышает. Прирост над X ≠ практическая ценность против «всегда naive». (Числа критика 0.4605/0.4695/0.7146/0.7087 — task-mean seed-0; направления совпадают.)
4. **Placebo мягче полной перестановки на S2 (statistician F4):** месячная доля дисперсии V на S2 до 17% против ≤2.5% на S1/S3/S4; на вердикт S2 (отрицательный, underpowered) не влияет.
5. **m=8 консервативно (statistician F5):** включение underpowered S2 ужесточает поправку S3/S4; при m=2 вердикты те же. Реализован Bonferroni (percentile α/m), не Holm.
6. **Провенанс кода (statistician F7 / engineer F6):** 12 choices записаны с common_sha256=a87ac8ec…; вердикт считался текущей common.py=8570d574… (единственное изменение — masked padding boot_ci_clusters, deviations.log 2026-12-17T19:16:21, до первого вердикта; estimand/RNG/пороги не менялись). S1 seed0 — ранняя версия run_r1.py (b490df68), остальные 11 — 068021ff (изменения вне пути choices). Recheck текущим кодом: 77 OK.
7. **Процессные риски (engineer F2/F3/F4/F7/F8), на числа не влияют:** eval-query физически в tasks_*.json.gz до choices (чтение только в train-блоке; гарантия процедурная); stage_choices не идемпотентен (в этом прогоне не сработало); фактический OPEN-EVAL не отдельная строка deviations.log (подтверждается rewards_joined + main_open.log); молчаливый skip отсутствующих seed-файлов (все 12 на месте); дублирующая бизнес-дневная сетка query_values (эквивалентна на этих данных).
8. **Recheck независим в bookkeeping, не в метрике (engineer F5):** recheck.py переиспользует correctness/boot_ci_clusters; оба критика проверили реализации отдельно (toy-примеры, аналитический SE) — дефектов нет.
9. **Несопоставимость synthetic↔real (statistician F8):** clip(1−MASE) общий, но разные пулы инструментов (G8: core_icl/ode_solver), H=12 vs 6, синтетика vs реальные ряды — «0.0149 vs 0.0044» не количественное сравнение величин эффекта. Оговорка внесена в P1/P2/P3.

### Второй батч критиков (статистик-адверсариал, модель qwen4-max — запущен до смены delegation.model на glm-5.4; батч deleg_9bf59bb8) — верифицировано родителем 2026-12-18

Вердикт INCONCLUSIVE опровергнуть не удалось (BLOCKER не найден): task-weighted аналоги S1 0.00433/0.00459, S3 0.00828, S4 0.00692 — всё < 0.010; удаление краевых кластеров — макс. сдвиг −0.00059 (S4); U_X(S1) = 0.00669 < 0.010. Родительская верификация находок:

10. **F2-leakage (MAJOR) — ПОДТВЕРЖДЕНА как дефект гигиены слепоты, влияние на choices НЕ обнаружено.** Docstring `tasks.py` («query values never attached / NO outcomes here») ложен: `hourly_windows`/`daily_windows` кладут `query` для ВСЕХ сплитов, включая eval (28 092/543/12 441/10 726 задач), материализовано в `tasks_{S}.json.gz` на Q1 (2026-12-01) до choices (17 декабря). Слепота была **процедурной, не структурной**. Родительский аудит `audits/parent_r1_blindness_hygiene.{py,json}`: labels-кеши только train (9 200/1 302/8 606/13 550), dev/eval labels-кешей нет; eval-фичи, пересобранные из support+preds БЕЗ чтения query, бит-в-бит совпадают с shipped `cache_{S}_eval_feats.npz` (max_abs_diff = 0.0 на всех 4 стратумах, 310 812 строк); `prepare_heads`/`stage_choices` читают только train labels и query-free фичи. Docstring после вскрытия НЕ редактировался (frozen code — evidence); раскрытие внесено в P1 Appendix D и deviations.log.
11. **F1-placebo (MINOR) — подтверждена, направление консервативное.** Блоки перестановки = календарные месяцы таргета (58 блоков S1 seed0), кластеры estimand = ISO-недели (252); родительский пересчёт: 6 081/28 092 = **21.6%** перестановок попадают в ту же ISO-неделю (критик: ~23%), fixed points 62 = 0.22%; регенерация из `PCG64(SeedSequence(7103+seed).spawn(2)[1])` бит-в-бит совпадает с frozen plog. Placebo слегка мягче полной перестановки → работает ПРОТИВ PASS (консервативно для вердикта INCONCLUSIVE).
12. **Расхождение CI пост-хок контраста S1 (родитель [−0.00078, +0.00027] vs критик [−0.00065, +0.00013]) — ОБЪЯСНЕНО, оба корректны.** Point estimates идентичны (−0.00026; родитель проверил тождество pooled-point = seed-mean per-seed points < 1e-9). Различие — конструкция bootstrap: родитель делает per-seed CI и усредняет endpoints (seed-эффект не ресэмплируется); критик пулит 3 seed'а внутри кластера и бутстрапит один раз через `common.boot_ci_clusters` (m=2, n_boot=10000) — родитель воспроизвёл critic-style pooled CI и получил ровно [−0.00065, +0.00013]. В статьях цитируется **родительский shipped JSON** (`audits/parent_r1_placebo_minus_x.json`, seed-mean endpoints); critic-style pooled CI — чувствительность, оба содержат ноль.
13. **MDE при m=8 (уточнение к п.5):** Q2-гейт считался при m=2 (one-sided z = 2.8016); при фактическом m=8 z = 3.3393, MDE_80 вторичных стратумов ≈1.19× выше: S3 0.00328/0.00337, S4 0.00489/0.00553 — всё ещё ≪ 0.010, выводы гейта не меняются; формулировка «power ≥ 0.8 для вторичных вердиктов» формально завышена на зарегистрированном гейте. Внесено в P1 Appendix D (Design).
14. **S2 task-weighted чувствительность:** cluster-balanced Δ_X(S2) = −0.00604 driven by микро-кластерами (1–15 задач на seed, 3–45 pooled по 3 seeds — родительский пересчёт; критик цитировал pooled-размеры); task-weighted аналог = −0.00071 (per-seed −0.00399/+0.00292/−0.00106, из shipped npz). Frozen estimand (cluster-balanced) не менялся; оговорка внесена в P1 Appendix D.
15. **F3-bootstrap (MINOR) — masked padding корректен (подтверждено).** Игрушечные тесты критика: кластеры A=[1,1,1], B=[−1] → boot_mean ≈ 0 (немаскированный padding дал бы +0.25); два стратума 2/1 кластера с центрами 0/5 → 2.51 ≈ 2.5 (равный вес стратумов). Фикс задокументирован pre-verdict (deviations 19:16:17Z < verdict 19:17:09Z). Замечание: при m=8 нижний квантиль 0.625% ≈ 62-й порядковый статистик из 10000 — MC-ошибка хвоста заметна, но все L далеко от решающих границ.
16. **F5-ci-seeds (MINOR) — механика CI раскрыта.** Shipped CI = bootstrap seed-pooled кластерных разностей (пулинг 3 seeds внутри кластера; при равном числе задач на кластер у каждого seed pooled cluster mean = точное среднее per-seed cluster means) — это bootstrap распределения seed-averaged estimand, НЕ усреднение endpoints per-seed CI. Формулировка «seed-pooled (seeds not resampled; conditional on the three seeds)» внесена в отчёт и P1. Sensitivity критика: усреднение per-seed endpoints даёт S1 X [0.00185, 0.00681] vs shipped [0.00199, 0.00669] — вердикты идентичны.
17. **F6-determinism (MINOR) — подтверждено родителем.** X-choices побитово идентичны между seeds 0/1/2 во всех 4 стратумах (ridge детерминирован); argmax(tool_scores) == choices для всех arm/seed (ties → меньший индекс); XV/placebo seed-зависимы по дизайну (MLP init / streams 7103+seed). Sha-расхождения объяснены задокументированными pre-open/pre-verdict фиксами (п.6).
18. **F7-truncation (MINOR) — подтверждено родителем.** S1 последний кластер 2026-W44 = 62 задачи при медиане 116; S3 содержит 2015-W01 (39 задач, ISO-неделя декабрьских таргетов) → 105 кластеров; S2/S4 частичный ноябрь имеет полный вес 1/57. Drop-edge чувствительность критика: S4 Δ 0.00657→0.00597 (−0.00059), S2 −0.00922→−0.00917 — ни один сдвиг не приближает к 0.010. Всё задокументировано pre-eval (TRUNCATE-EVAL-END + CLARIFY).

Полный verbatim-отчёт второго статистика: `review/R1-critic-qwen4max-statistician2.json` (7 находок: F1-placebo MINOR, F2-leakage MAJOR, F3-bootstrap/F4-family/F5-ci-seeds/F6-determinism/F7-truncation MINOR; файлы repo не менялись, choices/open/main не запускались). Скрипты критика — вне repo (`~/.hermes/cache/scratch/r1_adversarial{,2}.py`).

### Третий батч критиков (glm-5.4, deleg_9911e725) — integration + data-licences; верифицировано родителем 2026-12-18

Полные отчёты: `review/R1-critic-glm54-integration.md` (BLOCKER I1 + MAJOR I2), `review/R1-critic-glm54-data-licenses.md` (4 MAJOR F1/F2/F3/F4 + F5). Сводная таблица «находка → вердикт родителя → правка»:

| Находка | Severity | Вердикт родителя | Правка (файлы) |
|---|---|---|---|
| **I1** пост-хок «XV−placebo» = placebo−X (XV сокращается) | BLOCKER | ПОДТВЕРЖДЕНА алгебраически + по shipped JSON | Аудит переименован `parent_r1_placebo_minus_x.{py,json}` + `contrast_definition`; формулировка отозвана в P1 (header/§5/AppD), P2 (header/#10), P3 (161/history), review (27/75), replication (14/16), ledger C14. Вердикт INCONCLUSIVE ×4 не изменён |
| **I2** R1 CI caption «means of per-seed endpoints» неверна | MAJOR | ПОДТВЕРЖДЕНА (R1 = single seed-pooled cluster bootstrap) | Caption унифицирована: P1:379, P3:152, replication:5, appD:7. P3 λ/oracle caption (85) НЕ тронута — другой эксперимент, корректна |
| **F1/F4** Binance-derived файлы помечены CC BY 4.0, но Vision Terms §2.4/§4.5 тянут NC-SA на производные | MAJOR | ПОДТВЕРЖДЕНА | Per-file carve-out (5 групп: cache_*_d.npz, registry.json, r1_choices_*.json, q1_inventory.json, r1_result.json) → CC BY-NC-SA 4.0 в DATA-SOURCES §6, SUPP-README, zenodo notes, HF card, P1 AppD, P3, replication |
| **F2** HF card без R1/NC paragraph | MAJOR | ПОДТВЕРЖДЕНА | R1/NC paragraph добавлен в `release/hf-evidence-card.md` (Licences and attribution) |
| **F3** отсутствуют licence files + R1 audit section | MAJOR | ПОДТВЕРЖДЕНА | Созданы `LICENSE-UCI321`, `LICENSE-FRED`; `planning/LICENSE-audit.md` §7 (verified sources + sha256). **Новое verified finding:** FRED Terms §II запрещает ML-training use, §III VIXCLS © CBOE pre-approval ⇒ FRED raw НЕ перераспределяется нигде; S2 = aggregate JSON only |
| **F5** NC card front-matter `cc-by-nc-sa-4.0` неточен для mixed deposit | MAJOR | ПОДТВЕРЖДЕНА | Front-matter → `license: other` (`lqm-r1-nc-mixed`) + per-part licence table в `release/nc-deposit/README.md` |

Версии после правок: P1 v0.4.14, P2 v0.4.11, P3 v0.4.12. Верификация: `make reproduce` rc=0, posthoc ALL OK, MANIFEST 5194 all OK, supplementary 57.1 MB (identity-scan clean), PDF P1=29 стр. / P3=9 стр. (body 8 + refs), CJK=0, кириллица=0. Коммит `678c693`. Повторный проход критиков glm-5.4 по исправленным текстам — `deleg_53bd7977` (integration/statistician, data-licences, consistency).

### Методолог-критик протокола (qwen4-max, deleg_680007f4, отчёт получен 2026-12-18 с задержкой)

Вердикт: **COMPLIANT** — нарушений замороженного протокола нет, BLOCKER/MAJOR нет, 5 MINOR. Все числа вердикта независимо пересчитаны с нуля (собственная реализация estimand + bootstrap без common.py): per-seed Δ maxerr=0, L/U совпали до 3.5e-18; protocol sha, spend=17 frozen, open-once (12/0), recheck 77 OK, provenance 4143 хэша — всё подтверждено. Полный отчёт: `review/R1-critic-qwen4max-methodologist.json`.

| Находка | Severity | Вердикт родителя | Правка |
|---|---|---|---|
| **F1** xmr:AdrActCnt выпал без log-записи | MINOR | ПОДТВЕРЖДЕНА (inventory фиксирует, явной log-строки не было) | Retrospective NOTE в deviations.log (2026-12-18T10:00Z); на вердикт не влияет |
| **F2** нет sha256-commitment choices при freeze | MINOR | ПОДТВЕРЖДЕНА как ограничение | Раскрыто в deviations NOTE (10:02Z); frozen code после вскрытия НЕ менялся; для будущих прогонов — логировать freeze-sha |
| **F3** recheck.py переиспользует common.py | MINOR | Уже раскрыто (п.8 выше, P1 AppD) | Риск снят независимым пересчётом методолога (≤3.5e-18) |
| **F4** make reproduce не покрывал полный R1 recheck; MANIFEST_EXIT=126 | MINOR | ЧАСТИЧНО УСТАРЕЛО: `r1_posthoc_check` уже в reproduce (rc=0); exit 126 — старый direct-exec без +x | Добавлен таргет `make r1_recheck` (77 проверок, требует локальные eval-кеши; **прогнан: rc=0, ALL OK**); `chmod +x src/p1_build_manifest.py` |
| **F5** user GO после Q2 не зафиксирован в репо | MINOR | ПОДТВЕРЖДЕНА (GO был в чате 17.12 22:52, messages 61203/61311) | `provenance.json user_decisions.main_go_and_s2_descriptor` + deviations NOTE (10:01Z) с ссылкой на сессию |

### Инженер-критик v2 (glm-5.4, deleg_967e7e4e, отчёт получен 2026-12-18 с задержкой)

Вердикт: **BLOCKER нет**; INCONCLUSIVE арифметически корректен и устойчив. 1 MAJOR (F1 month-number OOF-фолды — уже раскрыта как C7 WEAKENED; инженер предполагал направление смещения «против XV»; DEEP-VERIFY A4/M01 это опроверг (валидируемый фолд исключается целиком) — направление не установлено, тезис отозван (v0.4.19+)) + 7 MINOR. Инженер вручную проверил correctness и masked-bootstrap — дефектов нет (третья независимая проверка после методолога). Полный отчёт: `review/R1-critic-glm54-engineer2.json`.

Новые MINOR (F3 неидемпотентный stage_choices, F4 OPEN-EVAL не в deviations.log, F7 молчаливый continue по отсутствующим seed-файлам, F8 дублирующая S2-сетка в query_values) — подтверждены родителем чтением кода; в этом прогоне ни один не сработал; frozen code после вскрытия не меняется ⇒ retrospective NOTE в deviations.log (2026-12-18T10:40Z) + рекомендации guard'ов для будущих прогонов. F2/F5/F6 совпадают с уже раскрытыми находками. «Holm» в R1-текстах отсутствует (везде Bonferroni; Holm-упоминания в P1/P2 относятся к X7/P2-A — другим экспериментам, корректны).

### Статистик-критик v2 (glm-5.4, deleg_46c16b50, отчёт получен 2026-12-18 с задержкой)

Вердикт: **CORRECT_WITH_MINOR_ISSUES** — числа MATCH, bootstrap/placebo-null/multiplicity/within-stratum контрасты корректны, BLOCKER нет. MAJOR («placebo reproduces almost the entire gain» без напечатанного контраста) — та же находка, что породила I1; критик проверял HEAD a9c4402 (до правок), исправлено в `678c693`. MINOR seed-variance и eval-windows — уже раскрыты (п.16; review:63; P1:392). MINOR exchangeability — добавлено явное предложение в P1 App D Design (null предполагает within-month exchangeability V; тестируемый сигнал не может «утечь» в null). Отчёт: `review/R1-critic-glm54-statistician2.json`. Примечание: критик называет поправку «Holm» — реализован Bonferroni (в R1-текстах Holm нет).

## Артефакты

- `results/r1/r1_result.json` — вердикты, per-seed, CI.
- `results/r1/r1_choices_{S}_{seed}.json` ×12 — frozen choices + spend + placebo-perm log + sha скриптов.
- `data/r1/cache_{S}_seed{n}_d.npz` — per-task разности и кластеры.
- `audits/r1_scripts/{main_choices,main_open,main_progress,verdict,recheck}.log`.
- Данные: 4 105 Binance monthly zips (checksums verified), FRED ×4, UCI 321, CoinMetrics ×12 сетей; provenance.json.

## Что дальше (решение за пользователем)

1. Внести R1 (и A/B) в статьи как replication-раздел: «малый, статистически обнаружимый placebo-специфичный прирост на S1/S3/S4, но в 1.2–2.3× ниже порога полезности; прирост перемешанного верификатора над отсутствием верификатора не продемонстрирован» — усиливает основной тезис predictiveness ≠ utility. (Внесено: P1 AppD, P3 R1 para, replication-section.)
2. Релизный NC-компонент (a): отдельный Zenodo-депозит + HF repo, CC BY-NC-SA (Binance) / CC BY-NC (CoinMetrics), blockchain.com не публиковать.
3. Никаких post-hoc пересмотров порогов/выбора арм — eval вскрыт один раз, семейство закрыто.


## B03 — исключение S2 из публичной поставки (2026-12-19)

Решение пользователя 2026-12-19: S2 (FRED-derived) полностью исключается из публичной поставки (review-ZIP ×3 + будущий публичный repo). Причина: FRED Terms §II запрещает ML-training use; S2-головы — MLP + ridge — обучаются на FRED-сериях, право на обучение и на CC BY-лицензирование S2-деривативов не установлено (DEEP-VERIFY B03). Disclosure не снимает риск.

Механика (pack-time, по образцу D1/B01, но shipped-only): builder вырезает `cache_S2_seed{0,1,2}_d.npz`, `r1_choices_S2_seed{0,1,2}.json`, логи `dev_S2_v2.log`/`prep_S2.log`/`fetch_fred.log`; S2-блоки удаляются из shipped-байтов 6 агрегатов (`r1_result`, `q1_inventory`, `q2_power`, `placebo_minus_x`, `absolute_levels`, `blindness_hygiene`) с top-level маркером `not_shipped`. Локальные файлы сохраняют исторический S2 (placebo перегенерирован без S2 — byte-compare в `make reproduce`). `pooled_delta_descriptive` и m_bonferroni=8 сохранены (S2 был частью замороженной семьи). Frozen-код не менялся (diff daaa348 пуст).

Числа верификации: локально recheck **77 OK / ALL OK / rc=0**, posthoc **48 OK**; в поставке recheck **58 OK** (3 страты × 19 + 1), posthoc **40 OK** (3 × 12 + 4). Ledger C14: флаг `s2_not_shipped` (false локально / true в архиве). Вердикты INCONCLUSIVE ×4 не меняются; исторические числа S2 остаются в статьях как NOT_SHIPPED underpowered descriptor. Версии: P1 v0.4.21 / P2 v0.4.17 / P3 v0.4.18.
