# W2 — арбитраж родителя (верификация self-reports критиков)

Дата: 2026-11-28. Правило волны: self-report ребёнка ≠ факт; P0/P1 проверяются родителем по файлам.

## Проверено лично (parent verification)

| Finding | Вердикт | Доказательство |
|---|---|---|
| stat-viz: `\iclrfinalcopy` активен в p3/main.tex:7 | **ОТКЛОНЁН** (P0 ложный) | `sed 23-32 build_latex.py`: `%\iclrfinalcopy  % commented...`, `%\usepackage{...}`; grep p3/main.tex → строка 7 закомментирована. stat-viz смотрел устаревший рендер (до dc4e408). |
| redteam P3-A1: `parent_p3_ties_check.json`, `core_icl` в submission-tex | **ОТКЛОНЁН частично** | grep p3/main.tex: этих токенов НЕТ (0 совпадений). В md они есть (md:62, md:64) — но md не сабмитится; tex — сабмит. Остаток реален: `G8`×3, `MPS`×1, `20261117`×3 в tex → fingerprint-риск P1 (не P0): G8 — внутренний код пула, MPS — Apple Silicon, seed-дата. Митигация: переименовать G8→"pool of six families", MPS→"CPU/GPU", seed оставить (воспроизводимость > анонимность seed). |
| editorial F1: P2:234 «fit on the evaluated answers» | **ПОДТВЕРЖДЁН P0** | sed P2-draft-en.md:234 — цитата дословна; :221 определяет train-split ridge. Код `src/p2a_openml.py:87-95 ridge_relmse`: fit на `d["tr"]`, eval на `d["te"]` → текст :234 неверен, код прав. Фикс текстом. |
| redteam P2-A1: raw G0v2 не shipped | **ПОДТВЕРЖДЁН P0** | `ls ~/lqm-prototype/results/g0v2_split*.json` → 3 файла есть; в evidence results/ нет g0v2; Makefile reproduce не покрывает. Фикс: скопировать 3 JSON в results/g0v2/ + хеши в MANIFEST (experiment-free). |
| redteam P1-A1: нет LLM-disclosure в P1/P2 | **ПОДТВЕРЖДЁН P0** | grep: disclosure-абзац есть только в P3-icbinb-en.md:80. P1/P2 — нет. Фикс: добавить аналогичный абзац (роль LLM: ревью/перевод; числа — детерминированные скрипты). |
| editorial: fig2 отсутствует в FIGMAP, fig7 orphan | **ПОДТВЕРЖДЁН P0** | build_latex.py:23-32 FIGMAP: fig2_D1/D2, fig3_D1 нет; fig7 есть, но текст P1 на неё не ссылается (editorial проверил). Фикс при перестройке фигур. |
| stat-viz: clamp в make_figures_x.py | **ПОДТВЕРЖДЁН P0** (ранее verified) | nn5 +0.823→0.55, fred +0.592→0.55, fig7 min(v,70/140). Фикс: assert вместо clamp + честные оси. |
| editorial F2: 537/285 не воспроизводимы из Table 3 | **ОТКЛОНЁН** (ложный P1) | `paper/p2_tables.json`: tabular/split0 ratio_of_means=**537.43**, split2=**285.08** — числа в тексте верны и shipped. Editorial делил округлённые mean-of-ratios из Table 3 вместо ratio-of-means колонки. Фикс не нужен; можно добавить сноску «ratio-of-means из p2_tables.json, не из Table 3». |

## Спорные моменты для волны критиков (после сведения)
1. redteam P1-A2 «common class» — насколько смягчать формулировку (TMLRdesk-reject риск vs честность).
2. stat-viz estimand «mean of per-seed CI bounds» — менять ли estimand (требует recompute?) или только подпись. Решение: подпись + явная оговорка; recompute pooled CI — только если experiment-free из shipped per-seed данных.
3. editorial page-budget P1 22→16 — какие § в appendix (риск: потеря ключевых caveats).
4. redteam P3-A1 остаток (G8/MPS) — степень анонимизации vs воспроизводимость.

## Ложные срабатывания детей (урок)
- stat-viz читал устаревший tex → всегда сверять с текущим HEAD.
- redteam цитировал md-строки как tex-строки → saбмит-артефакт = tex, не md.