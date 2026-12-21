# R1 critic (glm-5.4) — верификация батча G (deleg_e49a6ef3)

**Дата:** 2026-12-18. **Роль:** adversarial integration/reproducibility reviewer.
**Проверяемый коммит:** `772db3a` (батч G). **Verdict: PASS WITH FIXES.**
Блокирующих и MAJOR-находок нет. Замороженный код `audits/r1_scripts/{run_r1,recheck,tasks}.py`
не менялся (`git diff daaa348..08f5088` пуст), протокол sha256 `5718ffd3…de5c` совпадает с
`r1_result.json` и MANIFEST, eval не открывался. Все 8 пунктов батча G подтверждены
собственным пересчётом из `results/r1/r1_result.json`. Найдены 3 остаточных MINOR и 2 NIT.

> Отчёт сохранён родителем из consolidated-уведомления делегации (субагент вернул JSON
> inline, файл не записывал). Содержание передано дословно по структуре; абсолютные пути
> анонимизированы до относительных. Закрытие находок — батч H, коммит `5dc233a`
> (P1 v0.4.18 / P3 v0.4.16), см. примечание в конце.

## Пересчёт из JSON (критиком независимо)

- `delta_min = 0.010`
- Δ_min/Δ_X: S1 **2.288**, S3 **1.191**, S4 **1.437** → диапазон **1.2–2.3×**
- Δ_min/Δ_placebo: S1 **2.161**, S3 **1.205**, S4 **1.409** → диапазон **1.2–2.2×**
- CI upper vs Δ_min: S1 X +0.00669 / placebo +0.00693 < 0.010; S2 X +0.00710 / placebo
  +0.00455 < 0.010; S3 X +0.01183 / placebo +0.01165 > 0.010; S4 X +0.01062 / placebo
  +0.01084 > 0.010 → clause корректно ограничен S3/S4.
- Post-hoc placebo−X (seed_mean): S1 −0.000257 [−0.000782, +0.000270] hw 0.00053;
  S2 −0.002269 [−0.012025, +0.005639] hw 0.00883; S3 +0.000095 [−0.000378, +0.000574]
  hw 0.00048; S4 −0.000138 [−0.000994, +0.000706] hw 0.00085.

## Таблица проверок

| # | Пункт | Статус | Evidence (кратко) |
|---|-------|--------|-------------------|
| 1 | N4 ratio split | PASS (+1 residual MINOR → M1) | Каноническая фраза в P1:397, P3:159, replication:16, appD:18, p3-insert:1, P2:3/:259; числа верны; остаток P1:214 (§5 п.7) |
| 2 | N5 CI-upper clause | PASS | Clause в P3:159, p3-insert:1, replication:14; в P1:395/appD:16 с числами 0.01183/0.01062; S1/S2 ниже порога — корректно не упомянуты |
| 3 | N6 band | PASS | «half-width ≈ 0.0005–0.001 on S1/S3/S4, 0.0088 on S2» в 3 текстах; пересчёт из аудита совпадает (S3 0.00048 → 0.0005); per-seed delta аудита == per_seed.X − per_seed.placebo для всех 12 пар (max \|diff\| 2.6e-18) |
| 4 | N7 stale twin / sign | PASS | `parent_r1_xv_placebo_contrast.json` нет на диске, в git, во всех трёх zip (0 совпадений); актуальный `parent_r1_placebo_minus_x.json` во всех zip, побайтово равен рабочему дереву; знаки placebo−X совпадают, все CI содержат ноль |
| 5 | N8 ledger versions | PASS | `draft_version = P1 v0.4.17 / P2 v0.4.14 / P3 v0.4.15`; C14 protocol_ref синхронизирован; шапки совпадают; все 11 sha256 в C14.artifacts пересчитаны и совпадают |
| 6 | licenses N4 S2 | PASS (+MINOR → M3) | 8 S2-кэшей untracked + .gitignore:20-27 (git check-ignore подтверждает); файлы локально на месте; nc-README:56-58 запрет S2 в депозите; DATA-SOURCES:98 пометка; в zip S2 raw-кэшей/tasks нет |
| 7 | PDF banner | PASS | p3: 9 стр., баннерных строк 0, CJK=0, Cyr=0, Reproducibility вверху стр. 9, References со стр. 9; p1: 29 стр., баннеров 0; p2: 14 стр., единственное v0.4.14 — штатная Version note стр. 14; MANIFEST-хэши PDF совпадают |
| 8 | консистентность / make | PASS | appD (25 строк) == P1:380–404 побайтово; verify_manifest all OK (5200 записей); r1_recheck 77 OK / 0 FAIL; r1_posthoc_check ALL OK; /tmp/g_reproduce.txt «reproduce complete», единственный WEAKENED — C7 (раскрытый) |

## Находки

### M1 (MINOR) — N4 закрыт не везде: P1 §5 п.7
`paper/P1-draft.md:214` (+ LaTeX/PDF-копии, стр. 12): «a small placebo-specific gain,
statistically detectable on S1/S3/S4 but **1.2–2.3×** below the usefulness threshold».
Из JSON Δ_min/Δ_placebo максимум **2.2**; 2.3 — отношение для Δ_X. В App D исправлено,
в §5 — нет. Влияния на вердикт нет.
**Fix:** заменить на split «Δ_placebo 1.2–2.2× / Δ_X 1.2–2.3×» и перегенерировать PDF.

### M2 (MINOR) — changelog-записи: Δ_placebo отнесено к 1.2–2.3×
`paper/P1-draft.md:378` (запись v0.4.16) и `paper/P3-icbinb-en.md:3` (запись v0.4.13):
«…statistically positive on S1/S3/S4 (L>0) but 1.2–2.3× below Δ_min». Фактический диапазон
для Δ_placebo — 1.2–2.2×. Исторические записи, но число заявлено как факт.
**Fix:** заменить на 1.2–2.2× в обеих записях.

### M3 (MINOR) — «only aggregate S2 result JSON ships» не соответствует факту
S2 per-task `d.npz` ×3 и `choices` ×3 отслеживаются в git и лежат во всех трёх zip;
carve-out помечает их как Binance CC BY-NC-SA, хотя они FRED-derived. Локации:
DATA-SOURCES.md:98 и :112-115, nc-README:69/:74-76, hf-card:85-86, .zenodo.json:26.
Ни один файл не является сырым рядом FRED (per-task paired differences); FRED §II сам по
себе не нарушается redistribution агрегированных статистик, но (а) документальное
утверждение фактически неверно, (б) атрибуция «Binance Vision» для S2 неверна по
происхождению. Влияния на вердикт нет.
**Fix (варианты критика):** переформулировать «aggregate JSON plus per-task derived
statistics (not the raw series) ship» + уточнить carve-out; либо строго исключить S2
d.npz/choices из zip и git.

### N1 (NIT) — счёт страниц P3 устарел
ledger `publication_formats` «body 8 pages» и шапка P3:3 «8 pages total — body through
page 7…» от v0.4.6; фактически PDF 9 стр., Reproducibility вверху стр. 9 (формально body).
**Fix:** обновить формулировку на «body pp. 1–8 + Reproducibility top of p. 9; References p. 9».

### N2 (NIT) — deviations.log: суффикс Z при локальном времени
Записи 18 Dec с «Z» написаны в локальном +05 (например `14:30:00Z` ≈ 09:30Z); записи
30 Nov — корректный UTC. Convention изменился.
**Fix:** существующие записи не редактировать (append-only), добавить NOTE о convention;
далее использовать реальный UTC (`date -u`).

## Не перепроверялось by design
`make reproduce` (использован лог /tmp/g_reproduce.txt от 18 Dec 14:53); eval-сплиты не
открывались; замороженные `audits/r1_scripts/*` не изменялись; ничего не опубликовано;
рабочее дерево после проверки чистое.

## Bottom line (критика)
Батч G по всем 8 пунктам подтверждён независимым пересчётом. Вердикт INCONCLUSIVE ×4 и
числовые утверждения не затронуты ни одной находкой. Все три MINOR — текстовые правки без
пересчёта; после их внесения батч можно считать полностью закрытым.

---

## Примечание родителя: закрытие батчем H (коммит `5dc233a`, 2026-12-18)

- **M1** — P1 §5 п.7: «…but sub-threshold — Δ_placebo 1.2–2.2× / Δ_X 1.2–2.3× below the
  usefulness threshold»; PDF пересобран, фраза подтверждена в теле (стр. 12).
- **M2** — обе changelog-записи исправлены на 1.2–2.2×.
- **M3** — выбран **document route** (вариант 1 критика): S2 d.npz/choices остаются в
  git/zip, т.к. нужны для публичной верификации `parent_r1_placebo_minus_x.py` /
  `make r1_posthoc_check`; строгое исключение сломало бы эту верифицируемость. Все
  лицензионные тексты исправлены: «aggregate S2 result JSON plus per-task derived
  statistics (not the raw series) ship»; Binance carve-out скоупирован на S1-паттерны;
  S2-файлы явно помечены FRED-derived (DATA-SOURCES, LICENSE-DATA, nc-README, hf-card,
  .zenodo.json, builder template, P1 AppD, replication-section; LICENSE-audit §7.4
  addendum). Sweep «only aggregate S2» / «no FRED derivative beyond» по shipping-текстам:
  0 остатков.
- **N1** — баннер P3 и ledger publication_formats обновлены под фактическую вёрстку
  (9 стр.: body pp. 1–8 + Reproducibility top of p. 9, References p. 9).
- **N2** — NOTE-timestamp-convention добавлен в deviations.log (append-only, реальный
  UTC `2026-12-18T10:27:23Z`); существующие записи не тронуты.
- Версии: **P1 v0.4.18 / P2 v0.4.14 / P3 v0.4.16**; ledger + C14 синхронизированы.
- Верификация после H: `make reproduce` rc=0 (C7 WEAKENED — раскрытое), `r1_recheck`
  **77 OK**, `r1_posthoc_check` **ALL OK**, `verify_manifest` **all OK**; PDF 29/14/9,
  CJK=Cyr=0, баннерных утечек 0; zip 56.8 MB ×3 (S2 derived stats присутствуют, S2
  raw-кэшей 0, stale twin 0); vault sync 9/9 sha256.
