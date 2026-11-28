# План публичного релиза P1/P2/P3: Zenodo / Hugging Face / arXiv

Дата: 2026-11-20. Статус: подготовка, НИЧЕГО не опубликовано. Все платформенные правила ниже —
из первоисточников (help.zenodo.org, info.arxiv.org, blog.arxiv.org, huggingface.co/docs),
проверены 2026-11-20; ledger: `~/.hermes/cache/scratch/pub_ledger.json` (S1–S11).

## 0. Текущая готовность артефактов

- `~/lqm-evidence/` HEAD `68c9043`, дерево чистое; MANIFEST 330/330 (sha256), claim ledger 13/13.
- P1 EN v0.4.6 (`paper/P1-draft.md`), P2 EN/RU v0.4.4, P3 EN v0.4.3 (2664 слова) / RU v0.4.2.
- Vault `LQM-Research/publications/` синхронизирован (7/7 hash-verified).
- НЕ готово: LaTeX (TMLR для P1/P2, шаблон ICBINB для P3), авторский блок, лицензии,
  метаданные депозитов, HF-карточки, `make reproduce` после финальных правок (не перезапускался).

> **Обновление 2026-11-29 (коммиты `0360089`, `5acae9a`, `d4193aa`).** Этот пункт
> закрыт частично: LaTeX собран (P1 24 стр., P2 14, P3 5; 0 ошибок), лицензии
> Apache-2.0 + CC BY 4.0 созданы, `DATA-SOURCES.md` / `CITATION.cff` /
> `.zenodo.json` / HF-карточки готовы, ethics statements добавлены,
> анонимный supplementary собран (57.1 MB) и `make reproduce` из чистой
> распаковки — exit 0. MANIFEST 509 all OK.
>
> **Поправка по площадке:** TMLR — **DOUBLE-BLIND** (verified
> `jmlr.org/tmlr/author-guide.html`), анонимизации подлежит и supplementary.
> Сабмит-сборка анонимна; именованные копии строятся `build_latex.py --preprint`.
>
> **Актуальный операционный документ:** `planning/RELEASE-accounts-instruction.md`
> (что завести пользователю + три ловушки платформ). Этот файл — исторический
> план площадок, цифры выше отражают состояние на момент его написания.

## 1. Zenodo — DOI для evidence-репозитория (первый шаг)

Факты [S1, S2, S11]:
- Регистрация: ORCID / GitHub / локальный аккаунт; подтверждение email ОБЯЗАТЕЛЬНО до первого upload.
- Лимиты upload: до 100 файлов, до 50 GB суммарно.
- DOI можно ЗАРЕЗЕРВИРОВАТЬ в черновике до публикации («Get a DOI now!») — вставить в PDF/статьи,
  потом опубликовать. Удаление черновика аннулирует зарезервированный DOI.
- GitHub-интеграция: профиль → GitHub → Sync now → toggle репозитория; каждый GitHub release
  автоматически архивируется и получает version DOI (+ concept DOI на все версии).
  Репозиторий должен быть ПУБЛИЧНЫМ (Zenodo видит только public).

Действия пользователя:
1. Создать аккаунт Zenodo (рекомендуется через GitHub — сразу даёт интеграцию; привязать ORCID).
2. Подтвердить email.
3. Решить: (а) ручной upload архива или (б) GitHub-интеграция (нужен публичный GitHub-репозиторий).

Действия ассистента (после решения):
- Собрать релизный архив (git archive тега v1.0.0; проверить размер/число файлов против лимитов).
- Подготовить `.zenodo.json` + `CITATION.cff` (title, creators — от пользователя, license, related
  identifiers, keywords, description).
- Черновик депозита с метаданными — заполняет пользователь или ассистент через UI по его команде;
  публикация — только по явному разрешению.

## 2. Hugging Face — аккаунт УЖЕ ЕСТЬ

Факты [S8, S9]:
- Paper page привязывается к arXiv ID: ссылка на arXiv abstract/PDF в README карточки repo →
  Hub извлекает arXiv ID и линкует статью (до 5 статей на repo). Без arXiv ID paper page не создать
  (ACL anthology пока не поддерживается; индексация вручную только по arXiv ID).
- Claim authorship: на paper page кликнуть своё имя → claim → подтверждение админами HF.
  Автоматчинг по email аккаунта HF.

Действия пользователя:
1. Создать write-токен (Settings → Access Tokens) — значение НЕ передавать в чат;
   положить в env/файл, ассистент проверяет только presence.
2. Сообщить namespace (username/org) и желаемые имена репозиториев.
3. Решить состав: dataset repo (данные Q0/P2-A/P3-пулов), model repo (если есть смысл —
   у нас верификаторы/политики, не классические модели; возможно достаточно dataset + один
  «evidence» repo), licenses.

Действия ассистента:
- Подготовить карточки README (dataset cards: описание, источники, лицензии, croissant-метаданные
  по необходимости), скрипты загрузки через `huggingface_hub` (наличие пакета проверить).
- Аудит лицензий данных ДО загрузки: UCI Beijing/Bike CC BY 4.0 (атрибуция), OpenML 531/195/505/549
  (лицензии не проверены — проверить на openml.org), синтетические пулы (наша лицензия).
- Загрузка — только после явного разрешения; верификация по URL каждого repo.

## 3. arXiv — самые жёсткие ворота, два новых правила

Факты [S3, S4, S5, S6, S7, S10]:
- Регистрация: аккаунт на arxiv.org; для первого сабмита нужен endorsement в категории.
- **С 21.01.2026** institutional email БОЛЬШЕ НЕ достаточен. Путь 1: institutional email
  И claimed authorship существующей arXiv-статьи в том же endorsement domain. Путь 2 (для
  независимых исследователей без институции): personal endorsement от established arXiv-автора
  того же domain (endorser = автор N статей за 3 мес–5 лет; код из endorsement request email,
  ≥1 положительный endorsement на категорию). Staff arXiv endorsement не выдаёт и не waive'ит.
- **С 31.10.2025 в CS**: review/survey и position papers принимаются ТОЛЬКО после acceptance
  в refereed venue с документацией успешного peer review. Без этого — likely rejected.
- Форматы: предпочтение (La)TeX; PDF из TeX/LaTeX НЕ принимается (нужен source); PDF-only
  допустим лишь если создан НЕ из TeX (Word/Docs), machine-readable, все шрифты embedded.
  Markdown не принимается — нужна конвертация в LaTeX или не-TeX PDF.
- Требования: авторство (не анонимно), полные references, ссылки на код/данные должны резолвиться
  в ПУБЛИЧНЫЙ репозиторий, 10–14pt, поля ≥1", без line numbers/watermarks.
- Расписание: сабмит до 14:00 ET → анонс ~20:00 ET.

Оценка применимости к нашим статьям (мнение ассистента, не правило платформы):
- P1 — оригинальное измерительное исследование (не survey/position), правило 31.10.2025 напрямую
  не применяется; но related-work-heavy framing требует осторожной подачи как original research.
- P2/P3 — оригинальные эмпирические результаты, то же.
- Категория: cs.LG (primary), cross-list stat.ML / cs.AI по содержанию.

Действия пользователя:
1. Зарегистрировать аккаунт arXiv.
2. Если есть институциональный email + прежние arXiv-статьи — привязать и claim ownership (путь 1).
3. Иначе — найти endorser'а в cs.LG (знакомый активный автор; можно искать через «Which authors of
   this paper are endorsers?» на abstract-страницах цитируемых нами статей). Это может занять
   недели — начать ЗАРАНЕЕ, параллельно с Zenodo/HF.
4. Выбрать лицензию сабмита (arXiv non-exclusive license vs CC BY и т.п. — решить при сабмите).

Действия ассистента:
- Конвертация P1/P2 EN в LaTeX (TMLR-стиль для журнала; для arXiv — тот же source), P3 — в шаблон
  ICBINB (шаблон/лимит страниц ещё не верифицирован — взять официальный, когда пользователь
  подтвердит воркшоп/год).
- Вставить author/affiliation блок (данные от пользователя), Zenodo DOI и HF ссылки в references
  (резолвятся публично — требование arXiv).
- Собрать .bbl, проверить компиляцию, figure-форматы (PDF/PNG для pdflatex).

## 4. Рекомендуемый порядок (обновлённый под HF-аккаунт)

1. **СЕЙЧАС, параллельно:** пользователь — Zenodo-аккаунт + arXiv-аккаунт + поиск endorser'а
   (самый длинный путь); ассистент — лицензии данных, метаданные, LaTeX-конвертация, HF-карточки (локально).
2. Zenodo: резерв DOI в черновике → вставить DOI в статьи → опубликовать депозит (по разрешению).
3. HF: загрузка dataset/evidence repos (по разрешению) — не зависит от arXiv.
4. arXiv: сабмит P1 (и/или P2, P3) после endorsement; ссылки на Zenodo/HF уже публичны.
5. HF paper pages + claim authorship — после появления arXiv ID.
6. TMLR (P1/P2) и ICBINB (P3) — journal/workflow отдельно, по решению пользователя.

## 5. Блокеры и открытые вопросы (к пользователю)

- Авторство/аффилиация/ORCID для всех трёх статей — только от пользователя.
- Есть ли институциональный email и прежние arXiv-публикации (путь 1 endorsement)?
- Публичный GitHub-репозиторий для Zenodo-интеграции — создавать или ручной upload?
- HF namespace/имена repos; write-токен (presence-only).
- Лицензии: код/данные (предложение: MIT или Apache-2.0 для кода, CC BY 4.0 для синтетики —
  требует решения пользователя).
- Целевой ICBINB-воркшоп/год для P3 (шаблон и дедлайн не верифицированы).
- TMLR — подтверждение площадки для P1/P2.

## Источники (проверены 2026-11-20, web_extract первоисточников)

- S1 https://help.zenodo.org/docs/get-started/create-an-account/
- S2 https://help.zenodo.org/docs/deposit/create-new-upload/
- S3 https://blog.arxiv.org/2026/01/21/attention-authors-updated-endorsement-policy/
- S4 https://info.arxiv.org/help/registerhelp.html
- S5 https://info.arxiv.org/help/endorsement.html
- S6 https://info.arxiv.org/help/submit/index.html
- S7 https://info.arxiv.org/help/policies/format_requirements.html
- S8 https://huggingface.co/docs/hub/en/paper-pages
- S9 https://huggingface.co/docs/hub/repositories-getting-started
- S10 https://blog.arxiv.org/2025/10/31/attention-authors-updated-practice-for-review-articles-and-position-papers-in-arxiv-cs-category/
- S11 https://help.zenodo.org/docs/github/enable-repository/
