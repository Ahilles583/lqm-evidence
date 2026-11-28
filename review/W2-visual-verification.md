# W2/W3 — визуальная верификация фигур (родитель, 2026-11-28)

Метод: vision-инспекция PNG + программный QA (размеры/объём). Файлы: paper/figures/*.png.
Обновлено в W3-фазе: осмотрено 15/15 фигур лично, 2 дефекта найдены и исправлены.

## Программный QA (15/15 OK)
Все PNG ≥1106×490 — не пустые, не битые; check_range без clamp; CJK=0.
Title-overflow check (bbox заголовка vs ширина фигуры, все 4 генератора): NONE.

## Vision-вердикты
| Фигура | Вердикт | Детали |
|---|---|---|
| fig1_D1_forest | PASS | 5 seed-рядов + mean, CI-усы читаемы, значения справа, estimand в заголовке, пунктир на 0. |
| fig1_D2_forest | PASS | аналогично D1; mean −0.362. |
| fig2_D1_pertools | PASS | bars с числовой осью, подписи не обрезаны. |
| fig2_D2_pertools | PASS | то же; lv_solver +0.071 единственный положительный. |
| fig3_D1_arms | PASS после W3-правки | V_old_real → pooled asset-cluster CI [−0.362,−0.250] (X1); заголовок уточнён; длинный заголовок влезает (bbox-check). |
| fig3_D2_arms | PASS после W3-правки | V_old_real → pooled task-cluster CI [−0.400,−0.323]; V_phys [WITHDRAWN] серым. |
| fig4_X7_forest | PASS | CI/маркеры/легенда под осями читаемы, Holm-звёздки видны. |
| fig5_metric_sensitivity | PASS | caption исправлен: clip/unclip/nonfloored (ранее ошибочно raw/rank/log). |
| fig6_X8_scale_sweep | FIXED | были наложения end-labels (tourism/nn5, hospital/m3) и легенда поверх fred_md → labels разведены с выносками, легенда под осями. Повторный осмотр: дефектов нет. |
| fig7_X2_ts_sensitivity | PASS | caption исправлен: RevIN + lr sweep (ранее ошибочно raw/log correctness m3). |
| p2_f1_g0v3_arms | FIXED | легенда перекрывала пик split1 → вынесена под панели; naive=1 подпись перенесена влево над линией; высота 2.6→3.1. Повторный осмотр ×2: дефектов нет. |
| p2_f2_ratio_to_ridge | PASS | log2-ось, аннотации ×N читаемы, заголовок раскрывает diagnostic-оговорку. |
| p2_f3_lodo | PASS | per-seed dots + mean, легенда не перекрывает данные; «loses 4/4» — point estimate (Tecator CI включает 0, оговорка в тексте P2). |
| p3_f1_headroom_conversion | PASS | заголовки полные (эллипсисы убраны в 73e058a). |
| p3_f2_quality_cost | PASS | scatter читаем, подписи не накладываются. |

Осмотрено лично 15/15 фигур.

## Estimand-правки W3
- fig3 arms: primary интервал V_old_real = pooled cluster CI; остальные arms —
  mean-of-bounds, явно помечено в заголовке и caption (x1_recompute5_out.json).
- fig5/fig7 captions приведены к фактическому содержимому.

## PDF-состояние
p1 24 стр., p2 13 стр., p3 5 стр.; errors=0, Overfull=0 (tex_p*w3i.txt).