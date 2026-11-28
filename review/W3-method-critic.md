# W3 — методолог-критик: атака догм D1, D4, D6 + leakage-аудит

Дата: 2026-11-28. Роль: w3-method (код + данные). База: HEAD `a59f4ac` (брифинг-база `fe83481`; diff между ними — только paper/figures/review, код src/ и shipped JSON не менялись: `git diff --stat fe83481 HEAD` не содержит src/** и results/**).
Метод: чтение актуального `src/`, `audits/x3_scripts/`, shipped JSON; два собственных контрфактических прогона в `audits/w3_scripts/method/` (read-only на shipped данных, пишут только свои JSON). Все числа ниже — из кода/JSON или из моих прогонов с печатью; self-report не принимался.

## Сводка вердиктов

| # | Severity | Мишень | Вердикт | Суть |
|---|---|---|---|---|
| M1 | P2 | D1: канал 1 конструктивно не может конвертировать instance-информацию | **limited** | Политика не видит V при выборе (`p3_run_p3.py:44-45,50-54`); оговорка уже раскрыта в paper (:66); остаточный дефект — confound seed↔wv (:87) |
| M2 | P2 | D1: фальсифицируемый положительный тест (мой прогон) | **limited** | V-as-input policy: Δ=+0.0110 при меньшей стоимости; ниже δ=0.02, но знак положителен 3/3 seeds — «нулевая utility» не доказана |
| M3 | P2 | D4: prior_share≈0.86 как отношение корреляций | **stands** | Уже смягчено в paper (ratio, не variance); дефекта формулировки нет |
| M4 | P1 | D4: отсутствие cost-matched контрфактического теста | **limited** (сильная форма refuted) | Мой прогон: greedy V > greedy prior при равной/меньшей стоимости, Δ=+0.0173, paired CI [+0.0034,+0.0319] исключает 0; экономическая оговорка (cost 24) остаётся |
| M5 | P1 | D6: полнота claim ledger | **limited** | 10/13 match=True; C6 без поля match, C7 weakened, C8 (финальный вердикт) independent_recheck=null |
| M6 | P2 | D6: correlated errors / model monoculture | **limited** | W2/W3 дети преимущественно qwen-семейства; реальный mitigation — parent arbitration + детерминированный recompute; disclosure честный |
| M7 | P2 | Leakage: p2a ridge fit/eval split | **stands** | Дефект не найден: split до стандартизации, train-only mu/sd, ridge fit на tr/eval на te |
| M8 | P1 | Leakage/post-hoc: предрегистрация не доказуема по git | **limited** | P1/P3/G0v3/G8 протоколы и результаты в одном коммите `fda4674`; отдельный freeze только у p2a (`19facf1` → `e033d32`); пороги в коде совпадают с протоколами, следов подгонки нет |
| M9 | P2 | Leakage: V_learn tool-identity + overlap окон | **stands** | Раскрыто (P1 §5.6, P3 :17), аблация −0.006, X10 leak-fixed + asset-disjoint подтверждает |

Итог по догмам: **D1 — limited, D4 — limited (сильная форма «instance-информация бесполезна» — refuted моим cost-matched тестом), D6 — limited**. Ни одна не refuted целиком и ни одна не stands целиком. Leakage в p2a/p1 fit-eval разделении не найден (M7 stands); главная реальная проблема — недоказуемость хронологии предрегистрации (M8) и неполнота ledger (M5).

---

## 1. D1 — «predictiveness ≠ utility»: тавтология или дизайн?

### M1 (P2) — Канал 1 не может использовать instance-score by construction — **limited**

**Доказательство из кода** (`src/p3_run_p3.py`, актуальный HEAD):
- `train_policy` (:31-48): вход политики — только `Xtr` (9 task features, :26,32-33); V попадает **исключительно в reward**: `reward = Ct - w4*ct[None,:] + wv*Vt` (:45). Голова `pol` (:35-36) отображает 9 features → 6 logits, V-входа нет.
- `eval_choices` (:50-54): `pe = softmax(pol(Xn))`, `Xn` из `Xev` — снова только task features. Instance-score `Vev` при выборе не наблюдается.
- Следствие: канал «verifier-in-reward» может передавать instance-информацию только через усреднённый градиент на train; на eval политика физически не различает два таска с одинаковыми 9 features, но разными V. Нулевой Δ канала 1 при высоком r_resid — отчасти **свойство архитектуры**, а не эмпирический факт о верификаторах.

**Почему limited, а не refuted:** paper это уже знает и раскрывает дословно — `paper/P3-icbinb-en.md:66`: «the policy never sees instance scores at selection time — V enters only the training reward (`src/p3_run_p3.py`), so this channel cannot exploit instance signal at eval by construction»; :76 скоупит негативный claim «in the Tested Conversion Channels»; финальный вердикт в shipped `results/p3/p3_results.json` — `P3-INCONCLUSIVE`, не «redundancy universal». Т.е. тавтологична только узкая формулировка «predictiveness не конвертируется», и авторы её не делают. Догма D1 в сильной форме («дизайн доказывает бесполезность instance-сигнала») — не подтверждается кодом; в раскрытой слабой форме — корректна.

**Остаточный дефект (тоже уже disclosed, :66b):** `p3_run_p3.py:87` — `seed=seed + int(wv*1000)`: init seed со-варьирует с wv, поэтому Δ(wv) confounded с инициализацией. Это делает даже слабый негативный результат канала 1 не чисто причинным. Исправление тривиально (фиксированный init seed при varying wv), не сделано.

**Что было бы фальсифицируемым положительным тестом:** политика, которая **видит** V(task,tool) на входе при выборе, при том же reward и стоимости. См. M2 — я его выполнил.

### M2 (P2) — Положительный тест выполнен: instance-V на входе даёт суб-δ, но ненулевой выигрыш — **limited**

Прогон: `audits/w3_scripts/method/w3_d1_vinput_policy.py` → `w3_d1_vinput_policy.json`. Дизайн: две MLP-политики одной архитектуры/epochs/reward (`C − 0.05·cost`, без wv), отличающиеся только входом: 9 task features vs 9 features + 6 V-scores (V — learned verifier той же рецептуры, что x3). Train/eval split из shipped `results/gates/g8_preds.json`, 3 seeds, paired family-cluster bootstrap (2000, seed 20261128).

Результат (aggregate из моего JSON):
- prior-only policy: corr 0.4452, cost 2.120
- V-as-input policy: corr 0.4562, cost **2.059** (дешевле)
- Δ = **+0.0110**, mean per-seed CI [**+0.0004**, +0.0238]; per-seed Δ: +0.0080 / +0.0140 / +0.0110 (3/3 положительны); seed1 CI [+0.0011, +0.0285] исключает 0; choice agreement ≈ 0.91.

Интерпретация: канал, который P3 не тестировал, конвертирует instance-сигнал в **положительный** выигрыш при **меньшей** chosen-cost. Выигрыш ниже предрегистрированного δ=0.02, поэтому это не «опровержение P3», но и не ноль: утверждение «instance-информация не даёт utility» в этом пуле **ограничено** (limited), а не доказано. Оговорки моего теста — в §5 (в т.ч. полная стоимость скоринга всех кандидатов, cost 24, здесь тоже не учтена — как и в канале 2 самих авторов).

**Вердикт D1: limited.** Рамка не тавтология целиком: канал 2 (direct V-router) V видит, и он честно просканирован; но канал 1 конструктивно слеп к instance-score, а единственный способ проверить «конвертируемость» — V-as-input — авторами не тестировался и при тестировании даёт знак «+».

---

## 2. D4 — family-prior избыточность

### Как считается prior и greedy (код)

`audits/x3_scripts/x3_family_prior.py`:
- family-prior (:48-52): `Vp[fam_ev==f] = Ctrm[fam_tr==f].mean(0)` — константный per-(family,tool) профиль из **train**-correctness; instance-знания нет.
- greedy (:59-61): `ch = P.argmax(1)`, corr = mean C выбранных тулзов. Cost в этом скрипте не участвует вовсе (argmax без λ).
- instance-сигнал (:87-98): вычитание per-(fam,tool) mean из V и C **на eval**, затем within-task centered r → `r_instance_deviation`.

Shipped `audits/x3_scripts/x3_family_prior.json` (aggregate): `r_within_V=0.928`, `r_within_Vprior=0.802`, `greedy_V=0.4684`, `greedy_Vprior=0.4471`, `r_instance_deviation=0.7693`.

### M3 (P2) — «prior объясняет 86% сигнала» как ratio — **stands**

Числа 0.802/0.928 = 0.864 — отношение корреляций, не доля объяснённой дисперсии; paper `P3-icbinb-en.md:7` прямо оговаривает «a ratio of correlations, not explained variance». Дефекта формулировки в актуальном тексте нет — stands (претензия W2 закрыта авторами).

Отмечу методологическую мелочь без отдельного finding: `r_instance_deviation=0.769` центрирует C по **eval**-профилям (:93) — это допустимо для диагностики (не для политики), но величина не является out-of-sample предсказательной; в paper она как диагностика и подана.

### M4 (P1) — Cost-matched контрфактического теста в shipped данных НЕТ; мой тест опровергает сильную форму «prior избыточен» — **limited** (сильная форма D4 — refuted)

**Что есть в shipped:** `x3_family_prior.json` сравнивает greedy V vs greedy prior **без стоимости** (Δ=+0.0212); `x3_probes`/paper :58 сравнивают V-router с trained policy, но λ выбирается post hoc на eval и сравнение не paired-cost-matched. Paper :7 честно пишет: «the remaining ≈ +0.021 is a selector-mean difference, **not demonstrated instance-information value at equal cost**». Т.е. авторы сами признают: контрфактического теста «V против prior при равной стоимости» нет.

**Мой тест** (`audits/w3_scripts/method/w3_d4_costmatched.py` → `w3_d4_costmatched.json`): обе политики видят стоимость одинаково — `argmax(V − λ·cost)` vs `argmax(Vprior − λ·cost)`, λ-сетка {0, 0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.15, 0.2}, тот же shipped g8 split, 3 seeds, paired family-cluster bootstrap (2000).

Ключевые точки (aggregate по 3 seeds, `cost_gap = cost_V − cost_prior`):

| λ | corr V | corr prior | cost V | cost prior | Δcorr | mean CI |
|---|---|---|---|---|---|---|
| 0.02 | 0.4624 | 0.4451 | 2.319 | 2.389 | **+0.0173** | [+0.0034, +0.0319] |
| 0.03 | 0.4619 | 0.4463 | 2.186 | 2.333 | +0.0156 | [+0.0025, +0.0296] |
| 0.05 | 0.4597 | 0.4463 | 2.091 | 2.333 | +0.0134 | [+0.0009, +0.0272] |

При λ=0.02 стоимости почти равны (gap −0.07 в пользу V), а Δ=+0.0173 с CI, исключающим 0; на всех трёх seeds есть ≥6 λ-точек с cost_gap≤0 и Δ>0. Т.е. **instance-информация даёт выигрыш при равной/меньшей chosen-tool стоимости** — сильная форма D4 («весь выигрыш V объясняется family-prior; instance-компонент бесполезен») опровергнута на этом пуле.

**Почему общий вердикт limited, а не refuted:** экономическая оговорка авторов (:58) остаётся в силе и не снимается моим тестом: чтобы получить V для всех 6 кандидатов, нужно прогнать все 6 тулзов — полная стоимость скоринга 24 против 2.12 у cost-only политики. Мой cost-matched тест сравнивает **chosen-tool cost**, как и все shipped сравнения; при учёте scoring-cost ни V-router, ни V-as-input policy не доминируют по Парето. Слабая (экономическая) форма D4 — stands; сильная (информационная) — refuted.

**Falsifiable hypothesis для авторов (уже частично исполнена мной):** H0: «при равной ожидаемой chosen-cost E[cost(argmax(V−λc))] = E[cost(argmax(Vp−λ'c))] Δcorr ≤ 0». Отвергается на shipped g8 pool (λ=0.02: Δ=+0.0173, CI [+0.0034,+0.0319]). Для полного закрытия нужен предрегистрированный прогон с (a) фиксированным λ до eval, (b) учётом scoring-cost, (c) per-family CI — тогда результат станет регистрируемым, а не post-hoc, как мой.

## 3. D6 — multi-model critic waves и disclosure

### M5 (P1) — Полнота claim ledger: 10/13, финальный вердикт без recheck — **limited**

Проверено программно по `results/p1/claim_ledger.json` (13 claims, C1–C13; поле `independent_recheck` — dict или null; `match` живёт внутри recheck, не на верхнем уровне):

| Claim | independent_recheck | match |
|---|---|---|
| C1–C5 | есть | True (5/5) |
| C6 | есть, но **без match** — hardcoded `{"D1_seeds_4of5": true, "D2_seeds_3of5": true}` (`src/p1_build_claim_ledger.py:124-127`) | — |
| C7 | есть, статус weakened (`protocol_before_data_strict=false`, tolerance 0) | — |
| C8 «Final pre-registered verdict» | **null** (`p1_build_claim_ledger.py:134-135`: `add("C8", ..., None)`) | — |
| C9–C13 | есть | True (5/5) |

Три конкретных дефекта:
1. **C8 — самый важный claim статьи (финальный вердикт) — единственный вообще без independent_recheck.** Вердикт копируется из `replication.json` без пересчёта из per-seed r по правилам протокола (R1: r<−0.1 и т.д.). Проверка тривиальна и должна быть в билдере.
2. **C6 — self-report внутри «independent» поля:** булевы константы `True` захардкожены в билдер (:127), а не вычислены. Я пересчитал независимо из per-seed `replication.json`: D1 |r_fail|>|r_pass| = **4/5**, D2 = **3/5** — hardcoded значения **совпадают с данными** (details в `audits/w3_scripts/method/w3_evidence_c6.txt`), т.е. утверждение верно, но механизм верификации — декларация, а не recheck. При дрейфе данных ledger этого не поймает.
3. **C4 match — только знак:** `match: l1 > 0 and l2 > 0` (`p1_build_claim_ledger.py:101`), не сравнение значений; численный bit-match делегирован внешней волне G53-2 (:99, `audits/glm53_2_scripts/`) и в билдере не воспроизводится. Это disclosed (:100 «raw recheck performed by critic wave, not at build time»), но означает: idempotent-билдер сам по себе не гарантирует C4.

Ответ на вопрос брифинга «все ли claims имеют independent_recheck и match»: **нет — 10/13 имеют оба; C6 без match (hardcode), C7 weakened без match, C8 без recheck.** Итог limited, не refuted: 10 числовых claims действительно пересчитываются из сырых/агрегированных артефактов при каждом билде (C2/C3 — из `preds_real.json` собственной реализацией `v_old`, :16-22, независимой от `p1_run_replication.py`), и мои spot-check (C6) совпали.

### M6 (P2) — Correlated errors: «multi-model» — фактически монокультура + parent-арбитраж — **limited**

Факты:
- Брифинг W3 (`review/W3-critics-briefing.md:4`): «Модель детей: qwen4-max (шлюз qwencloud/alibaba). OpenAI — только по явной команде (не давалась)». Все дети W3, включая меня, — одна модель. Разнообразие ролей (методолог/данные/визуал) не создаёт независимости ошибок: общие слепые зоны одной модели коррелированы по построению.
- История волн неоднородна: в репо есть `audits/glm53_*_scripts` (GLM-волна), `audits/astra_scripts` + ledger `publication_formats`: «OpenAI Sol6.2/Astra6.2 adversarial+counter wave applied parent-verified 2026-11-20». Т.е. «multi-model» исторически было (qwen + GLM + OpenAI-волна), но текущая W3 — снова одна модель, и слово «multi-model» к ней неприменимо.
- **Что реально защищает от correlated errors — не число моделей, а детерминированный recompute:** parent-скрипты (`audits/parent_x7_check.py`, `parent_p2a_check.py`, `parent_p3_ties_check.py` и др.) пересчитывают headline-числа из raw preds независимой реализацией (ledger C9: max|Δ|≈1e-16; C12: parent max|Δ|=0.0). Это верификация кодом, а не мнение второй LLM, и она сильнее любого «второго критика».
- Disclosure в papers честный: P1 :291 описывает ledger и его ограничения, C7 прямо признаёт недоказуемость предрегистрации по mtime. Но нигде в paper не сказано, что критик-волны W2/W3 — одна модель; для TMLR/ICBINB «LLM-disclosure достаточно» лишь если раскрыт и состав волн. Рекомендация: одна фраза в disclosure о модели/шлюзе детей каждой волны и о том, что арбитр — тот же шлюз.

Self-report verification как метод: главная слабость не «мало моделей», а то, что часть «independent» полей заполняется декларативно (M5.2) или ссылкой на внешнюю волну без артефакта в билдере (M5.3). Пока каждое такое поле не заменено вычислением из shipped raw, «parent-verified» остаётся организационной, а не механической гарантией.

**Вердикт D6: limited.** Метод работоспособен благодаря детерминированным recompute и parent-арбитражу (реальные находки волн: C5 refuted, C7 weakened, X7 not-replicated — все подтверждены кодом), но (a) текущая волна не multi-model, (b) ledger неполон (M5), (c) disclosure состава волн отсутствует.

---

## 4. Leakage-аудит: p2a, p1, пороги

### M7 (P2) — p2a ridge fit/eval split — **stands** (дефект не найден)

`src/p2a_openml.py` (актуальный):
- split (:32-35): permutation rng(seed=1000+dataset_id), 70/15/15 tr/va/te — **до** какой-либо статистики.
- стандартизация (:36-38): `mu=X[tr].mean(0)`, `sd=X[tr].std(0)`, `ym/ys` из y[tr]; применяются ко всем — train-only leakage нет.
- ridge (:87-95): `Xtr=d["x"][d["tr"]]`, fit `w=solve(Xtr1ᵀXtr1+αI, Xtr1ᵀytr)`, eval на `te`; bias не регуляризуется (:91) — корректно. α=1.0 фиксирован (:132), не подбирался по te.
- LODO (:117-126): joint-арм тренируется на `others` (без held-out датасета); few-shot support берётся из `C["tr"]` (:97-100), не из te. Specialist — на tr held-out. Naive-baseline = предсказание train-mean (:84, y стандартизован train-статистиками) — честный denominator.
- Протокол frozen отдельным коммитом `19facf1` («before any run») **до** коммита результатов `e033d32` — единственный кейс в репо с git-доказанной предрегистрацией (см. M8).

Единственная теоретическая придирка: split per-dataset фиксирован seed=1000+i и одинаков для всех arms/seeds — это common random numbers (плюс для сравнений), не leakage. Вердикт stands.

### M8 (P1) — Предрегистрация P1/P3/G8/G0v3 не доказуема по git; следов подгонки порогов нет — **limited**

- Первый коммит репозитория `fda4674` («P1/P2/P3 evidence: protocols, raw results, recompute scripts») содержит **одновременно** 5 protocols + 18 results + 14 src. Порядок «протокол до данных» внутри него не восстановим; mtime-проверка C7 честно показывает `protocol_after_data` и статус weakened (`p1_build_claim_ledger.py:129-133`).
- Пороги в коде **совпадают** с протоколами (проверено построчно):
  - P1: `protocols/p1_replication-protocol.md:24-26` (r<−0.1 CONFIRMED / r>+0.1 REFUTED / fail=C<0.5) ↔ `p1_run_replication.py` / ledger recompute (`f = C < 0.5`, :37).
  - P3: `protocols/p3_routing-protocol.md:11,20-21` (δ=0.02, ρ=0.1) ↔ `p3_run_p3.py:21-22` (`DELTA_THR=0.02`, `RESID_THR=0.1`) и verdict-логика :166-178 — буква в букву.
  - G0v3: `src/g0v3_verdict.py:24-30` — правило применяется к **mean over seeds** (`rows.mean(0)`, :25): `fs<0.8 OR eq<=1.2*sp`; NO-GO `eq>1.5*sp AND fs_imp<0.20`; majority по 3 splits (:38-39). Я независимо пересчитал все 9 ячеек из shipped `results/gates/g0v3.json` — **0 расхождений** с `g0v3_verdict.json`. Пограничность: irregular split2 seed-mean ratio = **1.192** при пороге 1.2 (запас 0.008; per-seed ratios 1.160/1.210/1.206 — 2/3 seeds выше порога, но правило агрегирует до сравнения, и это зафиксировано в коде/протоколе, не подобрано постфактум). GO по этой ячейке хрупкий к выбору агрегации — авторам стоит раскрыть чувствительность; на финальные modality-вердикты (timeseries GO 2/3, tabular INCONCLUSIVE, irregular GO 2/3) это не влияет, т.к. split0 GO устойчив.
- Post-hoc элементы **маркированы как post-hoc**: λ-скан V-router («chosen post hoc on eval», P3 :7,:58), mechanism probes (:25 «post-hoc, marked as such; they do not change the pre-registered verdict»). Пороги после просмотра данных не менялись — единственные правки протоколов (deviations-log P1 :34-35) датированы «до расчёта метрик» и не трогают пороги.

Итог: подгонки порогов не обнаружено (это было бы refuted-находкой против авторов — не нашёл), но **сильное утверждение «предрегистрировано» для P1/P3/G8 держится только на содержании deviations-log, не на верифицируемой хронологии** — авторы это сами зафиксировали в C7. Для внешнего рецензента это P1-ограничение доказательной силы, не обвинение в фальсификации. Вердикт limited.

### M9 (P2) — V_learn tool-identity shortcut + overlap окон — **stands** (раскрыто и количественно ограничено)

- `src/p1_run_replication.py:96-100`: фичи V_learn включают one-hot тулза, `sr` (corr с reference) и `|pred−ref|`, где reference-предсказание совпадает с выходом одного из пула тулзов → детерминированный tool-identity сигнал. Раскрыто: P1 :256 («a deterministic tool-identity signal does [leak]»), аблация ≈ −0.006 pooled r; correctness в фичи не входит (:100 — только prediction-vs-support статистики).
- Overlap train/eval окон D1: 20.4% (исправлено с багованных 27.1%), влияние ≈ −0.017 r; предрегистрированный asset-disjoint rebuild X10 (`src/x10_d1_nonoverlap.py`) подтверждает инверсию (r_clip −0.220, CI [−0.281,−0.156]) и learnability (+0.743) без overlap. Ledger C10: corr_mismatch_count=0.
- P3 verifier: reference-фичи совпадают с двумя тулзами пула — раскрыто P3 :17 с той же аблацией −0.006.

Все три канала утечки известны авторам, измерены и не меняют знаков headline-claims. Вердикт stands — новых скрытых leakage-каналов в p1/p2a fit-eval разделении я не нашёл.

## 5. Ограничения моих прогонов

Честный список того, чего мои два теста НЕ доказывают:
1. **Оба теста post-hoc и на том же g8 pool** (3 seeds × 300 eval), на котором обучались верификаторы и политики авторов. λ-сетка и w4 просмотрены мной на eval — как и у авторов, это descriptive, не предрегистрированный тест. Мои CI — paired family-cluster bootstrap с 6 кластерами; при 6 кластерах нижние границы хрупки (seed0 CI включает 0 в M2).
2. **Scoring-cost не учтён** (как и в shipped канале 2): V для 6 кандидатов требует прогона всех 6 тулзов (полная стоимость 24). Мои «cost-matched» — это chosen-tool cost. Экономический вывод авторов (no Pareto dominance) моими тестами не опровергнут.
3. **V-as-input политика (M2) обучена с Vtr, посчитанным на train** (`train_learned_verifier(Xtr,...,Xtr)` — in-sample скоринг train-строк, как в `p3_run_p3.py:127`); eval-V — out-of-sample. Это воспроизводит рецептуру авторов, но означает лёгкий train/eval сдвиг распределения V-входа.
4. Я — ребёнок той же модели qwen4-max, что и остальные критики W3 (M6): мои находки тоже подвержены correlated errors; поэтому все числовые утверждения выше привязаны к воспроизводимым скриптам и shipped JSON, а не к моему суждению.

## Артефакты этой волны (все — только в моём каталоге)

- `audits/w3_scripts/method/w3_d1_vinput_policy.py` / `.json` — M2.
- `audits/w3_scripts/method/w3_d4_costmatched.py` / `.json` — M4.
- `audits/w3_scripts/method/w3_evidence_*.txt` — сохранённые выводы проверок (ledger, C6 recompute, git-хронология, пороги, x3 aggregates).
- Отчёт: `review/W3-method-critic.md` (этот файл).

Запрещённые пути (paper/**, results/**, src/**, review/W2-*, чужие отчёты) этой волной не изменялись: все мои записи — untracked-файлы `audits/w3_scripts/method/*` и `review/W3-method-critic.md`. Отмечу для арбитра: в `git status` на момент проверки есть чужие модификации `paper/latex/*.{aux,pdf}` (LaTeX-сборки) и `review/W3-critics-briefing.md` (обновления брифинга родителем), а также чужой untracked `review/W3-stat-critic.md` — к моей волне они не относятся.

## Приоритетный список требований к авторам

1. **(P1, M5)** Заменить hardcode C6 вычислением из per-seed данных; добавить recheck C8 (пересчёт финального вердикта из per-seed r по правилам R1/R2); сделать C4 match численным (или встроить G53-2 recheck в билдер).
2. **(P1, M4)** Предрегистрировать cost-matched тест V vs family-prior (фиксированный λ, paired CI, учёт scoring-cost) — мой прогон показывает, что сильная форма redundancy-claim не пройдёт.
3. **(P1, M8)** Для camera-ready: либо смягчить слово «pre-registered» до «protocol-frozen (ordering not git-verifiable)» везде, где хронология не доказуема, либо вынести артефакты freeze-коммитов (как сделано для p2a).
4. **(P2, M1)** Убрать confound `seed + int(wv*1000)` и прогнать V-as-input канал; раскрыть чувствительность G0v3-агрегации (mean-over-seeds vs per-seed majority) для пограничной ячейки irregular split2 (ratio 1.192 vs порог 1.2).
5. **(P2, M6)** Раскрыть состав моделей каждой критик-волны в LLM-disclosure.
