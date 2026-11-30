# Независимая статистическая проверка ARCH

## Метод
Frozen aggregate служит контрольным значением, а не входом для восстановления той же величины. Повторные predictions одной задачи и окна одного asset не считаются независимыми наблюдениями. Проверка арифметики по seed summaries не равносильна повторной оценке по predictions. Verdict-коды не пересматриваются.

Разделы проверки: P1, P2, P3, M4, M1-v2 и Q2.

## P1 — знак эффекта зависит от метрики, доля overlap — от направления поиска

Из `results/p1/preds_real.json` восстановлены range/boundedness и agreement для каждого tool; Pearson r рассчитан по score и сохранённой correctness. В таблице ± — SD по seeds (ddof=0), не SE. В pooled bootstrap целиком выбирается cluster со всеми его строками; 2000 выборок, seed 20261117 (`results/p1/replication.json`).

|Домен и cluster|Mean r ± SD|Pooled r|Наш 95% CI|Frozen CI (`audits/x1_scripts/x1_recompute5_out.json`)|
|---|---:|---:|---|---|
|D1, 53 assets|−0.306175 ± 0.067451|−0.307100|[−0.361839, −0.250268]|[−0.361839, −0.250268]|
|D2, 750 seed×task|−0.361795 ± 0.054280|−0.361249|[−0.398545, −0.324087]|[−0.399766, −0.323390]|

D2: наш интервал совпал с **другим** frozen CI (`audits/w3_scripts/stat/d3_p1_ci_out.json`); знак не изменился. Task-cluster CI условен относительно seeds. Fisher z = atanh(r), по порядку seeds: D1 −0.1960, −0.3476, −0.3526, −0.2808, −0.4127; D2 −0.3714, −0.3405, −0.3294, −0.5068, −0.3546 (`results/p1/preds_real.json`).

Tourism: сезонный denominator MASE по context, r(score, max(0,1−MASE)) = −0.101485 против +0.123719 без clip; 94.4297% строк на floor. Series bootstrap первого seed [−0.124635, −0.077066] против frozen [−0.124635, −0.077055]: отличается выбор верхней order statistic. Все frozen seedwise CI одинаковы; seeds нельзя считать новыми рядами. Frozen bootstrap tail fraction 0.0 и Holm flag true — не утверждение о нулевой вероятности (`results/x7/{preds,x7_results}.json`).

**Overlap:** в `results/p1/preds_real.json` проверены оба train-окна того же asset/seed; совпадение — минимум 8 точек с affine residual ниже допуска. Train suffix → eval prefix: 54/265 (20.4%), frozen воспроизводится. В обе стороны по тому же правилу: **97/265 (36.6%)**. Поэтому 20.4% нельзя называть долей *всех* пересечений. Это совпадения по значениям, не сверка по timestamp; короткие пересечения не детектируются. Отдельная проверка воздействия на V_learn даёт mean r 0.623336 → 0.606851 по seed summaries, но её маска иная: 60 совпадений при 215 сопоставленных и 50 unmatched (`audits/parent_x4_d1_overlap_impact.json`). Она не оценивает воздействие всех 97 совпадений.

## P2 — знаменатель и единица resampling

`results/gates/g0v3.json` / `audits/x2_scripts/x2_ar_baselines.json`: eq/AR(2) по seeds для SW = 1.0451, 0.9745, 1.0240; AR = 1.0632, 1.1642, 1.0623; NL = 74.3768, 50.6510, 7.7598. Frozen maximum 1.164 относится к GO subset, не ко всем splits. Для tabular eq/honest cross-family ridge = 1.012036–1.987564, 9/9 выше единицы: подтверждены отношения опубликованных losses, не повторный ridge fit (`results/p2/p2_tabular.json`, `audits/x2_scripts/x2_baselines.json`).

D5: mean-of-seed-ratios eq/specialist, а не ratio-of-means. Timeseries SW/NL/AR: 1.055680 / 39.859750 / 1.157102; irregular: 1.088944 / 26.347573 / 1.192173. При пороге 1.15 проходят 2 из 6, при 1.20 — 4 из 6 (соответственно 2 и 4 из четырёх frozen GO). Оба AR-интервала по трём seeds накрывают 1.20: [1.0803,1.2339], [1.1229,1.2615]. Совпадает с `audits/w3_scripts/stat/d5_g0v3_tci_out.json` из `results/gates/g0v3.json`.

Tecator: sum(SE_specialist−SE_joint)/sum(ny) = −0.416306. Один draw выбирает исходные 36 test rows совместно для всех трёх seeds, а не 108 независимых строк. Наш percentile CI [−0.767133,+0.206917] против frozen [−0.765497,+0.232419]. **Endpoints не воспроизвелись точно**, обе оценки включают ноль; point совпал (`results/p2a/preds.json`, `audits/astra_tecator_rowclustered.json`).

## P3 — подтверждение исправления baseline

Среднее per-seed `pooled.arms['0.0'].corr` = **0.4452160795529683**, а не 0.4453957974910736 (`arms['0.2']`). Для wv=0.05/0.1 получено 0.4454429944/0.4455962181, oracle 0.5102541645. Максимальный выигрыш в sweep не достигает порога 0.02; в семейном контрасте wv=0.1 не проходит ни одна из 6 families (`results/p3/p3_results.json`).

Family-prior correctness 0.44714811764411655 минус правильный baseline = **+0.0019320380911482249** вместо +0.001752320153042941. Отношение средних within-task r = 0.8645526004, не доля объяснённой дисперсии (`audits/x3_scripts/x3_family_prior.json`, `audits/parent_g534_check.json`). Для direct router пересчитаны следующие средние по seeds (`audits/x3_scripts/x3_probes.json`); cost здесь только для выбранного tool, не стоимость получения всех scores.

|λ|Correctness|Chosen cost|Δ к arms['0.0']|
|---:|---:|---:|---:|
|0.02|0.462436|2.318889|+0.017220|
|0.05|0.459730|2.091111|+0.014514|
|0.10|0.454719|1.954444|+0.009503|
|0.20|0.407465|1.622222|−0.037751|

Исправленный router Δ при λ=0.05 совпал с `audits/parent_g534_check.json` (старый +0.014334). Greedy−policy из W3 greedy и primary baseline: +0.022546, paired seed t-CI df=2 [−0.004241,+0.049332]; если брать greedy из оригинального X3, +0.023137 [−0.002927,+0.049200]. Нельзя комбинировать точку одного fit и CI другого (`audits/w3_scripts/stat/p3_prior_share_out.json`, `audits/x3_scripts/x3_probes.json`, `results/p3/p3_results.json`).

MDE_80%: среднее сохранённых task-bootstrap MDE = 0.00100147; по family-bootstrap SE аналог 2.8×mean(SE) = 0.00128052 (`audits/x3_scripts/x3_probes.json`). Это post-hoc разрешение только для wv=0.1−0. Не переносится на router−prior. Эти проверки P3 восстанавливают контрасты по сохранённым seed statistics; training, per-task choices и task-bootstrap SD независимо не восстановлены.

## M4 и M1-v2 — условная и межseed неопределённость

Из парных `_test_corr_*` (`results/expansion/m4_results.json`), по 150 test tasks в каждом из трёх seeds: V−VF **+0.001359**, pooled paired bootstrap [−0.006332,+0.008734]; V−probe **+0.049361**, [+0.035593,+0.064513]. Оба совпали с `results/expansion/m4_summary.json`. При единице анализа seed paired t-CI соответственно [−0.020117,+0.022835] и [+0.022147,+0.076575]. Первый не исключает эффект величиной в threshold; второй не доказывает оплачиваемость: V-arm использует неоплаченные candidate outputs (`audits/parent_astra_p3_m4_check.json`).

M1-v2: у verifier во всех шести datasets × пяти seeds changed fraction, delta и обе границы равны нулю (`results/expansion/m1v2_results.json`). Следовательно, primary Δ=0 [0,0] совпадает с `results/expansion/m1v2_summary.json`. Это тождество действий на данной панели, не population equivalence. Проверка по dataset×seed, не переобучение selector.

## Q2 — power, а не наблюдаемый эффект

По `results/expansion/q2_dev_predictions.json` взят paired log(scratch/pretrained). Beijing: n=57, mean +0.147843, sample SD 0.564806; Bike: n=31, mean −0.566469, SD 1.284661. Для улучшения на 10% подставлено −log(0.9) в Φ(effect/SE−1.96). Явные предположения: 11 независимых blocks, в оптимистическом варианте также 8 независимых seeds; удвоение variance увеличивает SE в √2 раза (`src/expansion_q2_dev_pilot.py`).

|Power projection|Beijing (наш / frozen)|Bike (наш / frozen)|
|---|---:|---:|
|Conservative|0.089910 / 0.090|0.045707 / 0.046|
|Seed-averaged|0.416806 / 0.417|0.116898 / 0.117|
|Seed-averaged, 2× variance|0.234959 / 0.235|0.078391 / 0.078|

Все совпадают при точности `results/expansion/q2_dev_pilot.json`; даже оптимистическая проекция не проходит 0.80. Pilot одного seed не измеряет независимость seeds. STOP остаётся в силе.

## Как повторить и что исправить первым

Из корня запустить `python audits/arch_scripts/statistics/check.py` и `python audits/arch_scripts/statistics/diagnostics.py` с NumPy/SciPy. Скрипты не импортируют producer. Приоритет до публикации: уточнить направление overlap, сохранять timestamp окон и bootstrap index matrices; выпускать per-task selected tool, score и paired loss, чтобы MDE, ridge loss и policy deltas можно было проверять ниже уровня seed summaries. Новых научных verdict-кодов этот аудит не вводит.
