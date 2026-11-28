# W2 — Аудит научной визуализации P1 (10 фигур) + план редизайна и новые фигуры для P2/P3

Ребёнок: `w2-visual` (научная визуализация / information design), волна W2, 2026-11-28.
Объём: все 10 SVG `paper/figures/*.svg` просмотрены визуально (PNG-рендеры `~/.hermes/cache/scratch/figpng/`), генераторы `paper/make_figures.py` и `paper/make_figures_x.py` прочитаны построчно, числа сверены с shipped JSON (`results/p1/replication.json`, `results/x7/x7_results.json`, `results/x8/x8_results.json`, `results/x2_ts/x2_ts_sensitivity.json`, `results/gates/g0v3.json`, `results/p2/p2_tabular.json`, `results/p2a/p2a_results.json`, `results/p3/p3_results.json`, `audits/x3_scripts/x3_probes.json`). Файлы репозитория не менялись, кроме этого отчёта.

Severity: **P0** — фигура искажает данные или нечитаема в печати (блокирует подачу); **P1** — существенный дефект честности/доступности/консистентности; **P2** — полировка.

Метод проверки цвета: luminance по sRGB (luma 0.299R+0.587G+0.114B для grayscale-принта) и симуляция deuteranopia (линейный RGB, матрица Vienot 1999). Печатный масштаб посчитан по фактической вёрстке: `paper/latex/build_latex.py:151` вставляет фигуры как `\includegraphics[width=0.9\linewidth]`, TMLR text width ≈ 6.5 in = 468 pt → эффективная ширина 421 pt.

---

## 1. Сквозные (системные) находки

### S-1 [P0] Все фигуры: шрифты ниже печатного минимума
Файлы: все 10 SVG; генераторы `make_figures.py:19,36,43,46` и `make_figures_x.py:25,37,55-63,79-86,101-103,118-144`.
SVG используют px-кегли 15 (title) / 12 (row labels) / 11 (values) / 10 (ticks) / 9 (аннотации Fig4–7). При фактическом масштабе вставки 0.9×468 pt:

| SVG width | scale | title 15px | labels 12px | values 11px | ticks 10px | annot 9px |
|---|---|---|---|---|---|---|
| 680 (fig1) | 0.619 | 9.3 pt | 7.4 pt | 6.8 pt | 6.2 pt | 5.6 pt |
| 640 (fig2/3) | 0.658 | 9.9 pt | 7.9 pt | 7.2 pt | 6.6 pt | 5.9 pt |
| 760 (fig4–7) | 0.554 | 8.3 pt | 6.7 pt | 6.1 pt | 5.5 pt | **5.0 pt** |

Минимум для журнальной печати — 7 pt, целевой 8–9 pt (body TMLR ≈ 10 pt). Аннотации Fig4–7 печатаются кеглем 5 pt — нечитаемо.
**Fix:** перейти на рендер в натуральных pt: figsize=(6.5, H) in, `includegraphics[width=\linewidth]` (убрать 0.9), кегли по спеке §5 (ticks/labels 8 pt, values 8 pt, panel labels 9 pt bold). Это устраняет весь класс проблем масштабирования сразу.

### S-2 [P0] Палитра red/green по знаку: colorblind-небезопасна и семантически вводит в заблуждение (misleading)
Файлы: `make_figures.py:40,66,89` (`#c0392b` negative / `#27ae60` positive), `make_figures_x.py:54`.
- Симуляция deuteranopia: `#c0392b` → `#76761f`, `#27ae60` → `#969663` — оба оливковые, различие только по lightness (Δluma 36/255). Красный/зелёный — худшая пара для дейтеран/протан-читателей (~8% мужчин).
- Семантика хуже доступности: цвет кодирует **знак точечной оценки, а не значимость**. `fig3_D1_arms`: V_ref +0.004 с CI [−0.132, +0.092] (пересекает 0) окрашен тем же «уверенным» зелёным, что V_learn +0.589. Читатель трактует зелёный как «положительный эффект есть». Это P0-честность, не только палитра.
**Fix:** знак уже избыточно закодирован положением относительно нулевой линии — цвет знака убрать вовсе. Все primary-маркеры одним цветом `#0072B2` (Okabe–Ito blue); категории/серии различать палитрой Okabe–Ito + формой маркера (спека §5). Значимость (Holm) кодировать формой/заливкой маркера, не оттенком.

### S-3 [P1] Grayscale-коллизии палитры
Замеры luma (0–255): red `#c0392b`=96, purple `#8e44ad`=102, blue `#2980b9`=108, teal `#16a085`=116, green `#27ae60`=125, gray `#7f8c8d`=136, orange `#e67e22`=147, navy `#2c3e50`=59.
- Fig4: primary red (96) vs V_learn purple (102) — Δ6, в grayscale неразличимы; unclip blue (108) рядом.
- Fig3_D2: WITHDRAWN purple (102) vs negative red (96) — Δ6.
- Fig6: s=1.0 red (96) vs s=0.01 teal (116) — Δ20, на грани; s=100 navy (59) различим.
- Fig7: raw gray (136) vs RevIN blue (108) — Δ28 приемлемо, но без штриховки хрупко.
**Fix:** каждая серия получает избыточный (redundant) код: форма маркера (circle/square/triangle/diamond) + линия (solid/dashed/dotted) + при барах — hatch (`''`,`'///'`,`'...'`). Палитра Okabe–Ito сама по себе grayscale-разнесена лучше (blue 87, vermillion 119, green 106, orange 162, sky 158), но пары green/vermillion (Δ13) всё равно требуют формы. Правило: любые две серии, различаемые только цветом, должны иметь Δluma ≥ 40 ИЛИ не-цветовой код.

### S-4 [P1] CI без засечек (caps), «mean»-интервал не объяснён, estimand в title неверен
Файлы: `make_figures.py:44,97` (CI — голая линия без end caps), `make_figures.py:82` title «95% bootstrap CI».
- По §3.1/Table 4 драфта агрегатные «CI» — это **means of per-seed bootstrap endpoint pairs**, не единый CI для seed-mean. Title «95% bootstrap CI» на fig3 вводит в заблуждение; на fig1 жирная строка «mean» визуально неотличима по типу интервала от per-seed CI.
- Без caps концы интервала читаются хуже, особенно тонкие CI (V_boot D2 [+0.071,+0.124]).
**Fix:** caps высотой 4 pt на обоих концах каждого интервала; агрегатную строку рисовать другим маркером (diamond) и другим типом линии (thicker + отдельная легенда-строка «mean of per-seed 95% task-bootstrap bounds — not a pooled CI»); в caption каждой forest-фигуры фиксировать estimand (шаблоны §6). Для зависимости-корректного pooled cluster CI — отдельная строка/маркер, если добавляется.

### S-5 [P1] Нет легенд; смысл цвета/форм нигде не определён на фигуре
Файлы: fig1–3, fig5–7 (legend отсутствует полностью); fig4 — только сноска про red/green, формы square/triangle не объяснены.
**Fix:** легенда внутри осей (frameon=False, fontsize 8 pt) для всех много-серийных фигур; для одно-серийных — подпись оси x «Pearson r (verifier vs clipped correctness)». Самодостаточность caption — §6.

### S-6 [P1] Коллизия аннотации «r = 0» с тиком 0.0
Файлы: `make_figures.py:33,36` — текст `r = 0` и тик `0.0` рисуются на одной baseline (y=H−14), визуально сливаются в нечитаемый кластер (подтверждено на обоих PNG fig1).
**Fix:** удалить текстовую аннотацию «r=0»; нулевая линия + тик 0.00 достаточны. В matplotlib: `ax.axvline(0, color='#555555', lw=0.8, ls=(0,(4,3)), zorder=1)`.

### S-7 [P1] Консистентность: три разных x-диапазона, разная сортировка, разный регистр заголовков
- Fig1: [−0.6, +0.3]; Fig2: [−0.5, +0.15] без тиков вообще; Fig3: [−0.5, +1.0]; Fig4/6: [−0.35, +0.55]; Fig5: [−0.6, +0.6]. Один и тот же r читается по разным линейкам.
- Fig2 сортирует инструменты по значению отдельно в D1 и D2 → порядок строк разный, кросс-доменное сравнение требует перечитывания labels.
- Title в каждой фигуре дублирует caption (в LaTeX будет и title, и \caption — двойной заголовок).
**Fix:** единый диапазон [−0.6, +1.0] для всех r-панелей P1 (или [−0.6,+0.6] где нет V_learn; зафиксировать один), тики шаг 0.2; фиксированный порядок инструментов (arima, ridge, knn, gp, ode_solver, lv_solver) и датасетов (порядок Table 5: tourism_monthly, m3_monthly, hospital, fred_md, nn5_daily, cif_2016 — инвертированные сверху); внутри-фигурные title убрать, перенести в caption; панельные метки (a)/(b) 9 pt bold.

### S-8 [P2] Value-колонка справа оторвана от маркеров
Файлы: fig1/3/4 — числа печатаются у правого края (x1+6), далеко от точки; связь «число ↔ маркер» теряется через длинную строку.
**Fix:** числа печатать сразу за правым cap интервала (offset 3 pt), либо оставить колонку, но добавить лёгкую горизонтальную сетку по строкам (`ax.grid(axis='y', color='#EEEEEE', lw=0.5)`) и header колонки «r».

### S-9 [P2] Дублирование парных фигур вместо панелей
Fig1 D1/D2, Fig2 D1/D2, Fig3 D1/D2 — шесть файлов, в LaTeX (p1_body.tex) вставляются разрозненно (fig2 и fig3_D1 вообще не вставлены — см. §4).
**Fix:** собрать в три двухпанельные фигуры (a) D1 (b) D2, общая x-ось и легенда, ширина 6.5 in, каждая панель ≈ 3.1 in. Экономит место и делает сравнение доменов прямым.

---

## 2. Пофигурный аудит

### Fig1 — `fig1_D1_forest.svg`, `fig1_D2_forest.svg` (forest per-seed)
- **[P0] S-1** (шрифты 5.6–9.3 pt в печати), **[P1] S-6** (коллизия r=0/0.0 внизу).
- **[P1] Агрегатная строка «mean»**: интервал — усреднённые per-seed bounds, но визуально это «ещё один CI» (жирнее). Нет пометки estimand. Fix: S-4 + caption-шаблон C1 (§6).
- **[P2]** Ось без заголовка; правая value-колонка без header (S-8). CI-бары честные: линейная ось, 0 внутри диапазона, ничего не обрезано (проверено по JSON: все per-seed CI ⊂ [−0.55, −0.06]).
- Конкретный редизайн: двухпанельная Figure 1 (a) D1 (b) D2; строки seed0–4 + separated «mean bounds» (diamond, `#0072B2`) + опционально pooled cluster CI (D1 [−0.362,−0.250], D2 [−0.400,−0.323] — из `results/p1` audit-полей/текста §3.1; если добавляется, брать из `audits/parent_x1_vphys_check.json`, не хардкодить). xlim (−0.6, 0.1), xticks шаг 0.2, caps 4 pt, zero line dashed `#555555`.

### Fig2 — `fig2_D1_pertools.svg`, `fig2_D2_pertools.svg` (per-tool bars)
- **[P0] Нет числовой оси вообще** (`make_figures.py:52-74` — тики не рисуются): длины баров не с чем соотнести, кроме напечатанных чисел; бар-чарт без шкалы — нечитаемая количественная фигура. Fix: полноценная ось x с тиками −0.5…+0.1 шаг 0.1 (или единый диапазон S-7), label «mean per-tool Pearson r (5 seeds)».
- **[P1]** Цвет по знаку (S-2): lv_solver +0.071 «зелёный» — но per-tool CI не показаны вовсе, значимость неизвестна; +0.071 при n=150/seed вполне может включать 0. Fix: убрать цвет знака, все бары `#0072B2`; добавить per-seed разброс (JSON `per_seed.*.V_old_real.per_tool[tool].r` — 5 значений на инструмент): тонкие точки per-seed r поверх бара (jitter по y, r=1.5 pt, alpha 0.6) или whisker min–max. Это честнее, чем голый mean, и данные уже shipped.
- **[P1]** Разный порядок строк D1/D2 (S-7). Fix: фиксированный порядок, lv_solver только в панели D2 (в D1 строка отсутствует — не рисовать пустую).
- **[P2]** Прозрачность 0.8 на барах делает цвет светлее напечатанного значения — убрать opacity, полный цвет.

### Fig3 — `fig3_D1_arms.svg`, `fig3_D2_arms.svg` (verifier arms)
- **[P0] V_ref +0.004 (CI включает 0) окрашен «положительным» зелёным** (S-2, `make_figures.py:89`). Fix: единый цвет маркеров; нуль-пересечение читается по dashed zero line.
- **[P1] WITHDRAWN V_phys нарисован как живой arm** (`make_figures.py:91-93`): полный размер маркера, сплошной CI, статус только в тексте label. В grayscale purple≈red (S-3). Fix: withdrawn — open marker (facecolor='white', edgecolor='#999999'), CI dashed `#999999`, label «V_phys (H) — withdrawn», строка визуально ниже разделителя (thin rule) вместе с V_phys_I; diagnostic V_phys_I — open diamond `#0072B2`. Легенда: «filled = live arm; open gray = withdrawn; open blue = diagnostic».
- **[P1] Title «95% bootstrap CI» — неверный estimand** (S-4): это mean per-seed bounds. Исправить title/caption.
- **[P2]** Vision-проверка PNG отметила «clipped V_learn CI» — по JSON это false positive: CI [+0.926, +0.958] ⊂ [−0.5, 1.0]. Но маркер в 0.042 от границы выглядит прижатым; единый диапазон с запасом (до +1.05) снимает впечатление. Асимметрия оси −0.5…+1.0 оправдана данными (V_learn 0.943), не дефект.
- Редизайн: двухпанельная (a) D1 (4 arms) (b) D2 (6 arms), порядок строк одинаковый (V_old_real, V_ref, V_boot, V_learn, затем separator, V_phys withdrawn, V_phys_I), xlim (−0.6, 1.05).

### Fig4 — `fig4_X7_forest.svg` (Monash external replication)
- **[P0] Молчаливый clamp данных** (`make_figures_x.py:46`: `X4(v)=…max(lo,min(hi,v))…`, hi=0.55): nn5_daily unclip **+0.823** и fred_md V_learn **+0.591** рисуются на краю 0.55 как будто равны ему; CI fred_md clipped [0.349, **0.581**] обрезан справа.без какого-либо визуального признака обрезки — это искажение данных. Проверено по `results/x7/x7_results.json`.
  **Fix:** расширить xlim до (−0.35, 0.9) — все значения помещаются (max 0.823); clamp-функцию удалить вовсе, заменить на assert, что все данные внутри лимитов (падать при выходе — лучше, чем тихо искажать).
- **[P1] Вспомогательные маркеры (unclip square, V_learn triangle) без легенды и без CI**, их подписи смещены вниз и залезают в полосу следующей строки (`make_figures_x.py:60-63`, y+12/y+34 при шаге 44). Fix: три маркера на одной baseline строки с вертикальным jitter ±3 pt (circle primary + CI, square unclip, triangle V_learn), легенда форм; подписи значений убрать в отдельную правую колонку-табличку (r_clip / r_unclip / r_V_learn, 8 pt) или в caption.
- **[P1] Holm-значимость кодируется только «*» в текстовом label** — слабо. Fix: primary маркер filled при `holm_significant_inversion==true`, open иначе; сноска «filled = Holm-significant inversion (one-sided r<0); p=0.000 означает 0 draws в opposing tail». Цвет знака убрать (S-2).
- **[P1] Estimand**: pooled across seeds при seed-инвариантных r (deviation D5) — caption обязан сказать «pooled rows; 5 seeds duplicate identical eval windows; series-cluster CI», иначе CI выглядит как 5 независимых репликаций.
- **[P2]** Порядок датасетов = порядок ключей JSON (tourism, hospital, fred, nn5, cif, m3) ≠ порядок Table 5. Синхронизировать (S-7).

### Fig5 — `fig5_metric_sensitivity.svg` (clip/unclip/nonfloored)
- **[P0] Clamp**: nn5_daily unclip +0.821 при hi=0.6 (`make_figures_x.py:71`) — бар обрезан на 0.6 без пометки. Fix: xlim (−0.6, 0.9) или (−0.9, 0.9) симметрично; удалить clamp.
- **[P1] Подписи отрицательных баров стоят справа от нуля** (`make_figures_x.py:86`: `x=max(xa,xb)+5` — для отрицательного бара это нулевая линия, а не кончик бара): текст «clip −0.101» печатается на положительной стороне, визуально ассоциируется с положительными барами соседних подстрок. Fix: label у фактического кончика бара (для negative — слева от xa, ha='right'), либо единая правая колонка значений.
- **[P1] Нет легенды серий** — только inline-подписи у каждого бара (18 подписей вместо 3 записей легенды). Fix: legend clip/unclip/nonfloored (цвета `#0072B2`/`#E69F00`/`#009E73` + hatch), подписи у баров — только числа.
- **[P1] Консистентность с Table 5/§3.5**: unclip-значения здесь из X8 s=1.0 (tourism +0.086) отличаются от X7 (+0.124) в Table 5 — разные пересчёты. Title говорит «X8 s=1.0», но читатель сверяет с таблицей и видит расхождение. Fix: caption явно «X8 recomputation at s=1.0; unclip values differ slightly from X7 (Table 5) due to recomputation pipeline; clipped column reproduces X7 bit-for-bit» — либо унифицировать источник на X7 для clip/unclip и X8 только для nonfloored.
- **[P2]** NaN-ветка (`make_figures_x.py:81-83`) в s=1.0 не срабатывает (все nonfloored конечны) — оставить, но текст «NaN (structural)» заменить на «n/a (constant score)» с пояснением в caption.

### Fig6 — `fig6_X8_scale_sweep.svg` (scale sweep)
- **[P0] Clamp**: fred_md s=0.01 r_clip **+0.592** > hi=0.55 (`make_figures_x.py:93`) — точка нарисована на 0.55. Fix: xlim (−0.35, 0.7); удалить clamp.
- **[P1] Это главный causal-эксперимент бумаги, но показан как несвязанные точки**: три dots на строку без соединения не показывают траекторию sign flip по шкале. Fix: **slope/dumbbell chart** — соединить точки s=0.01→1→100 линией (lw 1 pt, `#999999`), маркеры формами (circle/square/triangle) + цветами Okabe–Ito (`#E69F00` s=0.01, `#0072B2` s=1.0, `#009E73` s=100 — не красный для baseline!). X-ось данных r; шкала s кодируется серией. Альтернатива (сильнее): x = log10(s) (3 позиции), y = r_clip, 6 линий-датасетов — сразу видно «V-образную» деградацию на обоих концах; CI (`ci_clip` есть в JSON для всех 18 ячеек) — вертикальные error bars. Рекомендую второй вариант: он делает механизм (saturation at both extremes) видимым, а не декларируемым сноской.
- **[P1] Подписи точек пересекают нулевую линию** (tourism −0.101/−0.080, fred −0.034, nn5 −0.086 — подтверждено визуально). Fix: при slope-варианте подписи не нужны вовсе (значения — в caption/таблице); при dumbbell — числа в правую колонку.
- **[P1] CI не показаны**, хотя `x8_results.json.datasets[ds][s].ci_clip` существует для всех ячеек; Holm-значимость (`holm[s][ds]`) тоже доступна. Fix: error bars + filled/open маркер по Holm (как Fig4).
- **[P2]** Красный `#c0392b` для s=1.0 конфликтует с семантикой «red=negative» из Fig1–4 — ещё один аргумент за единую палитру серий.

### Fig7 — `fig7_X2_ts_sensitivity.svg` (RevIN + lr sweep)
- **[P1] Нет y-оси и тиков ни в одной панели** (`make_figures_x.py:113-144`): MASE 59 vs 2.14 читается только по подписям; линия MASE=1 прижата к baseline и почти не видна. Fix: y-тики 0/20/40/60 (left), 0/40/80/120 (right), ylabel «MASE (lower is better)»; линия MASE=1 — `#555555` dashed с подписью, не красная (красный тут ничего не кодирует).
- **[P1] Потенциальный молчаливый cap**: `min(v, maxv)` с maxv=70/140 (`make_figures_x.py:115,134`). Сейчас данные (max 59.0 и 129.6) под cap — визуально честно (проверено), но при любом изменении JSON бары тихо обрежутся. Fix: убрать cap, `ax.set_ylim(0, max*1.1)`; assert вместо min().
- **[P1] Две несвязанные панели под одним title** без (a)/(b) и с разными y-масштабами (70 vs 140) — читатель сравнивает высоты баров между панелями. Fix: panel labels (a)/(b), явные разные ylim, общая легенда не нужна (серии разные), но заголовки панелей 8 pt: «(a) RevIN ablation, 4 seeds», «(b) lr/epochs sweep, seed 1».
- **[P2]** Ratio-подписи «27.6x…» под seed labels — полезно, оставить, кегль 8 pt; серый raw `#7f8c8d` → `#999999` + hatch '///' для grayscale; RevIN `#0072B2`.
- **[P2]** Сноска «NOT undertraining» — вывод, не данные; перенести в caption.

---

## 3. Сводная таблица находок

| ID | Sev | Фигура/файл | Дефект | Fix (кратко) |
|---|---|---|---|---|
| S-1 | P0 | все 10 | кегли 5.0–9.9 pt в печати | figsize в inches, 8 pt минимум, width=\linewidth |
| S-2 | P0 | fig1–4 | red/green по знаку; V_ref+0.004 «зелёный» | единый цвет primary, знак — положением |
| F4-a | P0 | fig4 | clamp 0.823/0.591/CI 0.581 → 0.55 | xlim до 0.9, assert вместо clamp |
| F5-a | P0 | fig5 | clamp unclip 0.821 → 0.6 | xlim до 0.9 |
| F6-a | P0 | fig6 | clamp 0.592 → 0.55 | xlim до 0.7 |
| F2-a | P0 | fig2 D1/D2 | нет числовой оси | ось с тиками + label |
| F7-a | P1 | fig7 | нет y-оси; latent cap min(v,70/140) | тики, ylim от данных, убрать cap |
| S-3 | P1 | fig3/4/6/7 | grayscale Δluma 6–20 между сериями | Okabe–Ito + формы/hatch |
| S-4 | P1 | fig1/3 | CI без caps; «95% CI» = mean bounds | caps 4 pt, diamond для mean, estimand в caption |
| S-5 | P1 | все кроме fig4* | нет легенд | legend 8 pt frameon=False |
| S-6 | P1 | fig1 D1/D2 | «r=0» наезжает на тик 0.0 | удалить аннотацию |
| S-7 | P1 | все | разные xlim/сортировка/двойные title | единый диапазон, фикс. порядок, title→caption |
| F3-a | P1 | fig3_D2 | WITHDRAWN как живой arm | open gray marker, dashed CI, separator |
| F4-b | P1 | fig4 | подписи aux-маркеров залезают в след. строку; Holm только «*» | jitter на baseline, filled/open по Holm |
| F5-b | P1 | fig5 | подписи negative-баров справа от нуля; X7/X8 unclip расхождение с Table 5 | label у кончика; caption про источник |
| F6-b | P1 | fig6 | точки не соединены, CI/Holm не показаны | slope chart по log10(s) + error bars |
| S-8 | P2 | fig1/3/4 | value-колонка оторвана | числа за cap или y-grid |
| S-9 | P2 | fig1/2/3 | 6 файлов вместо 3 двухпанельных | (a) D1 (b) D2 |
| F7-b | P2 | fig7 | красная линия MASE=1, «NOT undertraining» в фигуре | нейтральная линия, вывод в caption |

Итого: **6 P0, 10 P1, 4 P2** (сквозные + пофигурные, без двойного счёта).

---

## 4. Замечание о вставке в LaTeX (для w2-typeset, не править здесь)

`paper/latex/p1/p1_body.tex` вставляет только 7 из 10 фигур: **fig2_D1, fig2_D2 и fig3_D1 отсутствуют** (строки 499–541: fig1×2, fig3_D2, fig4–7), хотя текст §3.2 ссылается на Figure 2 и §3.3 на fig3_D1. При редизайне в двухпанельные фигуры (S-9) эта проблема исчезает сам: 3 фигуры P1-core + 4 wave-X = 7 вставок, все покрыты.

---

## 5. Единая стилевая спека (matplotlib 3.11.2, `/Users/sergeiklishin/lqm-prototype/.venv/bin/python`)

Рендер детерминированный из shipped JSON (политика W2: генеративные модели для data-фигур запрещены). Один модуль `paper/figstyle.py` + `paper/make_figures_v2.py`, вызывается из `make p1_figures`; старые SVG-генераторы сохраняются до арбитража.

### 5.1 Палитра (Okabe–Ito, colorblind-safe)

| Роль | Hex | Grayscale luma | Назначение |
|---|---|---|---|
| primary / clip / s=1.0 | `#0072B2` | 87 | все primary-маркеры, V_old, clip |
| series-2 / unclip / s=0.01 | `#E69F00` | 162 | unclip, scale 0.01 |
| series-3 / nonfloored / s=100 | `#009E73` | 106 | nonfloored, scale 100 |
| series-4 / V_learn | `#CC79A7` | 151 | V_learn (форма triangle обяз.) |
| accent / highlight | `#D55E00` | 119 | порог δ, выделение (не «negative»!) |
| neutral-dark | `#333333` | 51 | текст, оси |
| neutral-mid | `#777777` | 119 | withdrawn, вспомогательные линии |
| neutral-light | `#BBBBBB` | 187 | сетка, разделители |
| reference | `#555555` | 85 | zero line, MASE=1 |

Запрещено: кодировать знак r цветом; `#c0392b`/`#27ae60` вообще. Пары, различимые только цветом, обязаны иметь Δluma ≥ 40 или не-цветовой код. Формы маркеров: primary `o` (filled = Holm/CI-significant, open = иначе), unclip `s`, V_learn `^`, mean-bounds `D`, withdrawn `o` open `#777777`. Hatch для баров: clip `''`, unclip `'///'`, nonfloored `'...'`, raw `'///'`, RevIN `''`.

### 5.2 Типографика и геометрия

```python
import matplotlib as mpl
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 8,            # ticks, tick labels
    "axes.titlesize": 9,       # panel titles (a)/(b) — bold
    "axes.labelsize": 8,
    "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8,
    "figure.titlesize": 9,
    "axes.linewidth": 0.6,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "xtick.major.size": 3, "ytick.major.size": 3,
    "lines.linewidth": 1.2,
    "errorbar.capsize": 3,     # pt
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.spines.left": True, "axes.spines.bottom": True,
    "axes.grid": True, "grid.color": "#EEEEEE",
    "grid.linewidth": 0.5, "grid.linestyle": "-",
    "axes.axisbelow": True,
    "legend.frameon": False,
    "savefig.dpi": 300, "pdf.fonttype": 42, "ps.fonttype": 42,
    "svg.fonttype": "none",
})
```

- **Размеры:** single-column figsize=(6.5, H) in, H ≈ 2.2–3.2 (forest 6 строк ≈ 2.4; двухпанельные 6.5×2.6). Вставка `width=\linewidth` (не 0.9). Никаких figure-внутренних главных title — только panel labels `(a)`/`(b)` 9 pt bold в левом верхнем углу (`ax.text(-0.12, 1.05, ..., transform=ax.transAxes)`).
- **Сетка:** только по категориальной оси (для горизонтальных forest — axis='y'), `#EEEEEE` 0.5 pt; по числовой оси — нет (тики достаточны). Zero line: `axvline(0, color='#555555', lw=0.8, ls=(0,(4,3)), zorder=1)`.
- **Spines:** left+bottom only, `#333333`, 0.6 pt. Тики outward.
- **Оси r:** единый xlim (−0.6, 1.05) для панелей с V_learn; (−0.6, 0.9) для Monash-панелей; шаг тиков 0.2 (или 0.3 для широких), формат `{v:.1f}`. xlabel «Pearson r». Числовые value-labels 8 pt `#333333` (не цветом серии), offset 3 pt за правым cap.
- **CI:** `ax.errorbar(..., capsize=3, elinewidth=1.2)`; mean-bounds — `D` marker + отдельная запись легенды. Никогда не clamp: `assert lo <= min(vals) and max(vals) <= hi`.
- **Экспорт:** PDF (вектор, для LaTeX) + SVG (для md-драфта) + PNG 300 dpi (для ревью). `bbox_inches='tight', pad_inches=0.02`.

### 5.3 Правила честности (чеклист для каждого рендера)
1. 0 всегда внутри xlim для r-панелей; нулевая линия видна.
2. Все CI/бары целиком в осях; никаких min()/clamp; выход за лимиты = ошибка сборки.
3. Цвет не кодирует знак и не кодирует значимость; значимость = filled/open + сноска.
4. Estimand каждого интервала назван в caption (per-seed task-bootstrap / mean of bounds / pooled series-cluster).
5. Withdrawn/diagnostic arms визуально отделены (open gray / separator).
6. Grayscale-тест: рендер в grayscale (`fig.savefig(..., cmap)` не нужен — конвертация PNG) и проверка, что все серии различимы по форме/hatch/lightness.

---

## 6. Caption-шаблоны (self-contained, EN — язык статей)

- **C1 (Fig1 forest):** «Figure 1. Verifier–correctness Pearson r per data-split seed on (a) D1 crypto closes (53 assets × 5 tools) and (b) D2 Lotka–Volterra trajectories (150 tasks × 6 tools), correctness = clip(1−MASE, 0, 1). Points: per-seed r; bars: 95% task-bootstrap CIs (2000 resamples, seed 20261117). Diamond row: mean r with mean of per-seed bootstrap bounds — not a pooled CI; dependence-correct pooled cluster CIs: D1 [−0.362, −0.250], D2 [−0.400, −0.323] (§3.1). Dashed line: r = 0. Source: results/p1/replication.json.»
- **C3 (arms):** «…bars show means of per-seed 95% task-bootstrap endpoint pairs (average bounds, not a single CI for the seed-mean effect). Open gray: V_phys(H), withdrawn (non-conserved quantity, §3.3); open blue diamond: V_phys_I, diagnostic only. Shared bootstrap seed across arms: CI overlap is not a significance test.»
- **C4 (X7):** «…pooled across 5 seeds; seeds duplicate identical eval windows (deviation D5), CIs are series-cluster bootstrap over 18 eval series. Filled markers: Holm-significant inversion (one-sided r<0); displayed p=0.000 means no bootstrap draws in the opposing tail. Squares: unclipped r; triangles: V_learn (positive control).»
- **C5 (metric sensitivity):** «…X8 recomputation at scale s=1.0; unclipped values differ slightly from the X7 pipeline (Table 5); clipped column reproduces X7 bit-for-bit. Nonfloored = rows with c_clip>0 only (post-truth subset, not deployable).»
- **C6 (scale sweep):** «…r_clip vs target scale s (log axis); error bars: series-cluster 95% CIs; filled markers: Holm-significant inversion at that scale. Both threshold extremes saturate the verifier (loss of score variation), so the sign is scale-dependent, not data-intrinsic.»

Каждый caption: что показано → estimand интервалов → как читать кодировки → источник JSON. Ни один caption не требует чтения основного текста, чтобы понять фигуру.

---

## 7. Новые фигуры для P2 (сейчас 0 фигур, 74 табличные строки)

### P2-F1 «Held-out-family collapse across modalities» — главный результат G0v3
- **Тип:** dot/lollipop chart, 3 панели (a) timeseries (b) irregular (c) tabular; x = held-out split (split0/split1/split2), y = rel-MSE **log scale**, серии = arms.
- **Источник:** `results/gates/g0v3.json` → `results[splitK_..._sI][modality][arm]`, усреднение по 3 seeds (ключи `_s0/_s1/_s2`); arms: `specialist_C, joint_eq, joint_big, joint_eq_cf, joint_eq_fewshot`; `naive`=1.0 — горизонтальная reference line `#555555` dashed. Агрегаты уже посчитаны в `paper/p2_tables.json` (`timeseries/irregular/tabular → splitN → arm`) — можно читать их (shipped, детерминированно).
- **Почему log:** разброс 0.007…40.4 (split1 ts joint_eq=40.4 vs split2 tabular specialist=0.007) — на линейной оси 90% панелей пустые. Log-ось обязательна, тики 0.01/0.1/1/10/100, reference naive=1 подписана.
- **Кодировка:** specialist `o` `#0072B2`; joint_eq `s` `#E69F00`; joint_big `^` `#009E73`; joint_eq_cf `D` `#CC79A7`; fewshot `v` `#D55E00` + пометка «compromised probe (§3.7)» open-маркером. Точки per-seed (3 на arm×split) — мелкие open dots того же цвета, mean — filled крупный. Это показывает, что collapse на split1 — не один seed.
- **Размер:** 6.5×2.6 in, панели по 2.0 in. Заменяет Tables 1–3 (таблицы можно сжать в appendix).
- **Caption-ключ:** «rel-MSE vs naive (=1, dashed); log scale; joint models collapse when NL is held out (split1) in ts/irregular but not tabular; fewshot probe compromised (§3.7), shown open.»

### P2-F2 «Tabular artifact check: the win is the metric, not the model»
- **Тип:** horizontal diverging bars, y = 9 configs (3 splits × 3 seeds, сгруппированы по held-out family), x = **log2(ratio_to_ridge)**, вертикаль на 1 (ratio=1 → x=0).
- **Источник:** `results/p2/p2_tabular.json` → `per_config[key].arms[joint_eq].ratio_to_ridge` (и `joint_eq_fewshot` второй серией); `per_config[key].held_out`, `.seed`; baselines из `per_config[key].naive_mse_evalmean`, `ridge_oracle_mse`.
- **Кодировка:** joint_eq `#E69F00` hatch '///', fewshot `#CC79A7` hatch '...'; reference x=0 «ridge-oracle parity»; зона x<0 (joint лучше ridge) лёгкая заливка `#EEEEEE`. Значения ratio — справа 8 pt (исходные, не log).
- **Смысл:** все 9 баров справа (joint хуже ridge-oracle в 1.8–29×) — мгновенно видно, что «победа над naive» — артефакт baseline. Линейная ось здесь скрыла бы разброс; log2 симметричен вокруг parity.
- **Размер:** 3.3×3.0 in (single column half-width допустим) или 6.5×2.8.

### P2-F3 «Real-tabular LODO: no transfer win» (P2-A)
- **Тип:** grouped dot plot с per-seed разбросом, 4 панели (boston, auto_price, tecator, strikes), y = rel-MSE (linear, 0…3), x = arms (7 штук, фиксированный порядок: naive, ridge, specialist_C, joint_eq, joint_big, joint_eq_cf, joint_eq_fewshot).
- **Источник:** `results/p2a/p2a_results.json` → `results[{ds}_s{0,1,2}][arm].relmse`; mean по 3 seeds + 3 per-seed точки (данные: boston specialist 0.115/0.136/0.168 и т.д. — разброс мал, но показать честно).
- **Кодировка:** naive=1 reference line dashed; ridge `o` `#009E73` (target-trained, честный baseline); specialist `o` `#0072B2`; joint-серии `#E69F00`/`#CC79A7`/`#D55E00` формами s/^/D; fewshot open (compromised). Подпись «0/4 datasets beat specialist or ridge» — в caption, не на фигуре.
- **Размер:** 6.5×2.4 in. Заменяет Table 5.

Приоритет: P2-F1 (обязательна — главный claim), P2-F3 (внешняя валидация, сильный negative result), P2-F2 (опционально, если место позволяет; иначе таблица остаётся).

## 8. Новые фигуры для P3 (сейчас 0 фигур, 15 табличных строк; формат ICBINB, 5 страниц — экономить место)

### P3-F1 «Predictiveness does not convert: Δcorr vs oracle headroom»
- **Тип:** horizontal forest/dot plot, 7 строк (pooled, AR, GP, NL, ODE, SCM, SW), x = Δcorr, xlim (−0.03, +0.09).
- **Источник:** `results/p3/p3_results.json` → `aggregate[fam].deltas["wv=0.1"]` (`mean_delta`, `ci_lo_mean`, `ci_hi_mean`) — learned-verifier Δ с mean-bounds CI; `aggregate[fam].deltas["oracle"]` — oracle Δ + CI. Две серии на строку: learned `o` `#0072B2` (CI bars caps 3 pt), oracle `D` `#009E73` (CI bars). Вертикаль δ=+0.02 — `#D55E00` dashed, подпись «pre-registered δ».
- **Смысл в одном взгляде:** все learned-точки у 0 (pooled +0.0004, CI [0, 0.0011]), все oracle-точки за δ — «headroom есть, конверсии нет». Это центральный тезис статьи; сейчас он размазан по Table 1.
- **Нюанс честности:** CI — means of per-seed endpoint pairs (как в P1) — caption по шаблону C3; у AR/SCM/SW CI=[0,0] (policy всегда выбирает core_icl) — рисовать точку без бара + сноска «identically zero: policy choice unchanged».
- **Размер:** 3.3×2.6 in (half-column) — критично для 5-страничного лимита; или 6.5×2.2 с панелью (b) = r_resid vs r_pooled по семьям (`aggregate[fam].r_resid_mean`, `.r_pooled_mean`, scatter, обе оси 0.7…1.0) — показывает «сильный сигнал», контрастирующий с нулевой конверсией. Рекомендую двухпанельную 6.5×2.4: (a) Δ forest, (b) predictiveness scatter — вся Table 1 в одной фигуре.

### P3-F2 «The full price of verification: quality–cost frontier»
- **Тип:** scatter, x = total solver cost (log scale, 1…30), y = mean correctness (0.40…0.52), точки-политики с подписями.
- **Источник:** `audits/x3_scripts/x3_probes.json` → `aggregate.v_router.costcorrected_freeverif["lam=…"]` (`corr`, `cost_chosen_only`) — 4 точки λ; `aggregate.v_trained_policy` (corr 0.4454… — использовать signed baseline `p3_results.json::aggregate.pooled.arms["0.0"].mean_corr`=0.4452, cost 2.12); `aggregate.baselines.family_prior` (0.4471, cost 3.22); `aggregate.v_router` greedy (0.4684, **cost_honest_all6=24.0**); oracle из `p3_results.json::aggregate.pooled.arms["oracle"]` (0.5103, cost 3.33).
- **Ключевой приём честности:** для V-router рисовать ДВЕ точки, соединённые тонкой стрелкой: chosen-only cost (2.09–2.32, open marker) → honest all-6 cost (24, filled) — визуально показывает, что «выигрыш» λ=0.05 испаряется при учёте полной цены скоринга. Это ровно урок «output availability → full price → gain» из §Lessons.
- **Кодировка:** trained cost-only `o` `#0072B2`; λ-scan `s` `#E69F00` (open chosen / filled honest); family-prior `^` `#009E73`; oracle `D` `#CC79A7`; горизонталь corr baseline 0.4452 dotted. Подписи λ у точек 7.5→8 pt.
- **Размер:** 3.3×2.8 in. Заменяет Table 2 и делает экономический аргумент наглядным (Pareto-позиция cost-only политики видна сразу).
- **Caption-ключ:** «λ chosen post hoc on eval (descriptive, not a registered test); open→filled arrows: chosen-tool cost vs full cost of scoring all 6 candidates (features require all predictions); no Pareto dominance over the cost-only policy.»

Приоритет: обе обязательны — P3-F1 несёт вердикт, P3-F2 несёт экономический механизм; вместе занимают меньше места, чем текущие Tables 1–2 с пояснениями.

---

## 9. План внедрения (для parent, после арбитража)

1. **Этап 1 (P0):** новый `paper/figstyle.py` + переписать `make_figures.py`/`make_figures_x.py` на matplotlib по спеке §5; удалить все clamp/min-cap, расширить xlim, добавить оси Fig2/Fig7, убрать red/green-знак. Числа — только из shipped JSON, assert-проверка диапазонов при сборке.
2. **Этап 2 (P1):** двухпанельные Fig1–3, легенды, caps, estimand-captions §6, WITHDRAWN-стиль, Fig6 → slope chart с CI/Holm, Fig4 jitter+filled/open.
3. **Этап 3:** P2-F1/F3 (+F2 опц.), P3-F1/F2; генераторы `paper/make_figures_p2.py`, `paper/make_figures_p3.py` в `make reproduce`; вставка в LaTeX `width=\linewidth`, таблицы → appendix где заменены.
4. **Валикация каждого рендера:** (i) числа на фигуре == JSON (скрипт-сверка подписей), (ii) grayscale-рендер просмотрен, (iii) deuteranopia-симуляция просмотрена, (iv) кегли ≥ 7 pt при width=\linewidth, (v) все CI целиком в осях.
5. Старые SVG не удалять до верификации parent (Run-ONCE дисциплина репозитория); MANIFEST пересобрать `make p1_manifest` после принятия.

Ограничения соблюдены: matplotlib 3.11.2 доступен в указанном venv; все новые фигуры детерминированно рендерятся из shipped JSON; TMLR 6.5 in; grayscale и colorblind — через палитру Okabe–Ito + избыточные коды; ни один файл репозитория, кроме этого отчёта, не изменён.
