# W2 — Аудит статистической графики P1 (forest / CI / arms)

**Роль:** statistical-graphics expert (forest plots, CI visualization, uncertainty honesty).
**Дата:** 2026-11-28. **Версия драфта:** v0.4.6.
**Scope:** `paper/figures/fig1_D1_forest.svg`, `fig1_D2_forest.svg`, `fig2_D1_pertools.svg`, `fig2_D2_pertools.svg`, `fig3_D1_arms.svg`, `fig3_D2_arms.svg`, `fig4_X7_forest.svg`; генераторы `paper/make_figures.py`, `paper/make_figures_x.py`; LaTeX-флоаты `paper/latex/p1/p1_body.tex`, `paper/latex/build_latex.py`.
**Ground truth:** `results/p1/replication.json`, `results/x7/x7_results.json` (значения прочитаны напрямую из JSON; геометрия SVG инвертирована через линейную шкалу каждого генератора и сверена с JSON до 1e-9). Визуальная проверка — по PNG-рендерам (`~/.hermes/cache/scratch/figpng/`).

**Метод.** Для каждого SVG извлечены все `<text>`, `<line>` (whiskers), `<circle>`, `<rect>`, `<polygon>`; координаты пересчитаны обратно в значения r по формуле шкалы генератора (`X(v) = x0 + (v-lo)/(hi-lo)*(x1-x0)`) и сравнены с JSON; текстовые метки сверены с форматом `{:+.3f}`. Проверено: fig1 — 12 строк (5 seeds + mean, ×2 домена), fig2 — 11 баров, fig3 — 10 arms, fig4 — 6 datasets × (r, CI lo/hi, unclip, V_learn) = 30 значений + 6 Holm-флагов.

---

## 0. Сводка

| Класс | Итог |
|---|---|
| Числовая точность fig1/fig2/fig3 | **PASS** — все геометрии и метки совпадают с JSON (max |Δ| < 1e-9; метки = корректное округление до 3 знаков) |
| Числовая точность fig4 | **3 значения молча обрезаны (clamp) границей оси** — см. W2-01 |
| Estimand honesty (mean-of-bounds vs CI) | **FAIL в самих фигурах** — раскрытие есть только в тексте Table 1/4, фигуры заявляют «95% bootstrap CI» — см. W2-02/03 |
| Withdrawn arms | **PASS** (purple + `[WITHDRAWN]`, `[diagnostic]`), но без легенды — W2-08 |
| Holm markers | **PASS directional** — `*` только у tourism_monthly и m3_monthly (оба r<0, holm p=0.0), footnote раскрывает one-sided r<0 |
| Zero reference | Везде присутствует; в fig4 не подписан тик «0» — W2-07 |
| Axis honesty | fig1/2/3 — 0 внутри диапазона, все CI помещаются; fig4 — диапазон обрезает 3 значения без маркеров усечения — W2-01 |

**P0: нет** (ни одно число не сфабриковано; все point estimates и текстовые метки верны). **P1: 4** (W2-01…W2-04). **P2: 6** (W2-05…W2-10).

---

## 1. Per-figure числовая сверка

### Fig1 (D1/D2 forest, per-seed V_old_real)

Все 6 строк каждого домена: геометрия whisker = `per_seed[sk].V_old_real.ci95_task_bootstrap`, круг = `r`, метка = `{r:+.3f}` — **совпадение точное**. Примеры (D1): seed0 r=−0.193523 CI [−0.328985, −0.063196] → метка −0.194 ✓; seed4 r=−0.390770 CI [−0.499432, −0.283111] → −0.391 ✓. D2 seed3 r=−0.467456 CI [−0.546281, −0.386024] — помещается в ось [−0.6, 0.3] ✓.

Строка `mean`: геометрия = `aggregate.V_old_real.mean_r` и **[ci_lo_mean, ci_hi_mean]** (D1: −0.306175, [−0.432348, −0.188380]; D2: −0.361795, [−0.445231, −0.275470]) — числа верны, но это **средние границы per-seed bootstrap, а не CI среднего** (см. W2-03). Визуально строка выделена только bold + stroke-width 3 + r=5 — как «summary CI», без смены стиля.

Zero line: есть, подписан «r = 0» ✓. Тики −0.6…0.2, 0 внутри диапазона ✓. Все 10 per-seed CI действительно исключают 0 (соответствует Table 2) ✓.

### Fig2 (per-tool bars) — справочно

D1: arima −0.426532, ridge −0.392938, knn −0.339937, gp −0.060159, ode_solver −0.055122; D2: ode_solver −0.444181, ridge −0.425677, knn −0.322607, arima −0.247040, gp −0.030570, lv_solver +0.071061. Геометрия = среднее по 5 seeds из `per_seed.*.per_tool` — **все точно** ✓. Сортировка по возрастанию r, zero line есть. Бары без uncertainty — допустимо для описательной панели, но см. W2-09.

### Fig3 (arms)

D1 (4 arms) и D2 (6 arms): круг = `mean_r`, whisker = **[ci_lo_mean, ci_hi_mean]**, метка = `{mean_r:+.3f}` — **все 10 строк совпадают точно**. D2: V_old_real −0.361795 [−0.445231, −0.275470]; V_ref +0.319231 [+0.265840, +0.398215]; V_boot +0.098020 [+0.070754, +0.123995]; V_learn +0.943316 [+0.926120, +0.957922]; V_phys +0.187642 [+0.146774, +0.266855] (purple #8e44ad, label «V_phys [WITHDRAWN]») ✓; V_phys_I −0.007360 [−0.088663, +0.076068] (label «[diagnostic]», whisker пересекает 0 — честно видно) ✓.

**Проблема — заголовок:** «D1/D2: all verifier arms (mean r, **95% bootstrap CI**)» — whiskers НЕ являются 95% CI для mean r (W2-02). Цвет = знак point estimate: V_ref D1 (+0.004, CI пересекает 0) зелёный, V_phys_I (−0.007, CI пересекает 0) красный — знак нуля читается как «положительный/отрицательный эффект» (W2-05). Легенды/footnote нет вообще.

### Fig4 (X7 forest)

Point estimates и метки — все 6 верны: tourism −0.101485 (−0.101 *), hospital +0.355482 (+0.355), fred_md +0.467980 (+0.468), nn5 +0.104937 (+0.105), cif +0.304718 (+0.305), m3 −0.210505 (−0.211 *). Holm: `*` ровно у двух строк с `holm_significant_inversion=true` (tourism, m3; holm p=0.0, raw boot p=0.0, оба r<0) — **направление корректно**, footnote «* Holm-significant inversion (one-sided r<0)» соответствует `src/x7_metrics.py:369-419` (H0: r≥0, H1: r<0) ✓.

**Расхождения (clamp, `make_figures_x.py:46` — `max(lo, min(hi, v))`, ось [−0.35, 0.55]):**

| Элемент | JSON | Отрисовано | Δ |
|---|---|---|---|
| fred_md `ci_clip_pooled_across_seeds[1]` | **+0.580855** | +0.550000 (правый край оси) | −0.030855 |
| fred_md `r_V_learn_mean` (purple triangle) | **+0.590647** | +0.550000 | −0.040647 |
| nn5_daily `r_unclip_mean` (blue square) | **+0.823158** | +0.550000 | −0.273158 |

Текстовые метки при этом печатают истинные значения (+0.591, +0.823), т.е. маркер и его подпись противоречат друг другу; визуальный маркер усечения (стрелка/обрыв) отсутствует. Остальные 27 значений fig4 — точное совпадение, включая CI tourism [−0.124635, −0.077055], m3 [−0.273862, −0.148927], cif [+0.081060, +0.496127] ✓.

---

## 2. Findings (severity / file:line / exact fix)

### W2-01 · P1 · Молчаливый clamp значений границей оси в fig4
`paper/make_figures_x.py:46` (`def X4(v): ... max(lo, min(hi, v))`), проявления в `paper/figures/fig4_X7_forest.svg:1` (fred_md whisker x2=600.0 вместо 614.7; fred_md V_learn polygon apex x=600; nn5 unclip rect x=596).
**Эффект:** правый конец CI fred_md визуально = 0.55 вместо 0.581 (CI выглядит уже и «увереннее»); unclip nn5 (+0.823) рисуется на 0.55 — при визуальном сравнении маркеров nn5 unclip кажется ≈ V_learn fred_md, хотя больше на 0.23. Это прямое искажение uncertainty-кодирования в headline-фигуре внешней репликации.
**Fix (точный):** расширить ось до `lo, hi = -0.35, 0.9` (покрывает max = 0.8232) и обновить `xaxis(s, X4, H, -0.3, 0.9, 0.2)`; либо, если диапазон сохраняется, рисовать out-of-range маркеры как открытую стрелку на границе (`▶`) с подписью истинного значения и добавить footnote «▶ value beyond axis range». Clamp без маркера удалить в любом случае. После фикса перегенерировать SVG+PDF (`make p1_figures`).

### W2-02 · P1 · Fig3 заявляет «95% bootstrap CI», но рисует mean-of-bounds
`paper/make_figures.py:82` (title `f"{dom}: all verifier arms (mean r, 95% bootstrap CI)"`), данные :88 (`ci_lo_mean/ci_hi_mean`).
**Эффект:** усреднение endpoint pairs по 5 seeds — не CI для seed-mean r (не сужается как 1/√5, не имеет заявленного покрытия). Estimand note v0.4.5 есть в caption Table 4 (`paper/P1-draft.md:139`), но сама фигура, которую читатель видит отдельно от таблицы, утверждает обратное. disclosed-in-text ≠ encoded-in-figure.
**Fix:** title → `"{dom}: verifier arms — mean r; whiskers = mean of per-seed 95% bootstrap bounds (not a CI for the mean)"`; дополнительно footnote «dependence-correct pooled cluster CIs: §3.1». Стиль whisker для mean-of-bounds сделать отличным от настоящего CI (например, dashed line + открытые засечки), чтобы тип интервала кодировался и графически, не только текстом.

### W2-03 · P1 · Fig1: строка `mean` смешивает два разных estimand в одном forest без визуального различия
`paper/make_figures.py:25` (`rows.append(("mean", {... [agg["ci_lo_mean"], agg["ci_hi_mean"]]}))`), :41-45 (отличие только bold/толщина).
**Эффект:** 5 строк — настоящие per-seed task-bootstrap CI; 6-я — средние границы, отрисованные тем же стилем (сплошной whisker + круг), что читается как pooled summary CI. Классическая forest-конвенция (summary diamond) здесь неявно нарушена: интервал выглядит как CI среднего, но им не является.
**Fix:** (а) переименовать строку `mean` → `mean (avg bounds)`; (б) рисовать её ромбом с dashed-контуром либо заменить на dependence-correct pooled cluster CI из §3.1 (D1: r=−0.307, [−0.362, −0.250]; D2: r=−0.361, [−0.400, −0.323]) с явной подписью «pooled asset/task-cluster CI»; (в) в обоих случаях добавить footnote с estimand. Вариант (б) предпочтительнее: он даёт читателю валидный summary-интервал вместо невалидного.

### W2-04 · P1 · Fig4: pooled CI без оговорки о pseudo-replication; LaTeX-каптионы — заглушки
`paper/make_figures_x.py:47,52,65` (title «pooled, 5 seeds», whisker = `ci_clip_pooled_across_seeds`, footnote только про Holm/цвет); `paper/latex/p1/p1_body.tex:500,507,514,521` и `paper/latex/build_latex.py:24-28` (каптионы «D1 per-seed forest (prices)», «D2 verifier arms», «X7 Monash forest» — без estimand/Holm/withdrawn-раскрытий).
**Эффект:** (а) whiskers fig4 — series-cluster bootstrap по seed-pooled windows; для 4/6 датасетов `r_clip_seeds` идентичны (seed duplication ×5), и §3.1 (v0.4.3, `P1-draft.md:101`) прямо признаёт inflation таких p/CI; фигура подаёт их как headline CI без оговорки. (б) В submission PDF все раскрытия v0.4.5/0.4.6 живут только в табличных.captionах; фигурные каптионы не несут ни estimand note, ни Holm direction, ни WITHDRAWN — читатель PDF видит «D2 verifier arms» и title «95% bootstrap CI» (W2-02).
**Fix:** (а) footnote fig4 дополнить: «CI = series-cluster bootstrap on seed-pooled windows (seed duplication inflates precision; series-level robust reanalysis in §3.6)»; (б) в `build_latex.py:24-28` заменить каптионы на полные, например fig3_D2: «D2 verifier arms. Points: mean r over 5 seeds; whiskers: means of per-seed 95% task-bootstrap bounds (average bounds, not a CI for the mean; Table 4). Purple V_phys: legacy arm, claim WITHDRAWN (§3.3); V_phys_I: diagnostic only.»; fig4: «X7 Monash forest. Whiskers: series-cluster 95% CI on seed-pooled windows. * Holm-significant inversion (one-sided r<0, 6 tests); absence of * is not evidence of positive association. p=1.000 ⇒ no evidence against the inversion null.»

### W2-05 · P2 · Цвет кодирует знак point estimate, а не значимость/направление эффекта
`paper/make_figures.py:40,89` (`col = "#c0392b" if r_ < 0 else "#27ae60"`).
**Эффект:** V_ref D1 (+0.004, CI [−0.132, +0.092]) — зелёный «положительный»; V_phys_I (−0.007, CI пересекает 0) — красный «инвертированный». Оба — null-результаты; красный у V_phys_I визуально подрывает честно показанный нулевой whisker.
**Fix:** если CI (или mean-of-bounds интервал) содержит 0 — нейтральный серый `#7f8c8d`; красный/зелёный только когда интервал целиком по одну сторону от 0. Плюс легенда «red: interval < 0; green: interval > 0; gray: interval includes 0».

### W2-06 · P2 · Fig4: отсутствие «0» на оси и отсутствие маркера для «positive but not Holm-tested»
`paper/make_figures_x.py:33-39,48` (`xaxis(..., -0.3, 0.5, 0.2)` — тики −0.30, −0.10, 0.10, 0.30, 0.50; zero line есть, но не подписан).
**Эффект:** нулевая линия читается только интерполяцией между −0.10 и 0.10; зелёные строки без `*` не различают «positive, CI excludes 0» (hospital, fred_md, nn5) и «positive, not significant at series level» (cif_2016, p=0.146 по §3.1) — хотя Holm-тест направлен только на инверсию и отсутствие `*` про положительную связь ничего не говорит.
**Fix:** добавить тик `0.00` (и подпись «r = 0» у линии, как в fig1); в footnote добавить «no * ≠ tested positive; Holm tests inversion direction only». Опционально: вторая метка (например, †) для строк, где series-level CI исключает 0 в положительную сторону, с раскрытием источника.

### W2-07 · P2 · Нет легенды цветов/маркеров в fig3 и fig4
`paper/make_figures.py:76-103` (fig3 без legend/footnote), `paper/make_figures_x.py:58-65` (fig4: purple triangle = V_learn, blue square = unclip объясняются только inline-подписями; purple в fig3 = WITHDRAWN, а в fig4 = V_learn — **один цвет, два смысла между фигурами**).
**Fix:** единая легенда: fig3 — «purple = withdrawn legacy arm; gray = interval includes 0»; fig4 — сменить цвет V_learn с `#8e44ad` на отличный (например, `#d35400`), чтобы purple последовательно означал «withdrawn/diagnostic» во всех фигурах; добавить строку легенды для square/triangle.

### W2-08 · P2 · Withdrawn arm помечен, но только текстовым тегом
`paper/make_figures.py:91-95`.
Сейчас: purple + «[WITHDRAWN]» — приемлемо и соответствует Table 4. Усиление (дешёвое): рисовать whisker withdrawn-arm пунктиром и/или полупрозрачным (`opacity 0.5`), чтобы статус читался и без чтения подписи (и в ч/б печати, где purple→серый неотличим от других). V_phys_I оставить сплошным, но с тегом [diagnostic] (уже есть).

### W2-09 · P2 · Whisker style / effect-size labels / ordering
- **Засечки (caps):** все whiskers — голые линии без торцевых засечек (`make_figures.py:44,97`; `make_figures_x.py:56`). Добавить вертикальные caps 6–8 px на концах — стандарт forest-конвенции, улучшает считывание границ, особенно у коротких CI (nn5, V_learn D2).
- **Подписи интервалов:** справа печатается только point estimate. Для строк `mean` (fig1) и всех arms (fig3) добавить второй столбец `[lo, hi]` (3 знака) — сейчас границы можно узнать только из Table 1/4; для fig4 достаточно оставить как есть (6 строк × 3 метки уже плотно).
- **Порядок строк:** fig1 seeds 0–4 + mean внизу — правильно (хронология + summary). fig3 — фиксированный порядок arms одинаков в D1/D2 — правильно для кросс-доменного сравнения, не менять. fig4 — порядок протокола; два `*`-датасета разнесены (строки 1 и 6). Рекомендация: сортировать по r (m3, tourism, nn5, cif, hospital, fred_md) — инвертированные датасеты группируются слева/сверху, паттерн «inversion does not travel» читается сразу; при сортировке сохранить подписи Holm.
- **Fig2:** бары без uncertainty — добавить хотя бы range (min–max по 5 seeds) тонкой линией поверх бара, либо footnote «bars = mean over 5 seeds; per-seed spread not shown» (сейчас нет ни того, ни другого; `make_figures.py:52-74`).

### W2-10 · P2 · Ось: linear vs log; диапазоны; пропущенные флоаты в LaTeX
- **Linear обоснован:** r — ограниченный effect size [−1, 1], все фигуры используют линейную шкалу, log не нужен и не должен предлагаться; симметричность вокруг 0 не обязательна, но 0 обязан быть внутри диапазона — выполнен во всех фигурах ✓. Диапазоны fig1 [−0.6, 0.3], fig2 [−0.5, 0.15], fig3 [−0.5, 1.0] покрывают все данные без обрезки ✓ (проверено геометрически). Единственный дефект диапазона — fig4 (W2-01).
- **Пропущенные флоаты:** `paper/latex/p1/p1_body.tex:496-544` включает fig1_D1, fig1_D2, fig3_D2, fig4–fig7, но **не fig2_D1/D2 и fig3_D1**, на которые ссылается текст (`P1-draft.md:109` «Figure 2», :149 «Figure 3, fig3_D1_arms.svg`). В собранном PDF нумерация фигур не совпадает с номерами в тексте/табличных captionах («Figure 3» в PDF = fig4_X7 и т.д.). Fix: добавить недостающие флоаты в `build_latex.py:24-28` (полный список из 10 SVG) и перегенерировать body; сверить \ref-нумерацию.

---

## 3. Что проверено и подтверждено честным (без замечаний)

1. **Все числа fig1/fig2/fig3 = JSON bit-level** (геометрия после инверсии шкалы совпадает до 1e-9; метки — корректное округление). Никаких hardcoded значений в генераторах нет.
2. **Holm direction в fig4 корректен:** `*` ⇔ `holm_significant_inversion=true` ⇔ (adj p<0.05 ∧ r<0); tourism/m3 — единственные; footnote раскрывает one-sided r<0; зелёный цвет определён как знак, не значимость (явно в footnote).
3. **Withdrawn V_phys:** purple + [WITHDRAWN] в fig3_D2, значения legacy сохранены без переписывания (guard max|Δr|=0 подтверждён в §3.3); V_phys_I помечен [diagnostic], его whisker честно пересекает 0.
4. **Zero line присутствует во всех 7 фигурах**; ни одна ось не «зумит» так, чтобы скрыть пересечение CI с 0 (fig1 D2 seed3 CI lo −0.546 > −0.6; V_phys_I интервал полностью видим).
5. **Per-seed CI в fig1 — настоящие task-bootstrap CI** (не mean-of-bounds) и все исключают 0, как заявлено в Table 2.
6. SVG актуальны относительно JSON (mtime SVG 2026-11-20 13:54 ≥ replication.json 13:54 того же дня; x7_results.json от 2026-11-18).

## 4. Приоритетный план фикса

1. **W2-01** (clamp fig4) — единственное фактическое искажение геометрии; правка 2 строк в `make_figures_x.py` + регенерация.
2. **W2-02 + W2-03** (estimand в title/стиле fig3 и mean-строки fig1) — правка `make_figures.py:25,41-45,82` + регенерация.
3. **W2-04** (footnote pseudo-replication + полные каптионы в `build_latex.py`) — без этого PDF-версия не несёт раскрытий v0.4.5/0.4.6 на фигурах.
4. W2-05…W2-10 — косметика/конвенции, одним проходом при следующей регенерации.

*Отчёт создан: `review/W2-stat-viz.md`. Файлы репозитория, кроме этого отчёта, не изменялись.*
