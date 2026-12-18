# DEEP-VERIFY — итоговый вердикт (волна независимой верификации)

Дата: 2026-12-18. Репозиторий: `<repo-root>` @ `db49c87` + артефакты волны.
Исполнители: волна 1 `deleg_f1c0f5e7` (gpt-6.3-astra, прямой OpenAI по явной команде заказчика) — leaf-слой 10/10 завершён, родительские синтезы оборваны исчерпанием кредитов; волна 2 `deleg_91eb7777` (glm-5.4 через шлюз qwencloud, по решению заказчика) — 3/3 синтеза завершены. Родитель-арбитр (основной ассистент) независимо перепроверил load-bearing утверждения обеих волн.

## Единый вердикт

| Слой | Verdict | Blockers | Majors | Отчёт |
|---|---|---|---|---|
| FOUNDATIONS (основы) | **CONFIRMED WITH RESERVATIONS** | 3 (B01–B03, релиз-блокирующие) | 8 | review/DEEP-VERIFY-FOUNDATIONS.md |
| IDEA (идея) | **CONFIRMED WITH RESERVATIONS** | 2 (B1 premise, B2 маршрут подачи) | 7 | review/DEEP-VERIFY-IDEA.md |
| CONFIRMATION (подтверждение) | **CONFIRMED WITH RESERVATIONS** | 0 | 3 | review/DEEP-VERIFY-CONFIRMATION.md |

**Численное ядро НИР подтверждено полностью и независимо.** Вердикт R1 (INCONCLUSIVE ×4), все 8 Δ, 16 границ CI, 4 post-hoc CI, ratios и protocol sha256 воспроизведены из frozen choices/d.npz тремя независимыми реализациями (confirmation-B другим seed; synthesis-родители FOUNDATIONS и CONFIRMATION; арбитраж родителя) с max err ≤ 4.4e-18. Расчётный код `audits/r1_scripts/*.py` не менялся после заморозки `cc7f585` (diff exit 0).

**Оговорки — три класса:**
1. **Релиз-блокеры (до публикации обязательно):** B01 — 530 D1 train-записей с обратимыми сырыми таргетами (qy_raw = qy·ys + ym) в HEAD `preds_real.json` и во всех 3 ZIP (builder фильтрует только eval); B02 — 8 S2 FRED-деривативов в git-истории (318b3c8/a91a03a → удалены 08f5088; публичный repo = публичная история); B03/B5 — FRED Terms §II запрещает ML-training, право на обучение S2 не установлено; 5 fred-*.html с observations лежат в каждом ZIP.
2. **Текстовые дефекты (числа не затронуты):** неверное объяснение fold-bias P1:399/appD/RU («same calendar month of other years» — опровергнуто `tr = folds_rows != f`, знак смещения не идентифицирован); MASE-знаменатель описан как «in-sample naive-forecast MAE», фактически ошибка средним support на query (`train_b2.py:78`); «all fixes pre-outcome» P1:399 — bootstrap-fix D:43 после join, до verdict; окно S3 в P1:384 («2026-11-xx» против фактических 2013–2014); «adds nothing» сильнее наблюдения (CI ∋ 0 ≠ эквивалентность); P2 «toy tabular NO-GO confirmed» (C12, :202/:219/:255) против g0v3 final.tabular=INCONCLUSIVE; тезис новизны «полностью отсутствует в литературе» (RW:154) опровергнут Wen 2410.05584 (ICLR2025 Spotlight), 2609.37145, 2606.23448 — вклад инкрементальный, но реальный (порог полезности + placebo-рука + pre-registered INCONCLUSIVE на 4 реальных стратах).
3. **Premise (B1):** существование полезного *универсального предобученного* верификатора не показано ни одним экспериментом программы; R1 заново обучает V внутри страты. Программа честно документирует это (predictiveness ≠ utility), но положительный результат по исходной цели не достигнут — рамка negative/inconclusive results остаётся единственной защитимой.

## Арбитраж родителя (независимые перепроверки, сверх детей и синтезаторов)

| Утверждение | Метод | Результат |
|---|---|---|
| Frozen diff: «пуст» (briefing) vs «непуст, но *.py интактны» (синтез) | git diff cc7f585..HEAD | Синтез прав: deviations.log +42 (append-only), run_main_all.sh +13/−5 (portability); `*.py` diff exit 0. Briefing §3 уточнён |
| B01: 530 D1 train в HEAD+ZIP | прямой обход seeds.*.train/eval (domain=="D1") | CONFIRMED: 5 сидов × 106 train, 0 eval, в HEAD и во всех 3 ZIP; ключи qy/ys/ym присутствуют ⇒ сырые таргеты восстановимы |
| B02: S2-кэши в истории | git ls-tree 318b3c8/a91a03a/08f5088/HEAD | CONFIRMED: 7 cache_S2_* в a91a03a, удалены к 08f5088; raw CSV никогда не tracked |
| B5/M07: fred HTML с observations в ZIP | чтение членов p1-zip | CONFIRMED: 4 series-HTML содержат observations (VIXCLS вкл. значение 23.77) + terms |
| M02: fix post-join/pre-verdict | deviations.log:43/44 timestamps | CONFIRMED: 19:16:21Z fix после choices/join, до verdict 19:17:09Z; estimand/порог не менялись (bootstrap replay err ≤ 3.5e-18) |
| M4: MASE-знаменатель | src/train_b2.py:77-80 | CONFIRMED: base = mean\|qy − mean(sy)\| + 1e-6 — не naive-forecast |
| M5: P2 NO-GO vs INCONCLUSIVE | g0v3_verdict.json + P2:141/202/219/255 + C12 | CONFIRMED: final.tabular=INCONCLUSIVE; тексты P2/C12 говорят «NO-GO confirmed» |
| M6: новизна | web_extract arXiv abs ×3 | CONFIRMED: все 3 работы живы (не withdrawn), тематика перекрывает «predictiveness ≠ utility»; Wen — ICLR2025 Spotlight |
| Headline числа | dv_recompute.py (3-я реализация) | Все ratios/CI/verdicts совпали: 2.288/1.191/1.437 и 2.161/1.205/1.409; U>0.010 только S3/S4; post-hoc hw 0.00053/0.00883/0.00048/0.00085 |
| Registry TFUEL#40 vs REN#40 | top40/ranked + fetch_registry.log | ADJUSTED (как у FOUNDATIONS): top40[39]=RENUSDT; D:18 описывает промежуточный расчёт — текстовая ошибка журнала (MINOR), не подмена панели |
| C-1 «manifest 4521 missing» | make verify_manifest в основном дереве | Переклассифицировано (как у CONFIRMATION): в основном дереве all OK; ограничение переносимости корневого MANIFEST (4521 ignored-путь), не дефект ZIP (внутренние 543/543 OK) |

## Make-цели (после волны, основное дерево)

- `make r1_recheck` — 77 OK, ALL OK, exit 0 (имена OK-строк идентичны историческому recheck.log)
- `make r1_posthoc_check` — 52 OK, ALL OK, exit 0
- `make verify_manifest` — MANIFEST: all OK (5201 запись)
- reproduce в изолированной копии (confirmation-C) — exit 0, 689 файлов, 60.9 s
- Упаковка: 3 × 56 793 224 B ZIP, внутренние MANIFEST 543/543, 0 raw FRED CSV, 0 S2 raw-кэшей, 0 twin; версии P1 v0.4.18 / P2 v0.4.14 / P3 v0.4.16; appD == P1:380–403 побайтно

## Что дальше (решение за заказчиком)

1. **Исправительный батч I (тексты, до подачи):** fold-bias формулировка (P1:399/appD/RU:74 + знак «не идентифицирован»), MASE-описание (P1:31/:37, P3:15), «pre-outcome» → «pre-verdict» с раскрытием D:43, окно S3 (P1:384/appD:5), «adds nothing» → «no detectable difference», P2/C12 NO-GO→INCONCLUSIVE, RW:154/P3:11 новизна → инкрементальный вклад с цитатами Wen/2609.37145/2606.23448, лицензионный carve-out (5 групп S1), SUPPLEMENTARY-README, band-точные значения, m=8 caption (2×m=2+6×m=8), D:18 поправка.
2. **Релиз-блокеры (до публичного repo/депозита):** B01 — вырезать D1 train из shipped preds_real.json (или задокументировать NC-режим явно); B02 — публичный repo начинать с очищенной истории (squash/fresh init), не push текущей; B03/B5 — убрать series-HTML из ZIP, решить правовой вопрос FRED §II (NC-депозит не даёт безусловного clearance).
3. **Публикация** — только после явного решения заказчика (ничего наружу не отправлялось).
