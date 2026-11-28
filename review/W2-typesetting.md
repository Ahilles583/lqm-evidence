# W2 — Typesetting / submission-readiness audit (p1, p2, p3)

Дата: 2026-11-28. Аудитор: W2 (LaTeX typesetting / academic composition).
Метод: свежие сборки `tectonic --keep-logs main.tex` во всех трёх каталогах (p1/p2/p3 — exit 0), анализ `main.log`, исходников `main.tex`, `build_latex.py`, style-файлов; визуальная проверка отрендеренных страниц (pypdfium2) и текстового слоя PDF (pypdf). Исходники НЕ редактировались.

**Вердикт: ни одна из трёх бумаг не готова к сабмиту.** Три P0-дефекта являются общими и системными (сломаны pandoc-конвейером `build_latex.py`): иерархия заголовков, abstract, глиф `§`. Ниже — полные находки.

## Сводка

| # | Severity | Находка | Затронутые |
|---|----------|---------|-----------|
| F1 | P0 | Иерархия заголовков: нет ни одного `\section`, двойная нумерация «0.2 1. Introduction» | p1, p2, p3 |
| F2 | P0 | Abstract вне окружения `abstract`; в p3 — пустой `\begin{abstract}` + дубль-заголовок | p1, p2, p3 |
| F3 | P0 | Символ `§` рендерится как `ğ` (57 вхождений в p1) — кодировочный баг XeTeX+T1 | p1 |
| F4 | P0 | Библиография пустая: placeholder `.bib`, нативные inline-цитаты, p3 — вообще без цитат | p1, p2, p3 |
| F5 | P1 | Overfull hbox >5pt: 5 в p1 (max 223pt), 1 в p2 | p1, p2 |
| F6 | P1 | Таблицы: longtable без `\caption`/`\label`, хардкод «Table N», нет decimal alignment | p1, p2, p3 |
| F7 | P1 | Фигуры p1: все 7 float'ов свалены в конец (стр. 19–22, ПОСЛЕ References), `[ht]`, телеграфные captions, 3 из 10 PDF не включены | p1 |
| F8 | P1 | p3: Times не применён (TU/ptm undefined → Latin Modern fallback), официальный ICLR-вид не достигнут | p3 |
| F9 | P1 | p1: main text ~17 стр. при рекомендации TMLR ≤12; «appendix» внутри main text | p1 |
| F10 | P2 | microtype отсутствует; смешение CM/LM в математике | p1, p2, p3 |
| F11 | P2 | Pandoc-артефакты: stray `\rule` (markdown `---`), `{[}{]}`-экранирование, `\textbar`/`\textless` | p1, p2, p3 |
| F12 | P2 | p1: блок «Evidence repository» между авторами и abstract; имя репо `lqm-evidence` в double-blind тексте | p1 (p2 — проверить) |
| F13 | P2 | p3: header «ICLR 2026» при цели ICBINB@ICLR 2027 | p3 |
| F14 | P2 | Author block placeholder (`anonymous@example.com`, Affiliation TBD), `\month{MM}`, `\year{YYYY}`, openreview XXXX | p1, p2 |

---

## 1. Overfull hbox >5pt (свежие логи, все три бумаги)

p3: **0 Overfull** — чисто. p1: 5, p2: 3 (из них >5pt — один).

| Log | Источник | Размер | Причина | Конкретный фикс |
|-----|----------|--------|---------|-----------------|
| p1/main.log:527 | `p1/main.tex:380` (таблица X7 headline, строка `X7 tourism\_monthly`) | **8.72pt** | 6 равных колонок `p{0.1667…}`, длинный токен `tourism_monthly` не влезает | В первой колонке писать `tourism` (полное имя — в caption/протоколе), либо `\small` для всей таблицы, либо первая колонка `p{0.22}` с перераспределением остальных |
| p1/main.log:538 | `p1/main.tex:425` (таблица X7 CI, строка `tourism\_monthly`) | **8.72pt** | то же | тот же фикс |
| p1/main.log:568 | `p1/main.tex:530` (verbatim-блок 529–535, строка `make reproduce # p1_metrics (v2), …, verify`) | **223.24pt** | verbatim не переносится; строка ~130 символов | Разбить комментарий на 2 строки (`\` продолжение в make-примере не нужен — это иллюстрация), либо `\begin{Verbatim}[fontsize=\small,breaklines=true]` (пакет `fvextra`), либо `\begin{lstlisting}[breaklines=true,basicstyle=\ttfamily\small]` |
| p1/main.log:574 | `p1/main.tex:533` (`make p1_manifest # rebuild MANIFEST (sha256 …)`) | **128.74pt** | то же | тот же фикс |
| p1/main.log:592 | `p1/main.tex:551` (itemize «Audit artifacts», цепочка `\texttt{audits/parent\_x4\_d1\_overlap\_impact.\{py,json,log\}}`) | **36.24pt** | длинные `\texttt`-пути без точек переноса | Заменить пути на `\path|audits/parent_x4_d1_overlap_impact.{py,json,log}|` (пакет `url` уже подключён, `\path` допускает разрывы), либо вставить `\allowbreak` после `/` и `\_` |
| p2/main.log:472 | `p2/main.tex:324` (verdict-таблица, ячейка `\textbf{INCONCLUSIVE}`) | **6.03pt** | колонки `llll`, жирное слово шире естественной ширины | Колонку verdict сделать `p{2.6cm}` с `\raggedright`, либо `\small` таблицу, либо сократить ячейку до `INCONCL.\ (NO-GO)` с расшифровкой в caption |

Ниже порога 5pt (P2, косметика): p2/main.log:467 → `p2/main.tex:143` (`train\_g0v2.py:103`, 4.90pt — `\path` или `\allowbreak` после `\_`); p2/main.log:495 → `p2/main.tex:399` (заголовок `Configuration` в minipage, 3.19pt — `\raggedright` уже стоит, достаточно `\small` в шапке).

Underfull hbox/vbox многочисленны, но это следствие raggedright-колонок pandoc и не блокируют сабмит.

## 2. Abstract (TMLR) — P0 (F2)

- `p1/main.tex:77` и `p2/main.tex:74`: `\subsection{Abstract}\label{abstract}` — abstract набран как нумерованный подраздел «0.1 Abstract» на всю ширину текста. `tmlr.sty:136` определяет `\renewenvironment{abstract}` (центрированный заголовок + суженный блок) — он **не используется**. Подтверждено рендером стр. 1 обеих бумаг.
- `p3/main.tex:48–52`: `\begin{abstract}\end{abstract}` **пустой**, сразу за ним `\subsection{Abstract}` с реальным текстом. На стр. 1 висят два заголовка Abstract, первый пустой.
- Корневая причина: `build_latex.py:90` ищет `\\section\{Abstract\}`, а pandoc выдаёт `\subsection{Abstract}` (см. F1) → regex не матчится, `abstract=""`. Для TMLR-ветки (`build()`, строки 158–166) извлечение abstract не реализовано вовсе.
- **Фикс**: в `build_latex.py` (обе ветки) искать `\\(?:sub)?section\{Abstract\}\n(.*?)(?=\\(?:sub)?section\{)`, вырезать блок и вставить `\begin{abstract}…\end{abstract}` сразу после `\maketitle`. Для p1/p2 добавить это в `build()` перед сборкой `main_tex` (строка 165).

## 3. Таблицы — P1 (F6)

Факты: p1 — 7 `longtable`, p2 — 10, p3 — 2. Все обёрнуты `{\def\LTcaptype{none}…}` (pandoc), т.е. **без `\caption` и `\label`**; номера и подписи набраны вручную в тексте (`p1/main.tex:207,227,258,294,434` — `\emph{Table 1. …}`; `p2/main.tex:208,237,262` — `\textbf{Table 1.}`; p3 аналогично). Ни одного `\ref{tab…}` в текстах нет.

- **P1**: ручная нумерация разъедется при любой вставке/перестановке таблицы; нет кликабельных ссылок. Фикс: короткие таблицы (все ≤15 строк, ни одна реально не разрывается между страницами по необходимости) перевести в `table[tbp]` + `tabular` + `\caption{…}\label{tab:…}`, ссылки `\Table~\ref{…}` → `Table~\ref{…}`. Для p1 Table 1 (`p1/main.tex:179`) длинные подписи-пояснения вынести из `\emph`-абзаца в caption или в текст под таблицей.
- **P1**: decimal alignment отсутствует — все числовые колонки `l` или `>{\raggedright}p{…}` (напр. `p1/main.tex:179–184`, `p3/main.tex:79` `lllll`). Знаки `+/$-$` и разряды не выровнены. Фикс: `\usepackage{siunitx}`, числовые колонки `S[table-format=+1.3]` (для CI-интервалов — `S[table-format=+1.3]@{, }S[…]` или `c` с ручным набором), `%`-колонки — `S[table-format=2.1]` + `\%` в шапке.
- **P2**: booktabs подключён и `\toprule/\midrule/\bottomrule` реально используются (providecommand-фолбэки в преамбуле не активируются — booktabs грузится раньше). Но `\midrule` стоит только под шапкой; группы строк (напр. per-domain блоки) не разделены — добавить `\midrule` между логическими группами.
- **P2**: pandoc-шапки `\begin{minipage}[b]{\linewidth}\raggedright … \end{minipage}` внутри `p`-колонок — рабочий, но многословный паттерн; при переводе в `tabular` заменить на обычные ячейки с `\makecell` или `p{}`.
- `table*` не нужен: все три стиля — одноколоночные.
- longtable-разрывы: `\endhead` без `\endfirsthead` (pandoc-дефолт) допустим, но при переводе в `table` вопрос снимается. Если оставлять longtable — добавить `\caption` в первый head и `\endfirsthead`.

## 4. Фигуры (p1) — P1 (F7)

- `p1/main.tex:570–616`: все 7 float'ов appended в конец тела (после `\rule` на строке 566, перед `\bibliography` на 620) со спецификатором `[ht]`. Фактический рендер: References — стр. 18, фигуры — стр. 19–22, т.е. **все фигуры после списка литературы**, в 10+ страницах от обсуждения. Это провал композиции для ревьюера.
- **Фикс**: перенести каждый `\begin{figure}` к месту первого упоминания (Fig1/2 → §3.1, `p1/main.tex:176+`; Fig3 → §3.2/arms `:269+`; Fig4/5 → §3.5 X7 `:397+`; Fig6 → §3.6 X8; Fig7 → X2 ts), спецификатор `[tbp]` (или `[t]`), в `build_latex.py:147–153` заменить генерацию «в конец» на вставку по маркерам FIGMAP.
- **Captions**: `\caption{D1 per-seed forest (prices)}` (`build_latex.py:24–31`) — телеграфные фрагменты без точки, без описания осей/условий/источника. TMLR-практика: самодостаточное предложение + источник данных. Пример: `\caption{Per-seed Pearson $r$ between $V_{\mathrm{old}}$ and clipped correctness on D1 (real prices); bars are 95\% task-bootstrap CIs, five data-split seeds. Source: \texttt{results/p1/replication.json}.}`
- **Не включены 3 из 10 PDF**: в `p1/figures/` лежат `fig2_D1_pertools.pdf`, `fig2_D2_pertools.pdf`, `fig3_D1_arms.pdf`, но FIGMAP их не содержит; при этом текст (`p1/main.tex:227` и др.) ссылается на «Figure 1/3» хардкодом, а per-tool таблица 3 обсуждает per-tool фигуры. Решить: либо добавить float'ы, либо убрать упоминания; синхронизировать нумерацию «Figures 1–7» в evidence-блоке (`p1/main.tex:75`) с реальными `\label`/`\ref`.
- В тексте нет ни одного `\ref{fig:…}` — все упоминания «Figure N» хардкод (grep `ref{fig` = 0). Заменить на `Figure~\ref{fig:fig1d1}` и т.д.

## 5. Шрифты / microtype — P1 (F8) + P2 (F10)

- **p3 (P1)**: лог фиксирует `Font shape TU/ptm/m/n undefined → TU/lmr/m/n` (и `sc`, `b/n`, `it` — все fallback). `\usepackage{iclr2026_conference,times}` (`p3/main.tex:3`) под XeTeX (tectonic) не работает: `times` задаёт `ptm` без TU-метрики. Тело набрано Latin Modern, математика — CM (`T1/cmr` в логе), т.е. официальный Times-вид ICLR **не достигнут**, плюс смешение гарнитур. Визуально подтверждено (стр. 1 — LM, не Times).
  **Фикс** (проверить сборкой): убрать `times`, добавить `\usepackage{fontspec}\setmainfont{TeX Gyre Termes}\setsansfont{TeX Gyre Heros}\setmonofont{TeX Gyre Cursor}` и `\usepackage{unicode-math}\setmathfont{TeX Gyre Termes Math}`; либо `newtxtext,newtxmath` (совместимы с XeTeX в tectonic, но проверить math-глифы). После фикса сверить метрику: ICLR-стиль рассчитан на Times, возможен сдвиг вёрстки/страниц.
- **p1/p2 (P2)**: TMLR-шаблон сам по себе LM (`tmlr.sty:17` только `fontenc T1`) — это легитимно. Но в логе p1 смешаны `T1/lmr` (текст) и `T1/cmr` (часть математики/символов amssymb): под XeTeX рекомендуется `\usepackage{unicode-math}` с LM Math либо явный `\usepackage{lmodern}`-эквивалент через fontspec для единообразия.
- **microtype (P2)**: не подключён ни в одной бумаге (grep = 0). Добавить `\usepackage{microtype}` — под XeTeX работает protrusion (без expansion), этого достаточно чтобы убрать часть мелких overfull и улучшить серый цвет полосы. Заодно может снять p2-боксы 4.9/3.19pt.
- `\texttt`- шрифт: `T1/lmtt/bx/n` недоступен → подмена на `b` (p1 log) — безвредно, чинится lmodern/fontspec-унификацией.

## 6. Page budget — P1 (F9) для p1

Фактические страницы (свежие PDF): **p1 — 22**, **p2 — 12**, **p3 — 5**.

- **p1**: main text (§1–7, включая «6. Adversarial appendix (summary)» `p1/main.tex:503` и «7. Reproducibility» `:525`) занимает стр. 1–17; пустые References — 18; фигуры — 19–22. TMLR не имеет жёсткого лимита, но рекомендует ~12 страниц основного текста. 17 страниц — существенно выше. **Фикс**: §6 (adversarial appendix, ~2 стр.) и детализацию §7 вынести в настоящий `\appendix` ПОСЛЕ References; per-seed таблицы 2–3 (`p1/main.tex:212,242`) — кандидаты в appendix; целевой main text ≤12. Инвентаризация «что считается»: у TMLR в лимит-рекомендацию входит основной текст до References; appendix/refs не считаются.
- **p2**: 12 страниц всего, main text ~11 + пустые refs — в рекомендации укладывается; после наполнения bib (~1 стр.) останется ≤13 total — приемлемо. P2-замечание: §4 (tabular artifact check, стр. 7–11) перегружен таблицами — часть в appendix.
- **p3**: 5 страниц (4 текста + 1 refs) ≤ 8 ICBINB excl. refs — **compliant**, запас 3+ страницы. После фикса Times-метрики число страниц может измениться — перепроверить.

## 7. Библиография — P0 (F4)

Все три `.bib` — одна строка-комментарий `% placeholder`. Логи: `Package natbib Warning: Empty 'thebibliography' environment` во всех трёх. «References» печатается пустым заголовком (p1 стр. 18, p2 стр. 12, p3 стр. 5).

- **p1**: цитаты набраны inline-текстом «(Lightman et al.~2023, arXiv:2305.20050)» и т.п. Нужно ≥17 записей: 16 уникальных arXiv id (1706.04599, 2107.07511, 2202.02450, 2202.13415, 2302.04761, 2305.15334, 2305.20050, 2310.12963, 2312.08935, 2406.18665, 2407.14503, 2408.15240, 2504.16828, 2605.07112, 2608.21683, 2610.17824) + Godahewa et al. 2021 (Monash archive, упомянут `p1/main.tex:397` без ключа).
- **p2**: минимум arXiv:2207.01848 + Pineau et al. (NeurIPS reproducibility checklist, `p2/main.tex:532`) + прочее по §5 Related work.
- **p3**: **в теле нет ни одной цитаты** (grep `et al|arXiv|cite` = 0). Для ICBINB это P0: Related work обязан позиционировать negative result (минимум: PRM/ORM — Lightman/Wang, routing — RouteLLM/Switchcraft, companion-позиционирование без раскрытия авторства). Добавить абзац related work + 5–8 записей.
- **Требуемая структура**: natbib author-year (`tmlr.bst`, `iclr2026_conference.bst` уже на месте). Записи `@misc{lightman2023verify, author={…}, title={…}, year={2023}, eprint={2305.20050}, archivePrefix={arXiv}, primaryClass={cs.CL}}` (для опубликованных — `@inproceedings` с booktitle: GenRM — ICLR 2025, Gupta\&Joshi — AISSA 2026, и т.д. — верифицировать venue по метке `[verified]` в драфте). В тексте заменить inline-цитаты на `\citep{…}`/`\citet{…}`. Маркеры `{[}verified{]}`/`{[}snippet{]}` — рабочие пометки аудита, **удалить из сабмит-версии** (сейчас они видны в PDF, напр. `p1/main.tex:450–466`).
- Камера-ready: `\bibliographystyle{tmlr}` / `{iclr2026_conference}` уже корректны (`p1/main.tex:620`, p3 аналогично).

## 8. Double-blind (p3) — в целом OK, P2-замечания

- Author block: стиль сам печатает «Anonymous authors / Paper under double-blind review» (`p3/iclr2026_conference.sty:95–100`), `\iclrfinalcopy` закомментирован (`p3/main.tex:11`) — **корректно**, подтверждено рендером.
- Identity-скан `p3/main.tex` (repo-name/author-surname/author-given-name/github/@example/MacBook/Apple//Users/): утечек имён, путей, репозитория **нет**. `p3/main.tex:156`: репо названо «anonymized for review; released with the camera-ready» — корректная формулировка. Hardware «MPS/CPU» — обезличенное указание класса устройства, допустимо.
- **P2**: `p3/main.tex:156` seed 20261117 и имена файлов (`g8_preds.json`, `p3_results.json`) — сами по себе не деанонимизируют, но при anonymous-репо ссылки должны вести на анонимный архив (OpenReview supp / anonymous.4open.science), не на именной GitHub.
- **P2 (F13)**: header «Under review as a workshop paper at ICLR 2026» (`iclr2026_conference.sty:95`) при цели ICBINB@ICLR **2027**.Known limitation конвейера (комментарий `build_latex.py:85–86`); перед сабмитом обновить строку хедера/стиль по CFP 2027.
- Смежное (F12, p1): `p1/main.tex:74` печатает имя репозитория `lqm-evidence` до abstract; для TMLR double-blind это потенциальный identity-канал (репо гуглится). Заменить на «anonymous evidence repository (supplementary material)» до acceptance.

## 9. Pandoc-артефакты — P0 (F1, F3) + P2 (F11)

- **F1 (P0) — иерархия заголовков**: во всех трёх `main.tex` **ноль `\section`**; top-level разделы — `\subsection` (p1:8, p2:8, p3:6), подразделы — `\subsubsection`. Рендер: «**0.2 1. Introduction**», «0.3 2. Setup», «0.4.3 3.3. Tabular» — двойная нумерация (LaTeX-счётчик + ручной номер из markdown). Подтверждено текстовым слоем PDF.
  **Фикс** в `build_latex.py:140`: добавить pandoc-флаг `--shift-heading-level-by=-1` (## → `\section`), затем regex-очистка ручных номеров: `re.sub(r'\\(section|subsection)\{(?:\d+\.)+\d*\.?\s*', r'\\\1{', b)`; «Abstract» обрабатывать до сдвига (F2). `\label` оставить. Это чинит и нумерацию «0.1 Abstract», и двойные номера сразу во всех трёх.
- **F3 (P0) — `§` → `ğ`**: `p1/main.tex` содержит 57 сырых Unicode `§` (p2/p3 — 0). Под tectonic (XeTeX) с `T1` fontenc код U+00A7 попадает в слот 0xA7 T1-шрифта, где живёт `ğ`. В PDF все cross-reference печатаются как «ğ3.3», «ğ5 item 10» — проверено визуально и pypdf (стр. 2–18). **Фикс**: в `build_latex.py` UNICODE-таблицу (строка 39+) добавить `("§", "\\S{}")`; до пересборки — `sed`-эквивалентная замена в теле. Альтернатива: полный переход на fontspec/TU (тогда сырой § корректен), но `\S{}` надёжнее при любом движке.
- **tightlist**: `\tightlist` вычищен (`build_latex.py:143`), остатков нет — OK.
- **Stray markdown `---` (P2)**: `p1/main.tex:566` — `\begin{center}\rule{0.5\linewidth}{0.5pt}\end{center}` (горизонтальная линейка из markdown hr) висит между Reproducibility и фигурами. Удалить (и убрать `---` из драфта или фильтровать в конвейере).
- **Экранирование (P2, косметика)**: `{[}…{]}`, `\textbar{}`, `\textless{}`, `\textgreater{}`, `\textasciitilde` — рендерятся корректно, но `\textbar $|\Delta|$` вне math даёт неконсистентные пробелы; для |Δ| использовать `$|\Delta|$`. `\{py,json,log\}` в `\texttt` — ок.
- **Raw `_` в `\label`** (`p2/main.tex:287` `…joint_big-and-joint_eq_cf`) — работает, но с hyperref возможны токенизационные предупреждения; нормализовать в `-`.
- **F12 (P2)**: порядок на стр. 1 p1 — title → authors → **Evidence repository/Figures блок** (`p1/main.tex:74–75`) → abstract. Служебный блок должен идти после abstract (лучше — в §7 Reproducibility).
- **F14 (P2)**: `p1/main.tex:23` `\author{…anonymous@example.com … Affiliation TBD}` — в submission-режиме tmlr.sty его скрывает (проверено: рендер «Anonymous authors»), но к camera-ready нужен реальный блок + `\month`/`\year` (строки 30–31) + openreview id (строка 33, сейчас `XXXX`).
- Ethics statement: ни в одной бумаге нет секции Ethics/Broader Impact. TMLR — «required if relevant»: для p1 (крипто-данные, трейдинг-контекст) рекомендуется короткий абзац об отсутствии финансовых рекомендаций и о синтетических/публичных данных; не блокирует, P2.

## Порядок исправления (рекомендация)

1. `build_latex.py`: heading shift + strip ручных номеров (F1), abstract extraction для обеих веток (F2), `§→\S{}` (F3) — один проход чинит P0 во всех трёх.
2. Наполнить `.bib` + `\citep` (F4), убрать `[verified]`-маркеры.
3. Overfull-фиксы по таблице §1 (F5), таблицы → `table`+`tabular`+`siunitx` (F6).
4. p1: фигуры к местам обсуждения + полные captions (F7), сокращение main text до ~12 стр. (F9).
5. p3: fontspec/Termes вместо `times` (F8), related work, пересборка и повторный page-count.
6. Косметика: microtype, stray rule, evidence-блок, anonymize repo name (F10–F12).

Каждый шаг — пересборка `tectonic --keep-logs` и повторный grep `Overfull|Warning` + сверка числа страниц.

*Артефакты проверки (вне репозитория):* `~/.hermes/cache/scratch/w2/{p1_build.txt, p1_head.png, p1_glyph.png, p3_head.png, p1_refs.png, p1_figs.png}`. Логи в репозитории: `paper/latex/p{1,2,3}/main.log` (build artifacts, разрешены задачей).
