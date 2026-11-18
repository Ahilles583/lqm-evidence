# X2 — Независимые пересчёты (сводка выводов скриптов)

Все скрипты: `~/lqm-evidence/audits/x2_scripts/`. Python: `/Users/sergeiklishin/lqm-prototype/.venv/bin/python`.
Исходные данные: `results/gates/g0v3.json`, `results/p2/p2_tabular.json`, `results/g0v2_split{0,1,2}.json` (lqm-prototype, G0v2-фон).

## recompute_all.py (числа G0v3/p2 воспроизведены бит-в-бит)

- Tables 1–3 (arms × splits × modalities, средние по 3 сидам) — совпадают с черновиком во всех значениях.
- eq/sp mean-of-ratios: 1.06/39.86/1.16 (ts), 1.09/26.35/1.19 (irr), 483.57/38.55/323.69 (tab) — совпадают.
- eq/sp ratio-of-means: 1.06/41.56/1.16 (ts), 1.09/26.59/1.19 (irr), 537.43/37.17/285.08 (tab) — совпадают с p2_tables.json.
- Вердикты per-split (порог на средних): ts [GO, NO-GO, GO], irr [GO, NO-GO, GO], tab [INCONCLUSIVE, NO-GO, INCONCLUSIVE] — совпадают с g0v3_verdict.json.
- p2_tabular: joint_eq хуже ridge-oracle 9/9 (диапазон 1.81–305.55); specialist_C лучше ridge-oracle 9/9 (0.05–0.69). Подтверждено.

## x2_baselines.py (честные бейзлайны, numpy)

- Регенерация naive_mse: max |Δ| = 0.00e+00 по 9 конфигурациям — реконструкция abs-MSE валидна.
- X cross-family (тот же seed): tabular X и ts X НЕ идентичны между семействами (X зависит от траектории rng после _series). Прямой seed-leak между семействами отсутствует.
- Табличные честные бейзлайны (MASE):
  - ridge_cross (fit на A+B, eval на C): 2.71/3.46/9.53 (SW), 2.07/1.74/1.70 (NL), 1.31/1.04/1.03 (AR) — везде ≈ eq (1.0–2.0× eq), т.е. joint_eq ≈ честный линейный перенос.
  - ridge_sup16 (fit на 16 support): 0.10–0.80 (SW/AR), 1.70–2.54 (NL) — на SW/AR в 2–13× ЛУЧШЕ joint_eq_fewshot при том же ICL-бюджете.
  - floor_gC (W-маргинализация, знание g_C): 0.93–1.11 на всех 9 — тесный потолок.
  - floor_UNK (неизвестное семейство): 1.04–2.19 — NP-полный (байесовский) zero-shot floor МАССИВНО ниже eq.
- Timeseries: naive_mse на NL = 0.045–0.060 (против 0.31–1.28 у SW/AR) — знаменатель NL в 7–20× меньше; eq_abs (NL) = 0.40–3.76; const0-MASE (NL) = 185–257. Абс-MSE eq на NL объясняет 35–65% дисперсии (RMSE 0.64–1.94 при y_std 2.35), но MASE 6.7–70 из-за крошечного знаменателя.
- Irregular: то же (naive NL 0.091–0.097).

## x2_ar_baselines.py (per-series AR(p) OLS, numpy)

- Timeseries: AR(2) per-series OLS (3 коэфф., без претрейна, без нейросети): SW 0.865/0.826/0.824, AR 0.852/0.803/0.818, NL 0.951/0.862/0.864.
  joint_eq: SW 0.861/0.805/0.886, AR 0.906/0.934/0.869, NL 70.7/43.7/6.7.
  => На «GO»-сплитах eq/AR(2) = 0.97–1.16 (статистически неразличимо); на NL — eq в 7.8–74× хуже примитивного AR(2).
  => На NL даже SPECIALIST (0.856–1.048) не лучше AR(2) OLS (0.86–0.95) — специализация не даёт прироста над OLS.
- Irregular: AR(2) на заполненных (padded) точках: 0.74–0.97 — опять же паритет с eq на SW/AR (0.97–1.12) и 16–42× лучше eq на NL.

## x2_probes_lite.py (torch, CPU, 4 обучения)

- Честный specialist (tabular, 350/50 train/test split внутри C):
  - split2 C=AR s1: mase(train350)=0.006 → mase(test50)=0.016; sp/ridge(test50) = 1.89 (>1!).
  - split1 C=NL s1: mase(train350)=0.050 → mase(test50)=0.108; sp/ridge(test50) = 0.18.
  => AR: при честном (out-of-sample) оценивании specialist УХУЖШЕ ridge-oracle (0.56–0.69 in-sample → 1.89 honest). «sp/ridge 9/9 < 1» — свойство in-sample оценивания, не модели.
  => NL: sp/ridge 0.18 честный — specialist реально выучивает нелинейную связь (не линейную) на unseen точках. Это подтверждает содержательность NL-tabular результата.
- ICL-trained (обученный support-канал): fs MASE 1.75 (AR, vs G0v3-untrained 1.22) и 2.02 (NL, vs 1.68) — Обучение support-канала НЕ улучшает, даже ухудшает (в этом упрощённом tab-only сетапе). Гипотеза «мало обучить support-канал» не поддержана; дефект support-канала G0v3 не объясняет tabular-NO-GO.

## x2_lr_probe.py (torch, CPU, 4 обучения)

- lr 3e-4 → 1.802, lr 1e-3 → 1.790, lr 3e-3 → 1.714, epochs 120 → 1.892 (NL-tab, split1 s1; G0v3: 1.773).
  => Недообучение НЕ является причиной tabular NO-GO: 10× lr даёт −5%, 3× epochs — +5%. Стабильный провал.

## Статистика (execute_code, scipy)

- Per-seed eq/sp (ts): split0 [1.04, 1.04, 1.09] (sem 0.018); split2 [1.14, 1.19, 1.14] (sem 0.018).
- irr split2: [1.16, 1.21, 1.21], mean 1.192, 95% CI [1.123, 1.261] — порог 1.2 ВНУТРИ CI.
- ts split2: mean 1.157, 95% CI [1.080, 1.234] — порог 1.2 ВНУТРИ CI.
- irr split0: mean 1.089, 95% CI [0.952, 1.225] — порог 1.2 ВНУТРИ CI.
- Bootstrap (5000, resample seeds): P(irr split2 verdict != GO) = 0.30; P(irr majority GO fails) = 0.29.
- Paired t-test eq vs sp (ts): split0 t=3.12 p=0.089; split2 t=8.64 p=0.013 — неравенство eq>sp значимо, порог «≤1.2×» не «=sp».
- G0v2 ts/irr ratios (raw): split0 1.07/1.07, split2 1.15/1.19 — практически те же значения, что в G0v3.

## G0v2-фон (lqm-prototype/results/g0v2_split*.json + vault results/G0v2-results.md)

- G0v2 сырые eq/sp (ts): split0 1.07, split1 20.3, split2 1.15. irr: 1.07/28.0/1.19. tab: 432/32/259.
- G0v2-вердикт (G0v2-results.md): split0 INCONCLUSIVE (z-порог, sd огромен), split1/2 NO-GO (paired z > 2 на 2+ модальностях) — критерий Z-ЗНАЧИМОСТИ, не ratio ≤ 1.2.
- => «Sign flip» G0v2 NO-GO → G0v3 GO на ts/irr — смена КРИТЕРИЯ (z-значимость paired-gap → ratio-of-means ≤ 1.2), при почти неизменных числах. Фиксы mean-pool/UNK не «раскрыли сигнал» на ts/irr — числа не изменились.
- tabular: G0v2 5.93 → G0v3 7.93 (split0); joint_eq_fewshot 3.45 → 1.98: фикс support-токенов улучшил fewshot на tabular (~40%), остальные числа статичны.
