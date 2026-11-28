# Graphics concepts (декоративные тизеры) — 2026-11-28

Генеративные модели шлюза (verified probe 28.11): `qwen-image-3.0-pro`, `wan2.7-image-pro`.
API: POST /compatible-mode/v1/chat/completions, `content=[{"text": prompt}]` → `output.choices[0].message.content[0].image` (PNG URL, ~2K). Клиент: `~/.hermes/cache/scratch/img_gen.py`.

## Политика (обязательна)
- **Научные data-фигуры — только детерминированный рендер из shipped JSON** (matplotlib/SVG, `make p1_figures`). Генеративные модели НЕ рисуют данные, оси, числа — никогда.
- Генеративные модели — только декоративные концепты: тизер/обложка для HF paper page, репо README, презентаций. В LaTeX-статьи не входят (double-blind + научная строгость).
- Промпт всегда содержит "no text, no letters, no numbers" — иначе модель вставляет случайные подписи.

## Сравнение моделей (4 пробных генерации, parent-vision)
| Модель | Плюсы | Минусы | Вердикт |
|---|---|---|---|
| qwen-image-3.0-pro | чистый flat-vector, палитра соблюдена, НЕТ текста при запрете, 16:9 | — | **выбрана для тизеров** |
| wan2.7-image-pro | выразительная метафора | вопреки "no text" вставила надписи FREE/DOWN/CHEAP/#4C72B0 (утечка hex из промпта!), квадрат 1:1 | отклонена для чистых тизеров |

## Файлы
- `teaser_p1_inversion.png` — весы: gauge (verifier score) перевешивает облако forecast-error → метафора инверсии. Палитра #4C72B0/#DD8452.
- `teaser_p3_routing.png` — развилка: дешёвый малый gear vs дорогой большой gear+coins → cost-aware routing. Та же палитра.

Статус: концепты готовы; финальное применение (HF/README) — после релизных решений пользователя. Наружу не публиковать.