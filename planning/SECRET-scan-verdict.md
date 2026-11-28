# Secret-scan перед публичным GitHub — вердикт (2026-11-29)

## 1. Сканы живых секретов

Паттерны: `sk-[A-Za-z0-9]{16,}`, `ghp_…{20,}`, `gho_…{20,}`, `hf_…{20,}`,
`AKIA[0-9A-Z]{16}`, `-----BEGIN … PRIVATE KEY`.

Результат по всему трекаемому дереву: **0 совпадений** (exit 1 / пусто).

## 2. Разобранные «подозрительные» совпадения — все false positives

Ранний широкий скан ловил короткие префиксы `sk-…`. Проверен контекст каждого:

| Файл | Токен | Реальный контекст | Вердикт |
|---|---|---|---|
| `audits/parent_revision_X1_X3.md` | `sk-con` | «…извлекает… **task-con**ditioned…» — обрывок русского/англ. слова | FP |
| `audits/parent_revision_X1_X3.md` | `sk-fea` | «…из **task-fea**tures…» | FP |
| `audits/parent_revision_X1_X3.md` | `sk-lev` | «…на 98% **task-lev**el lookup…» | FP |
| `audits/glm53_1_scripts/html_2605.07112.html` | `sk-awa` | «…ri**sk-awa**re fallback…» | FP |
| то же | `sk-ico` | `<link rel="mask-icon" …>` — HTML-атрибут | FP |
| то же | `sk-lev` | «…ta**sk-lev**el success…» | FP |
| то же | `sk-spe` | «…ta**sk-spe**cific representation…» | FP |
| то же | `api_key` | листинг из чужой статьи: `pega:{api_key,` — **имя поля**, значения нет | FP |
| то же | `Secret` | «…email subject to “Secret Santa RSVP.”» — текст бенчмарка | FP |

Ни одного значения ключа/токена в дереве нет. HTML — это сохранённая страница
arXiv-статьи (корпус для аудита), в ней имена полей API без значений.

## 3. Идентификаторы автора

Скан `sergeiklishin|Ahilles|Klishin` по трекаемому дереву даёт совпадения только
в файлах, где они уместны и предназначены для публичного релиза:
`.zenodo.json`, `CITATION.cff`, `LICENSE`, `LICENSE-DATA`, `paper/authors.json`,
`tools/build_supplementary.py` (сам regex).

**Статьи (`paper/*.md`) — чистые.** В анонимный supplementary author-naming
метаданные не попадают, лицензии упаковываются с заменой copyright на
«The Authors (identity withheld for review)». Проверено сканом **внутри zip**:
0 совпадений.

## 4. Что остаётся вне файлов

История коммитов содержит `Ahilles583 <131583131+Ahilles583@users.noreply.github.com>`.
Это не секрет, но деанонимизирует repo. Решение — за пользователем
(см. `RELEASE-accounts-instruction.md` §1). Историю не переписывали: SHA уже
зафиксированы в vault и review-документах.

## Вердикт

**Блокер «secret-scan перед публичным push» снят.** Живых секретов нет,
ложные срабатывания разобраны по контексту.