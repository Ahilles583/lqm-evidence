# Релиз LQM: аккаунты и шаги (2026-11-29)

Разрешение на публикацию получено. Здесь — только то, что требует **вашего**
аккаунта или решения. Локальная подготовка уже сделана и проверена (§0).

Порядок: **GitHub → Zenodo (DOI) → HF → сабмиты → arXiv**.
DOI нужен до сабмита, чтобы вписать его в camera-ready; arXiv — последним,
потому что без institutional email нужен endorser (ждать до недели).

---

## 0. Что уже готово (проверено, не требует вас)

| Артефакт | Статус |
|---|---|
| `LICENSE` Apache-2.0 (код), `LICENSE-DATA` CC BY 4.0 (данные) | созданы, copyright Sergei Klishin |
| `DATA-SOURCES.md` — атрибуция 12 внешних датасетов | все 12 разрешают редистрибуцию; Monash arXiv:2105.06643 verified |
| `CITATION.cff`, `.zenodo.json` | готовы, ждут URL репозитория и DOI |
| Портабельность путей | 76 файлов мигрированы; `make reproduce` PASS в свежем клоне по другому пути |
| Secret-scan трекаемого дерева | чисто (живых ключей нет) |
| Ethics statement в P1 и P2 | добавлен, PDF пересобраны |
| PDF | P1 24 стр., P2 14 стр., P3 5 стр.; 0 ошибок, 0 Overfull, CJK/кириллица 0 |
| Анонимный supplementary | 57.1 MB (< лимита 100 MB), 434 файла, identity-scan внутри zip чистый |
| Воспроизводимость архива | распакован в чистый каталог → `make reproduce` **exit 0** |
| MANIFEST | 508 файлов, all OK |
| Cron ICBINB@ICLR 2027 | `5ce87ae619f0`, ежедневно 10:00 |

Коммиты: `0360089` (лицензии/портабельность/ethics), `5acae9a` (supplementary).

---

## 1. GitHub — аккаунт ЕСТЬ, нужно ваше «да» на публикацию

`gh` уже авторизован как **Ahilles583** (scopes: repo, workflow, read:org, gist).
Репозитория `lqm-evidence` на GitHub ещё нет — remote локально не настроен.

**Важно про анонимность.** TMLR — double-blind (verified
`jmlr.org/tmlr/author-guide.html`), ICBINB тоже. Публичный репозиторий под
аккаунтом Ahilles583 деанонимизирует работу, если рецензент найдёт его поиском.
Поэтому:

- в сабмит-версиях статей ссылки на репозиторий **уже убраны** («the link is
  withheld here to preserve double-blind review»);
- рецензентам отдаётся **анонимный zip** (57 MB) или **Zenodo anonymous view
  link** — не URL публичного repo;
- именованный препринт (`--preprint`) существует отдельно и в сабмит не идёт.

Это стандартная практика TMLR: именованный препринт допустим, сабмит анонимен.
Риск «рецензент загуглит название» остаётся — он неустраним при любом публичном
архиве, и TMLR его прямо допускает.

**Что решить вам (одно из двух):**

- **A (рекомендую):** публикую `Ahilles583/lqm-evidence` как **public**. Плюсы:
  Zenodo-интеграция работает сразу, DOI постоянный, HF-карточки ссылаются на
  живой repo. Минус: имя аккаунта видно.
- **B:** сначала **private** repo, публичным делаю после acceptance.
  ⚠️ Проверено: **Zenodo имеет доступ только к public репозиториям**
  (`docs.github.com/.../referencing-and-citing-content`), поэтому при B
  выбранная вами GitHub-интеграция **не заработает** — DOI придётся получать
  ручной загрузкой архива в Zenodo. Это противоречит вашему выбору интеграции,
  поэтому рекомендую A.

**Ещё один вопрос:** в истории коммитов автор `Ahilles583
<131583131+Ahilles583@users.noreply.github.com>`. Оставить как есть (вариант A)
или переписать историю на нейтральное `LQM Research <lqm@local>`? Переписывание
изменит все SHA — а SHA уже вписаны в vault и review-документы, поэтому я этого
**не делал** и не советую без вашей явной команды.

**Мои действия после вашего «да, вариант A»:** создам repo, запушу, проверю
`gh repo view`, впишу URL в `CITATION.cff` / `.zenodo.json` / HF-карточки.

---

## 2. Zenodo — ЗАВЕСТИ (нужен для DOI)

Verified 2026-11-29: `help.zenodo.org/docs/github/enable-repository/`,
`.../github/describe-software/zenodo-json/`, `.../share/link-sharing/`,
`docs.github.com/.../referencing-and-citing-content`.

1. <https://zenodo.org/signup/> — **Sign up with GitHub** (тем же Ahilles583):
   регистрация автоматически линкует аккаунт. Подтвердить email.
2. **ORCID** — если ещё нет: <https://orcid.org/register> (2 минуты, бесплатно).
   Для Zenodo не обязателен, но нужен для профиля OpenReview и связывания
   публикаций. Рекомендую завести сразу.
3. В Zenodo: **profile menu → GitHub → Sync now** → найти `lqm-evidence` →
   **включить тумблер** [verified: точная последовательность].
4. ⚠️ **Zenodo видит только PUBLIC репозитории** [verified, GitHub docs].
   Это и есть причина, почему вариант B (private) ломает выбранную вами
   GitHub-интеграцию.
5. После этого я делаю **GitHub Release** (тег `v1.0.0`) → Zenodo автоматически
   создаёт депозит и **резервирует DOI**. Обработка может занять время
   (зависит от размера релиза — у нас ~226 MB).
6. ⚠️ **`.zenodo.json` имеет приоритет:** если в repo есть и `.zenodo.json`, и
   `CITATION.cff`, Zenodo берёт метаданные **только из `.zenodo.json`**, а
   `CITATION.cff` полностью игнорируется при GitHub-архивации [verified].
   Оба файла у нас есть — значит автор/ORCID/лицензия должны быть верны именно
   в `.zenodo.json`. Сейчас там `Klishin, Sergei` без ORCID и affiliation —
   обновлю, когда пришлёте данные (§6).
7. **Про анонимность — важная поправка.** Secret link в Zenodo
   (**Share → Links → Can preview draft**) даёт доступ к неопубликованному
   депозиту, но **сам по себе НЕ скрывает имя автора**. Для double-blind нужно,
   чтобы в creators записи стоял **«Anonymous»** — тогда рецензент видит
   анонимную запись [verified: UGent research tips, пример записи
   `doi.org/10.5281/zenodo.8029998`].

   **Практический вывод:** для рецензентов используем **анонимный zip**
   (57 MB, уже собран и проверен) — это самый надёжный путь. Zenodo-депозит
   с вашим именем создаём для публичного DOI, но в сабмит его не ссылаем.
   Если хотите именно Zenodo-ссылку в сабмите — нужен **отдельный анонимный
   депозит** с creators = «Anonymous»; это ручная загрузка, не GitHub-интеграция.

**От вас:** регистрация + тумблер repo + решение по депозиту. DOI пришлите мне —
впишу в `CITATION.cff`, `.zenodo.json`, статьи и HF-карточки. Сам DOI не выдумываю.

---

## 3. Hugging Face — аккаунт ЕСТЬ, нужен write-токен

Вы говорили, что аккаунт есть. Нужно:

1. **Namespace** — ваш username на HF (или организация). Пришлите его: имена
   репозиториев будут `<namespace>/lqm-evidence` и
   `<namespace>/lqm-synthetic-pools`.
2. **Write-токен**: <https://huggingface.co/settings/tokens> → New token →
   role **Write** (или fine-grained с правом записи в эти два repo).
   Токен положите в `~/.hermes/.env` как `HF_TOKEN=*** — **не присылайте
   его в чат**. Я работаю с ним presence-only и никогда не печатаю значение.
3. Создавать repo и загружать буду я (`huggingface_hub`), карточки уже написаны:
   `release/hf-evidence-card.md`, `release/hf-pools-card.md`.

**Что грузим:** evidence-repo (результаты, протоколы, ledger, MANIFEST) и
синтетические пулы. Лицензии: код Apache-2.0, данные CC BY 4.0 — в карточках
указано. Все 12 внешних датасетов редистрибуцию разрешают (аудит закрыт),
условие по Tecator — приложить permission note, он в архиве есть.

**Анонимность:** HF-репозитории под вашим namespace тоже деанонимизируют.
В сабмит их не ссылаем; рецензенту — анонимный zip / Zenodo anonymous link.

### 3a. R1 NC-компонент — ТРЕТИЙ HF repo + отдельный Zenodo deposit (решение (a), 2026-12-01)

По утверждённому варианту (a) (`protocols/R1-protocol.md` §9) крипто/onchain-
данные R1 выпускаются отдельным компонентом, НЕ в двух repo выше:

- HF dataset repo `<namespace>/lqm-r1-nc-data` с двумя подпапками:
  `binance/` — raw+derived под **CC BY-NC-SA 4.0** (Vision Terms v1.0 §2.4,
  attribution Binance Vision) и `coinmetrics/` — raw+derived под
  **CC BY-NC 4.0** (attribution Coin Metrics). В карточке — явный NC-баннер и
  запрет коммерческого использования данных и производных.
- Отдельный Zenodo deposit с теми же лицензиями per-folder; в основной
  CC-BY компонент эти файлы не класть. Blockchain.com — никогда не публиковать.
- Write-токен тот же (`HF_TOKEN`); дополнительных аккаунтов не требуется.
- Публикация компонента — только после явного «да» на релиз (как и весь §1–3);
  до этого NC-данные живут локально в `data/r1/` с provenance.

---

## 4. OpenReview — ЗАВЕСТИ (TMLR + ICBINB) — самый срочный шаг

Verified 2026-11-29 из первоисточников OpenReview:
`docs.openreview.net/getting-started/creating-an-openreview-profile/signing-up-for-openreview`,
`.../frequently-asked-questions/i-am-an-independent-researcher-how-do-i-sign-up`,
`.../creating-an-openreview-profile/expediting-profile-activation`.

1. <https://openreview.net/signup> — имя вводить как в публикациях, формат
   **First Last** → `Sergei Klishin`.
2. **Public email (Gmail и т.п.) → модерация до 2 недель** [verified]. Поэтому
   заводить **сегодня**. Если есть рабочий email с корпоративным доменом —
   OpenReview прямо рекомендует использовать его: это быстрее.
3. **Position = `Independent Researcher`** — при выборе OpenReview сам
   подставляет домен `independent-researcher.org` и блокирует поля Institution
   Domain / Institution Name. Ничего вводить вручную не нужно.
4. ⚠️ **Критично:** если в Career & Education History будет **только** запись
   «Independent Researcher», профиль **отклонят** с просьбой добавить ещё одну
   запись об институции [verified]. Обязательно добавьте прошлое образование
   (вуз, годы, степень) и/или прежние места работы — чем полнее история, тем
   быстрее активация. Не указывайте старую роль как текущую: это задерживает
   модерацию.
5. **Valid personal homepage обязателен** для быстрой активации: страница, где
   видны ваше имя, аффилиация и тот же email, что при регистрации. Подходит
   GitHub-профиль/страница, Google Scholar, личная страница. **Не подходит**
   лендинг компании и соцсеть под ником [verified].
   → Практически: сделайте на GitHub профиле README с именем Sergei Klishin,
   «Independent Researcher» и контактным email — это и будет homepage.
6. Заполнить ORCID, DBLP (если есть), импорт публикаций из ORCID поддерживается.
7. TMLR сабмитится через OpenReview: <https://openreview.net/group?id=TMLR>.
   P1 и P2 — **раздельные** сабмиты.
8. ICBINB@ICLR 2027 — сабмит через OpenReview воркшопа; группа появится после
   публикации CFP (cron `5ce87ae619f0` следит ежедневно).

**От вас:** регистрация + подтверждение email + полная история образования/
работы + homepage. Формы сабмита заполняю я, **финальный Submit — ваш**.

---

## 5. arXiv — ЗАВЕСТИ + найти endorser

Verified 2026-11-29: `info.arxiv.org/help/endorsement.html`.

Вы сказали: institutional email нет, прежних arXiv-публикаций нет. Значит
автоматическое endorsement не выдаётся — нужен **personal endorsement**.

1. <https://arxiv.org/user/register> — регистрация, подтвердить email.
2. **Начните сабмит и выберите категорию** (cs.LG) — система пришлёт на email
   письмо с **ссылкой для endorser'а**. Эту ссылку и отправляете кандидату
   [verified: «Start a new submission and select the category… Check your email
   for an endorsement request email»].
3. **Как найти endorser'а — механический способ из документации** [verified]:
   - откройте abstract-страницу статьи, которую мы цитируем;
   - внизу каждой abstract-страницы есть ссылка **«Which authors of this paper
     are endorsers?»** — она показывает, кто из авторов имеет право endorse;
   - email этого автора указан на той же странице под заголовком
     **Submission history**;
   - напишите ему письмо со ссылкой из шага 2. Можно приложить ORCID или
     копию препринта.
   → У нас в P1/P2 уже есть цитаты свежих arXiv-работ (TimesFM 2310.10688,
   FrugalGPT 2305.05176, TabPFN 2207.01848, Monash 2105.06643) — это готовые
   отправные точки. **Проверено 29.11:** ссылка `/auth/show-endorsers/<id>`
   существует на каждой из этих страниц, но сам список endorsers отдаётся
   **только после входа в arXiv** (без логина — HTTP 401). Поэтому список вы
   увидите сами после регистрации; я его собрать не могу.
4. arXiv прямо предупреждает: **массовая рассылка незнакомым авторам
   неуместна**. Лучше всего — человек, которого вы знаете лично и который
   разбирается в теме. Пишите адресно, 2–3 письма.
5. Одобрение занимает дни. Поэтому arXiv — **последний** шаг, TMLR от него
   не зависит.

**Важно про P1:** с 31.10.2025 arXiv CS принимает survey/position только после
peer-reviewed acceptance. P1 у нас фреймится как **original research**
(эмпирическое исследование с предрегистрацией), не position paper — это уже
учтено в тексте. Категории: **cs.LG** (primary), cross-list **stat.ML**.

**От вас:** регистрация + поиск endorser. Загрузку LaTeX-source делаю я
(arXiv не принимает Markdown), но Submit — ваш.

---

## 6. Авторский блок — нужны ваши данные

`paper/authors.json` сейчас: имя `Sergei Klishin`, аффилиация
`Independent Researcher`, email и ORCID = `null`.

Пришлите (или скажите «оставить так»):

1. **Порядок имени**: вы написали «Klishin Sergei». В статьях сейчас
   **Sergei Klishin** (given name first) — это стандарт для EN-публикаций.
   Подтвердите или скажу «Klishin Sergei» везде.
2. **Email** для корреспонденции (можно Gmail — TMLR это допускает).
3. **Аффилиация**: `Independent Researcher` — оставляем? Или указать город/
   организацию.
4. **ORCID** — после регистрации (§2).
5. **Соавторы** — есть ли кого добавить. Сейчас автор один.

Эти данные попадают **только** в preprint-версии и в публичные метаданные
(Zenodo/HF/CITATION.cff). Сабмит-версии остаются анонимными автоматически.

---

## 7. Что осталось сделать мне (не требует вас)

- Полноценные `p1.bib` / `p2.bib` с верификацией каждой записи (сейчас заглушки).
- Откат сжатия P3: 2515 слов → полнее, Related Work в тело (лимит ≤8 стр.
  позволяет; сейчас 5 стр.).
- Вынести часть P1 в Appendix (24 стр. — согласовано оставить, но разгрузить тело).
- Разобрать secret-scan false-positives в `audits/parent_revision_X1_X3.md` и
  `audits/glm53_1_scripts/html_2605.07112.html` (это обрывки слов `sk-con`,
  `sk-lev` и т.п., не ключи — но проверю контекст перед push).
- Дочистить остатки «29.11» в `planning/ICBINB-workshop-facts.md`
  (verified notification = **07.12.2026**).
- Синхронизировать vault `LQM-Research` с новыми EN-правками.

---

## 8. Короткий чек-лист «что завести»

| # | Сервис | Действие | Блокирует |
|---|---|---|---|
| 1 | **OpenReview** | зарегистрироваться, подтвердить email | сабмиты TMLR/ICBINB |
| 2 | **ORCID** | зарегистрироваться (2 мин) | профиль, Zenodo |
| 3 | **Zenodo** | Sign up with GitHub → Settings→GitHub → тумблер repo | DOI |
| 4 | **HF** | прислать namespace + положить `HF_TOKEN` в `~/.hermes/.env` | загрузка данных |
| 5 | **arXiv** | зарегистрироваться, найти endorser в cs.LG | препринт (не TMLR) |
| 6 | **GitHub** | сказать «публикуй public, вариант A» | всё остальное |
| 7 | **Авторский блок** | email, ORCID, аффилиация, порядок имени | camera-ready |

Самое срочное: **OpenReview** (модерация профиля) и **GitHub «да»** — от них
зависит вся цепочка.

---

## 9. Три ловушки, которые я нашёл при проверке первоисточников

1. **OpenReview отклонит профиль**, если в Career & Education History только
   «Independent Researcher» — нужна ещё хотя бы одна запись (вуз/работа).
2. **Zenodo secret link не анонимизирует.** Анонимность даёт только
   creators = «Anonymous». Поэтому рецензентам — наш анонимный zip.
3. **Zenodo игнорирует `CITATION.cff`**, если есть `.zenodo.json`. Авторские
   данные надо править в `.zenodo.json`.

Все три учтены в плане; ничего из них не требует переделки науки или текстов.