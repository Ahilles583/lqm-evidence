# W3-stat — статистик-критик: атака догм D2, D3, D5 + пересчёт load-bearing чисел

Дата: 2026-11-28. База: `fe83481` (брифинг W3). Роль: w3-stat.
Правила соблюдены: только чтение `paper/**`, `results/**`, `src/**`, чужих отчётов; свой код — `audits/w3_scripts/stat/`; все числа ниже напечатаны из реального выполнения (логи `*_out.log` рядом со скриптами).

## Метод

Собственные реализации (без импорта `src/` и `audits/`-кода; формулы сверены чтением):
- `d3_p1_ci.py` — V_old_real per (task,tool) из `results/p1/preds_real.json`; per-seed Pearson r; mean of per-seed task-bootstrap bounds; pooled cluster bootstrap (D1: asset, D2: (seed,task)); seed-level t-CI (df=4). B=2000, seed 20261117. Guard: per-seed r vs shipped `replication.json` — max|Δ| = 0.000e+00 на обоих доменах.
- `d2_monash_clip.py` — MASE (seasonal-naive denominator), V_old (V1 boundedness + V2 agreement <0.5), c = clip(1−MASE, −a, 1) при a ∈ {0, 0.5, 2.0} + unclipped; series-cluster bootstrap CI. Guard: r_clip vs `results/x7/x7_results.json` — |Δ| = 0.00e+00 на 6/6 датасетах.
- `d5_g0v3_tci.py` — eq/sp per-seed отношения из `results/gates/g0v3.json`, mean-of-ratios, 95% Student t-CI (df=2); sensitivity порога {1.10, 1.15, 1.20, 1.25, 1.30}; ретроспектива G0v2. Guard: mean-of-ratios vs shipped — match=True на 9/9 клетках.
- `p3_prior_share.py` — собственная пересборка features + собственный torch-тренер verifier (архитектура сверена чтением `src/g8_verifiers.py`); within-task r, family-prior profile, greedy argmax. Guards: Vprior-каналы |Δ| ≤ 2.05e-08; trained-V каналы |Δ| ≤ 1.67e-03 (недетерминизм повторного обучения MLP — раскрыт ниже).

## Сводные вердикты (детали по секциям)

| Догма | Вердикт | Ключевой факт |
|---|---|---|
| D2 «clipped metric создаёт инверсию» (P1/Monash) | **stands** (уточнение: не конкретный порог, а сам floor; scale-dependent) | знак r стабилен на 6/6 при floors {0, −0.5, −2}; unclip меняет знак на 2/6 |
| D3 «mean of per-seed CI bounds» как estimand (P1) | **limited** | как CI невалиден (нет номинального покрытия); как descriptive — допустим; раскрытие в статье уже есть; знак устойчив во всех трёх интервалах |
| D5 «tolerance GO (scoped)», порог 1.2 (P2) | **limited** | 1.2 предрегистрирован до прогона (mtime-порядок), но GO knife-edge: 2/4 клеток при 1.15 → 4/4 при 1.20; t-CI пересчёт подтверждает 3/4 threshold-inside-CI |
| D4/P3 prior_share ≈0.86 и greedy +0.021 | **limited** | prior_share = 0.8646 подтверждён; +0.021 подтверждён; но +0.023 над trained policy seed-level t-CI [−0.004, +0.049] включает 0 |

## Findings (реестр)

| ID | Severity | Догма | Суть | Вердикт догмы |
|---|---|---|---|---|
| W3S-01 | P2 | D3 | mean-of-bounds — не CI; добавить seed-level t-CI как primary | limited |
| W3S-02 | P2 | D3 | pooled cluster CI ≠ mean-of-bounds (разные estimand); MC-расхождение с X1 ~0.001 | limited |
| W3S-03 | P2 | D2 | знак не зависит от значения floor; зависит от наличия clip | stands |
| W3S-04 | P1 | D5 | threshold-sensitivity: GO 2/4@1.15 vs 4/4@1.20; irr AR mean 1.1922 | limited |
| W3S-05 | P2 | D5 | предрегистрация подтверждается только mtime-порядком (один коммит на оба файла) | stands (caveat) |
| W3S-06 | P2 | D5 | t-CI по 3 seed-отношениям хрупок (NL: 70.1/41.7/7.8 → CI включает отрицательные) | limited |
| W3S-07 | P1 | D4/P3 | greedy-преимущество +0.023 не отделено от 0 на seed-level (n=3) | limited |
| W3S-08 | P2 | D4/P3 | недетерминизм повторного обучения V: guard до 1.67e-03 | stands |

---

## §1 D3 — estimand «mean of per-seed CI bounds» (P1)

**Догма (W2):** pooled CI пересчитывать не нужно, достаточно подписи «mean of per-seed bounds» + оговорка (`review/W2-arbitration.md:20`).

**Контраргумент.** Среднее границ пяти независимых bootstrap-интервалов — не доверительный интервал ни для одного фиксированного estimand: усреднение квантилей не сохраняет номинальное покрытие, и интервал не отвечает ни на вопрос «где лежит seed-mean r», ни «где лежит pooled r». Проверка: пересчитал оба интервала своим кодом из shipped `results/p1/preds_real.json` + `replication.json` (`audits/w3_scripts/stat/d3_p1_ci.py`, лог `d3_out.log`).

Напечатано (guard per-seed r vs shipped: max|Δ| = 0.000e+00 на D1 и D2):

```
== D1 ==
 per-seed r: [-0.193523, -0.33426, -0.338664, -0.273658, -0.39077]
 A) mean of per-seed CI bounds (recomputed): [-0.432348, -0.188380]
    shipped ci_lo_mean/ci_hi_mean:           [-0.432348, -0.188380]
 B) pooled cluster CI (53 clusters, 1325 rows): r=-0.307100 CI [-0.361839, -0.250268]
    X1 reference: r=-0.307100 CI [-0.361839, -0.250268] |dr|=0.00e+00
 C) seed-level t-CI (df=4): [-0.399812, -0.212537] width=0.1873 vs A width=0.2440 vs B width=0.1116
== D2 ==
 per-seed r: [-0.355204, -0.327885, -0.318004, -0.467456, -0.340426]
 A) mean of per-seed CI bounds (recomputed): [-0.445231, -0.275470]
    shipped ci_lo_mean/ci_hi_mean:           [-0.445231, -0.275470]
 B) pooled cluster CI (750 clusters, 4500 rows): r=-0.361249 CI [-0.398545, -0.324087]
    X1 reference: r=-0.361249 CI [-0.399766, -0.323390] |dr|=0.00e+00
 C) seed-level t-CI (df=4): [-0.437148, -0.286442] width=0.1507 vs A width=0.1698 vs B width=0.0745
```

Факты:
1. **W3S-01 (P2).** Estimand A действительно не CI: его ширина (D1: 0.2440) больше и seed-level t-CI (0.1873), и pooled cluster CI (0.1116), при этом он не покрывает ни один из трёх естественных estimand с заявленным 95%. Файл: `src/p1_run_replication_v2.py:90-91` (`ci_lo_mean = np.mean(bounds)`), `paper/P1-draft.md:85` (Table 1 уже честно называет это «means of per-seed 95% task-bootstrap endpoint pairs … not a single CI»). Т.е. **дефект раскрыт текстом, но не устранён статистически**: в Table 1/4 и Fig 1/3 (W2-02/03) интервал остаётся в роли headline-uncertainty. Вердикт догмы: **limited** — «достаточно подписи» верно только если читатель не использует интервал как CI; корректный primary — seed-level t-CI (unit = seed, df=4) либо pooled cluster CI с явным estimand.
2. **W3S-02 (P2).** Estimand B ≠ A численно: D1 [−0.362, −0.250] vs [−0.432, −0.188]; D2 [−0.399, −0.324] vs [−0.445, −0.275]. Мой независимый D2-CI [−0.398545, −0.324087] против X1 [−0.399766, −0.323390]: Δ границ ≈ 0.0012 при том же B=2000/seed 20261117 — Monte-Carlo-шум из-за порядка конкатенации кластеров (point r совпадает бит-в-бит). Это не ошибка статьи, но показывает: MC-точность границ ~1e-3, и «pooled CI уже в статье» (P1 §3.1, `paper/P1-draft.md:9`) не отменяет того, что headline-таблицы показывают другой интервал. Cluster-структура в B учтена корректно: D1 — 53 asset-кластера поверх 5 seeds (окна перекрываются внутри asset), D2 — 750 (seed,task)-кластеров. Псевдорепликации в B нет; в A она отсутствует по построению (per-seed интервалы), но усреднение границ смешивает два уровня (task внутри seed и seed между собой) без явной модели.
3. Знак инверсии устойчив: все три интервала на обоих доменах целиком < 0. Содержательный вывод P1 не зависит от выбора estimand — спор только о том, какой интервал показывать.

**Steelman альтернативы.** (а) «Mean-of-bounds — просто descriptive-сводка разброса, никто не обещал покрытие» — да, текст v0.4.5 это и говорит; тогда претензия сводится к W2-02/03 (визуальная роль интервала), severity P2, не P0. (б) «Pooled cluster CI уже добавлен в §3.1 — догма stands» — добавлен, но как robustness-check; Table 1 и фигуры остаются на A. Пока primary-интервал в таблицах — невалидный как CI, «stands» преждевременно.

**Вердикт: limited.** Что менять (experiment-free): в Table 1/4 колонку bounds дополнить (или заменить) seed-level t-CI [−0.400, −0.213] (D1) / [−0.437, −0.286] (D2) с подписью estimand «mean r over 5 data-split seeds»; pooled cluster CI оставить как dependence-aware интервал для pooled r; mean-of-bounds — максимум в appendix как descriptive. Числа выше — из `d3_out.log`.

## §2 D2 — Monash: зависит ли знак инверсии от порога clip

**Догма (W2/статья):** «clipped metric создаёт инверсию»; INVERSION-NOT-REPLICATED на Monash (2/6 negative, `paper/P1-draft.md:9,213`). Вопрос атаки: не артефакт ли это конкретного порога clip = 0 (`src/x7_metrics.py:80,184`)?

**Проверка своим кодом** (`d2_monash_clip.py`, лог `d2_out.log`): пересчитал V_old и MASE из `results/x7/preds.json`, guard r_clip vs shipped `x7_results.json::datasets.*.r_clip_mean` = 0.00e+00 на 6/6. Пересчёт r при floors a ∈ {0 (shipped), 0.5, 2.0} (c = clip(1−MASE, −a, 1)) и unclipped:

```
dataset            r_clip0  guard_dr               clip0 CI r_clip0.5   r_clip2  r_unclip frac_c=0 frac_c<-.5
tourism_monthly    -0.1015  0.00e+00 [-0.1246,-0.0771]   -0.1378   -0.1687   +0.1237    0.944      0.883
hospital           +0.3555  0.00e+00 [+0.2937,+0.4245]   +0.5026   +0.6553   +0.1986    0.802      0.698
fred_md            +0.4680  0.00e+00 [+0.3470,+0.5782]   +0.5502   +0.6532   +0.0830    0.839      0.810
nn5_daily          +0.1049  0.00e+00 [+0.0934,+0.1197]   +0.1806   +0.3356   +0.8232    0.932      0.828
cif_2016           +0.3047  0.00e+00 [+0.0811,+0.4995]   +0.3729   +0.5158   +0.0515    0.905      0.854
m3_monthly         -0.2105  0.00e+00 [-0.2739,-0.1489]   -0.2505   -0.0454   +0.1938    0.769      0.611
```

Факты:
1. **W3S-03 (P2).** Знак r НЕ зависит от значения floor: при a = 0, 0.5, 2.0 знаки совпадают на 6/6 датасетах (2 negative: tourism, m3; 4 positive). Снятие clip (unclip) меняет знак ровно на тех же 2/6 (tourism −0.1015 → +0.1237; m3 −0.2105 → +0.1938). Т.е. «инверсия — артефакт конкретного порога 0» — **refuted**: артефакт (если называть его так) — самого наличия floor, а не его калибровки. При этом ослабление floor усиливает отрицательность tourism (−0.1015 → −0.1687 при a=2), но m3 размывает (−0.2105 → −0.0454): величина эффекта threshold-sensitive, знак — нет.
2. Порог clip = 0 предрегистрирован (`protocols/x7_monash-protocol.md`, mtime Nov 18 16:01 до результата Nov 18 16:18; primary metric = clip, строка 11 «c_clip = clip(1 - MASE, 0, 1)»; decision rule H1 ≥4/6 negative — строки 52, 56). Post-hoc-подбора порога нет.
3. Вердикт INVERSION-NOT-REPLICATED устойчив к порогу: при любом из трёх floors negative остаётся 2/6 < 4/6. «Эффект просто scale-dependent» — это уже сказано в статье (`paper/P1-draft.md:215`: V1 |pred|<1e3 против median absmax 7350/9809 у двух inverted датасетов); мой пересчёт не добавляет нового механизма, но подтверждает, что смена порога clip не спасает инверсию и не создаёт её.
4. CI в таблице — series-cluster bootstrap (18 series/dataset, B=2000, seed 20261118), guard-совпадение point r бит-в-бит; floored shares 0.769–0.944 согласуются с заявленными 77–94% (`paper/P1-draft.md:9`).

**Steelman альтернативы.** «Порог 0 выбран потому, что accuracy ∈ [0,1] — это не tuning, а определение метрики» — верно, и это делает претензию «post-hoc порог» несостоятельной. «Знак мог бы перевернуться при a ≈ 0.1–0.3» — проверенные a=0.5 и a=2 монотонно уводят от нуля для 4 positive и для tourism; m3 при a=2 почти теряет отрицательность (−0.0454), т.е. единственная пограничная клетка — m3, и она раскрыта в статье как scale-conflict.

**Вердикт: stands** (с уточнением формулировки: инверсия создаётся наличием floor + scale-conflict верификатора, значение порога вторично). Что менять: ничего обязательного; опционально добавить в §3.6 sensitivity-таблицу floors (числа выше) какexperiment-free усиление против возражения «threshold artifact».

## §3 D5 — порог 1.2: предрегистрация и t-CI (P2/G0v3)

**Догма:** «tolerance GO (scoped)» при eq ≤ 1.2×sp; атака: порог post-hoc? 3/4 порогов внутри t-CI — что это значит?

**Предрегистрация (W3S-05, P2).** Порог 1.2 зафиксирован в `protocols/G0v3-protocol.md:34` («GO … joint_eq MASE ≤ 1.2 × specialist_C»), шапка :1-4: «Дата: 2026-11-16 … ПРЕДРЕГИСТРИРОВАН — пороги и arms зафиксированы до запуска». Таймлайн по mtime:
- `audits/F-wave-final-verdict.md` (основание «F1 §4»): Nov 16 09:24:13;
- протокол (evidence-копия и оригинал `~/lqm-prototype/results/G0v3-protocol.md`): Nov 16 13:03:35;
- результат `results/gates/g0v3.json` и `g0v3_run.log`: Nov 16 15:23:54.
Порядок «протокол → прогон» соблюдён (Δ ≈ 2ч20м). Ограничение доказательности: git-история evidence-репо схлопнута в один импорт-коммит `fda4674` (2026-11-18 01:01:07 +0500) — и протокол, и результат добавлены им одновременно, поэтому **криптографически** предрегистрация не подтверждается, только mtime-порядком и текстом. В `planning/*.md` порога 1.2 до Nov 16 не найдено (grep). Вердикт по подпункту «post-hoc?»: **stands с caveat** — прямых признаков подгонки нет; ретроспектива ниже показывает, что порог не подбирался под G0v3-результаты (G0v2 уже проходил бы его).

**t-CI своим кодом** (`d5_g0v3_tci.py`, лог `d5_out.log`; guard mean-of-ratios vs shipped g0v3.json — match=True на 9/9):

```
timeseries split0(SW): ratios [1.04, 1.0362, 1.0908] mean=1.0557 tCI=[0.9799,1.1314] GO@1.2=True 1.2inCI=False
timeseries split2(AR): ratios [1.1373, 1.1927, 1.1413] mean=1.1571 tCI=[1.0803,1.2339] GO@1.2=True 1.2inCI=True
irregular  split0(SW): ratios [1.1458, 1.0849, 1.0362] mean=1.0889 tCI=[0.9525,1.2254] GO@1.2=True 1.2inCI=True
irregular  split2(AR): ratios [1.16, 1.2102, 1.2063] mean=1.1922 tCI=[1.1229,1.2615] GO@1.2=True 1.2inCI=True
timeseries split1(NL): ratios [70.0768, 41.6712, 7.8313] mean=39.8598 tCI=[-37.5516,117.2711] GO@1.2=False
```

Совпадает с `paper/P2-draft-en.md:88` до 3-го знака (1.056/[0.980,1.131]; 1.157/[1.080,1.234]; 1.089/[0.952,1.225]; 1.192/[1.123,1.261]) — **пересчёт подтверждает 3/4 threshold-inside-CI**.

**Threshold sensitivity (W3S-04, P1) — новый факт, в статье отсутствует:**

```
thr=1.10: GO 2/4; thr inside tCI: 3/4
thr=1.15: GO 2/4; thr inside tCI: 3/4
thr=1.20: GO 4/4; thr inside tCI: 3/4
thr=1.25: GO 4/4; thr inside tCI: 1/4
thr=1.30: GO 4/4; thr inside tCI: 0/4
```

GO-вердикт knife-edge: обе AR-клетки проходят только благодаря зазору между 1.15 и 1.20 (ts AR mean 1.1571, irr AR mean 1.1922 — последний в 0.008 от порога). При предрегистрационном 1.15 «GO (scoped)» на AR не было бы вовсе. Это не обвинение в подгонке (порог зафиксирован до прогона), но **мощность вердикта нулевая вблизи границы**: 3 seed-отношения, t(2), и решение «transfer сопоставим» определяется третьим знаком после запятой. Статья раскрывает inside-CI (P2:88, :165), но не раскрывает, что вердикт переворачивается при сдвиге порога на 0.05. Severity P1 (load-bearing вердикт GO).

**Хрупкость t-CI (W3S-06, P2).** n=3, df=2: NL-клетки дают t-CI, включающие отрицательные значения (ts NL [−37.6, 117.3]) — нормальная аппроксимация для ratio с разбросом 70.1/41.7/7.8 неадекватна; для GO-клетки irr AR интервал [1.123, 1.261] опирается на 3 почти одинаковых отношения (1.160/1.210/1.206), т.е. узость CI здесь — следствие малой seed-вариации, не большого n. Mean-of-ratios vs ratio-of-means — разные estimand (W2 уже ловил editorial на этом, арбитраж :16); мой пересчёт использует mean-of-ratios как в P2:88.

**Ретроспектива G0v2 (подтверждение disclosed criterion-change):**

```
ts SW: mean=1.0705 GO@1.2=True;  ts AR: mean=1.1529 GO@1.2=True
irr SW: mean=1.0752 GO@1.2=True; irr AR: mean=1.1881 GO@1.2=True
```

Сырые G0v2 (Nov 15 17:33–19:38, до протокола G0v3) уже проходили 1.2 на 4/4 — согласуется с `paper/P2-draft-en.md:156` («1.03–1.21 … would have been passed already in G0v2»). Т.е. смена NO-GO→GO — точно смена критерия (z-test → tolerance), как и заявлено; порог 1.2 не «спасает» фиксы артефактов.

**Steelman альтернативы.** (а) «1.2 — стандартный tolerance-зазор 20%, выбор не произволен» — да, но тогда и 1.15 equally standard; knife-edge остаётся фактом. (б) «Scoped GO уже максимально смягчён, inside-CI раскрыт» — раскрыт факт inside-CI, но не факт переворота вердикта при 1.15; читатель не может оценить хрупкость без sensitivity-таблицы.

**Вердикт: limited.** Что менять (experiment-free): добавить в P2 §3.6/§3.7 sensitivity-строку «GO 2/4 при thr=1.15 → 4/4 при 1.20» (числа выше); в abstract к «cutoff pass» добавить «verdict flips at threshold 1.15»; для NL-клеток заменить t-CI на descriptive range (t-интервал с отрицательной границей для отношения loss'ов бессмысленен). Вердикт GO (scoped) как предрегистрированный cutoff — не отзывать (он честно пройден по зафиксированному правилу), но интерпретацию «transfer works in the tolerance sense» (P2:92) ослабить до «passes a knife-edge cutoff».

## §4 P3/D4 — prior_share и greedy-разность

**Догма (D4):** «family-prior избыточность»: prior_share ≈ 0.86, greedy-разность ≈ +0.021 — «difference of selector means, not demonstrated instance-information value» (`paper/P3-icbinb-en.md:7,64`). Атака: не скрывает ли отношение корреляций реальную instance-информацию, и почему +0.021/+0.023 не протестированы?

**Пересчёт своим кодом** (`p3_prior_share.py`, лог `p3_out.log`): собственная пересборка features из `results/gates/g8_preds.json` + собственный torch-тренер verifier (архитектура сверена чтением `src/g8_verifiers.py:60-137`, не импортирована); family-prior = mean train-профиль correctness по (family,tool); greedy = argmax по eval-кандидатам. Guards против `audits/x3_scripts/x3_family_prior.json`: Vprior-каналы |Δ| ≤ 2.05e-08 (fp) и 0.00e+00 (rwVp); trained-V каналы |Δ| до 1.67e-03 (см. W3S-08).

```
seed0: r_within V=0.918999 Vp=0.796249 share=0.8664 | greedy V=0.458644 Vp=0.443549 diff=+0.015095
seed1: r_within V=0.929888 Vp=0.812736 share=0.8740 | greedy V=0.480092 Vp=0.462590 diff=+0.017502
seed2: r_within V=0.934888 Vp=0.797873 share=0.8534 | greedy V=0.464549 Vp=0.435305 diff=+0.029244

AGG: r_within_V=0.927925  r_within_Vprior=0.802286  prior_share=0.864629
     greedy_V=0.467762  greedy_Vprior=0.447148  greedy_diff=+0.020614
     trained_policy_corr_shipped=0.445216  greedyV_minus_policy=+0.022546
     greedyV_minus_policy per-seed: [0.015190, 0.017523, 0.034924]
     greedyV_minus_policy t-CI (df=2): [-0.004241, +0.049332]
     greedy_diff t-CI (df=2): [+0.001807, +0.039420]
```

Факты:
1. **prior_share подтверждён**: 0.8646 vs заявленные ≈0.86 (0.802/0.928) — совпадение с `x3_family_prior.json::aggregate` (0.802286/0.927978) до 5e-05. Это действительно **отношение корреляций**, не explained variance (статья это раскрывает, P3:64). Скрытой instance-информации в within-task r не обнаружено: r_resid_feats_only ≈ 0.898 (shipped) — instance-отклонения предсказуемы, но их вклад в *routing utility* отдельный вопрос (см. п.2). Догма «избыточность» как описание корреляционного канала — **stands**.
2. **W3S-07 (P1).** Greedy-разность +0.021 (V−Vprior) подтверждена (+0.020614) и её t-CI [+0.0018, +0.0394] едва исключает 0. Но load-bearing сравнение в статье — «greedy V exceeds the trained policy by ≈ +0.023» (P3:7,64): мой пересчёт +0.022546, per-seed [0.0152, 0.0175, 0.0349], **seed-level t-CI (df=2) = [−0.0042, +0.0493] включает 0**. Т.е. утверждение «greedy лучше trained policy» статистически не отделено от нуля при unit=seed — именно то, что догма D4 требует («почему не протестирована как гипотеза»). Статья честно называет это «difference of selector means, not demonstrated instance-information value», но **нигде не печатает интервал, показывающий, что и сам selector-mean difference не значим на seed-level**. Ответ на вопрос догмы: +0.021 не протестирована потому, что это post-hoc diagnostic без предрегистрации; мой t-CI показывает, что тест был бы неинформативен (n=3, мощность мала) — это усиливает, а не опровергает P3-INCONCLUSIVE.
3. **W3S-08 (P2).** Недетерминизм повторного обучения: мой независимый тренер даёт greedy_V 0.458644/0.480092/0.464549 против shipped 0.458642/0.481762/0.464654 (`x3_family_prior.json:6,18`) — |Δ| до 1.67e-03 на seed1 при identical seed. Это float-недетерминизм обучения MLP (порядок редукций), не ошибка данных; Vprior-каналы детерминированы (|Δ| ≤ 2e-08). Практический вывод: greedy-разности порядка 0.02 имеют «тренерский шум» ~0.002 (≈8% эффекта) — ещё один довод против интерпретации +0.021 как точной величины. В статье этот источник шума не раскрыт (раскрыт только tie-aware 0.577 vs strict 0.571).
4. Числа статьи «greedy V reaches 0.4684» (P3:64) vs мой agg 0.467762 и shipped agg 0.468353: расхождение 0.0006 — в пределах тренерского шума п.3; «+0.023» и «+0.021» округления подтверждены (+0.0225/+0.0206).

**Steelman альтернативы.** (а) «+0.021 — не гипотеза, а descriptive decomposition, тест не нужен» — принято статьёй явно; тогда W3S-07 — требование добавить CI как descriptive, severity P1→P2 на усмотрение арбитра; я оставляю P1, потому что abstract несёт «exceeds … by ≈ +0.023» без оговорки о незначимости. (б) «prior_share скрывает instance-информацию» — нет: 0.86 — ratio корреляций, residual-каналы (r_instance_deviation 0.769 shipped) показывают, что instance-сигнал существует, но не конвертируется; догма D4 в этой части stands.

**Вердикт: limited** (описание избыточности stands; количественная уверенность в +0.023 — нет). Что менять (experiment-free): в P3 §4.3/abstract добавить seed-level t-CI для greedy−policy [−0.004, +0.049] (n=3) и оговорку «not separated from zero at seed level»; раскрыть тренерский недетерминизм ~0.002 как источник шума greedy-разностей.

## Финальная таблица догма → вердикт

| Догма | Формулировка | Вердикт | Severity max | Ключевое доказательство (напечатано) |
|---|---|---|---|---|
| D2 | clipped metric создаёт инверсию; не артефакт ли порога clip? | **stands** | P2 | знак 6/6 стабилен при floors {0, −0.5, −2}; unclip flip 2/6; guard dr=0 (`d2_out.log`) |
| D3 | mean of per-seed CI bounds — корректный estimand? | **limited** | P2 | A=[−0.432,−0.188] не CI; B=[−0.362,−0.250]; seed t-CI=[−0.400,−0.213] (D1); знак устойчив (`d3_out.log`) |
| D5 | tolerance GO (scoped), порог 1.2 не post-hoc? | **limited** | P1 | предрегистрация по mtime подтверждена; GO 2/4@1.15 → 4/4@1.20; t-CI 3/4 inside подтверждён (`d5_out.log`) |
| D4/P3 | family-prior избыточность, +0.021 не instance-value | **limited** | P1 | prior_share 0.8646 подтверждён; greedy−policy t-CI [−0.004,+0.049] включает 0 (`p3_out.log`) |

Ни одна догма не **refuted** целиком: D2 выдержала прямую атаку порогом; D3/D5/D4 требуют не отзыва вердиктов, а раскрытия хрупкости (все правки experiment-free, из напечатанных чисел).

## Артефакты

- Скрипты: `audits/w3_scripts/stat/{d3_p1_ci,d2_monash_clip,d5_g0v3_tci,p3_prior_share}.py` (+ probes `probe_structures.py`, `probe2.py`).
- Логи реального выполнения: `audits/w3_scripts/stat/{d3,d2,d5,p3}_out.log`; JSON: `*_out.json`.
- Интерпретатор: `/Users/sergeiklishin/lqm-prototype/.venv/bin/python` (numpy/scipy/torch).
- Запрещённые пути не изменялись; чужие отчёты не тронуты.