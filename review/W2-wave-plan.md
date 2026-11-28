# Wave W2 (2026-11-28) — мультидисциплинарный пересмотр всех составляющих

Модель детей: qwen4-max (шлюз qwencloud/alibaba; директива 24.11: OpenAI только по явной команде — команда не давалась).
Графические модели (verified probe): qwen-image-3.0-pro, wan2.7-image-pro — работают через /chat/completions, content=[{"text":...}], ответ output.choices[0].message.content[0].image (URL PNG).
Политика графики: научные data-фигуры — ТОЛЬКО детерминированный рендер из shipped JSON (matplotlib/SVG); генеративные модели — только декоративные концепты (обложка/тизер), числа не генерируются никогда.

## Домены и дети
| Ребёнок | Домен | Модель | Артефакты | Отчёт |
|---|---|---|---|---|
| w2-visual | научная визуализация / инфодизайн | qwen4-max | 10 SVG P1 (PNG-рендеры), P2/P3 таблицы | review/W2-visual-design.md |
| w2-typeset | типографика / LaTeX-вёрстка | qwen4-max | p1/p2/p3 main.tex+PDF логи | review/W2-typesetting.md |
| w2-statviz | статистическая графика (forest/CI) | qwen4-max | fig1/3/4 + claim_ledger + JSON | review/W2-stat-viz.md |
| w2-method | методология / границы claim | deepseek-v4-pro | P1/P2/P3 EN + arbitration | review/W2-methodology.md |
| w2-redteam | red-team framing / over-claim | glm-5.3 | P1/P2/P3 EN | review/W2-redteam.md |
| w2-editor | научный редактор EN / venue-fit | qwen3.8-max | P1/P2/P3 EN + ICBINB facts | review/W2-editorial.md |

## Правила детям
- Только чтение+свой отчёт; НЕ менять статьи/данные/конфиг.
- Каждый finding: severity (P0/P1/P2), файл:строка, конкретная правка. Числа сверять с shipped JSON, не доверять тексту.
- Отчёт EN или RU, без CJK. Self-report — не факт: parent перепроверяет P0/P1 перед применением.

## Статус
- [ ] spawn
- [ ] reports in
- [ ] parent verification
- [ ] graphics redesign
- [ ] arbitration + commit