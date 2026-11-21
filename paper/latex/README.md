# LaTeX-скелеты для arXiv/TMLR (статус 2026-11-20)

## P1 — ГОТОВ (skeleton)
- `p1/main.tex` — официальный шаблон TMLR (`tmlr-style-file-main`, github.com/JmlrOrg/tmlr-style-file, скачан 2026-11-20) + тело из `paper/P1-draft.md` v0.4.6 через pandoc 3.14.
- `p1/main.pdf` — **компилируется: tectonic 0.17.0, 22 страницы, 0 errors, 0 missing characters** (проверено 2026-11-20).
- 7 фигур SVG → PDF (`p1/figures/`, cairosvg 2.9.1 + brew cairo).
- Авторский блок — **PLACEHOLDER** (Anonymous/Affiliation TBD): имена/аффилиации/ORCID даёт пользователь.
- `p1.bib` — placeholder: библиография пока не конвертирована (цитаты в markdown-теле текстовые).

### Пересборка
```bash
cd ~/lqm-evidence
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib \
  /Users/sergeiklishin/lqm-prototype/.venv/bin/python paper/latex/build_latex.py all
cd paper/latex/p1 && tectonic main.tex
```
Конвертер идемпотентен (`build_latex.py [p1|p2|all]`): читает markdown-черновик, strips HTML-комментарии/Status-footer, pandoc → LaTeX, чинит `\tightlist`, longtable-преамбулу (booktabs/longtable/array/calc/graphicx), Unicode → math-команды (−, Δ, ≥, ≤, ≈, ×, →, ±, ∈, ⇒, x̄ → \bar{x} и др.).

### Остаточные задачи до сабмита (не skeleton)
1. Библиография: собрать `p1.bib` из текстовых ссылок (arXiv ID верифицировать по одному).
2. Abstract вынести в `\begin{abstract}` TMLR (сейчас — секция в теле).
3. Placement фигур: сейчас floats в конце документа; расставить по местам упоминания (`fig:fig1d1` и т.д.).
4. 10 Overfull hbox (косметика, широкие таблицы/URL) — поправить при финальной вёрстке.
5. Авторский блок, acknowledgements, ethics statement (TMLR требует).
6. PDF version warning (1.7 vs 1.5) — cairosvg; для arXiv не критично, при финале переконвертировать.

## P2 — ГОТОВ (skeleton)
- `p2/main.tex` — TMLR + тело из `paper/P2-draft-en.md` v0.4.4 (version-banner blockquotes вырезаны).
- `p2/main.pdf` — **компилируется: 12 страниц, 0 errors, 0 missing characters** (2026-11-21).
- Фигур нет (табличный документ). Авторский блок — placeholder; `p2.bib` — placeholder.
- Код-блоки (make reproduce и т.п.) рендерятся как verbatim в shaded-рамке (pandoc highlighting tokens определены no-op).

## P3 — TODO
Шаблон ICBINB уточняется (год/воркшоп — вопрос пользователю); пока не начат.

## Инструменты (установлены 2026-11-20, brew/uv)
- tectonic 0.17.0 (`/opt/homebrew/bin/tectonic`) — self-contained TeX, bundle скачан.
- pandoc 3.14 (`/opt/homebrew/bin/pandoc`).
- cairosvg 2.9.1 в `~/lqm-prototype/.venv` + `brew install cairo` (нужен `DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib`).
