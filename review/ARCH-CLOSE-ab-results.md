# ARCH-CLOSE: результаты опытов A и B (запуск разрешён пользователем 2026-11-30)

Протокол (заморожен, не менялся): `review/ARCH-CLOSE-prereg-ab.md`
sha256 `339d9e5d9632872a5769498c6a33cf278a52827d55734f936295e0fcb8cfccb4`.
Ревизия на момент fit: `4da0150`. Панель: `results/gates/g8_preds.json`
sha256 `59fb3f4e63bf888f8bb5877a24506ed1691161501c80293b1de089a1d9956e03`
(3 seeds × 600 train / 300 eval, 6 family в обоих splits). Локально, без API.
Код: `audits/arch_close_scripts/ab_run/{common,run_b,run_a,recheck}.py`.
Журнал отклонений: `audits/arch_close_scripts/ab_run/deviations.log` (append-only).
Устройство: MPS (torch 2.15.0), numpy 2.4.6, python 3.11.16, macOS arm64.

## Preflight (до fit)
- Ключи `corr`/`preds`/`costs` совпадают во всех записях; длины парных preds равны;
  значения конечны; все 6 family присутствуют в train и eval каждого seed.
- Происхождение X=`feats` подтверждено по `src/train_b2.py:51–74` (`task_features`):
  только support-статистики + core prediction spread + dim/size; без family и eval targets.
- `fam` использовался только для стратификации, folds и placebo-перестановок.
- В B неоплаченные predictions физически удалены до построения признаков
  (`strip_unpaid`); eval `corr` открыт только после записи choices (лог OPEN-EVAL).

## B — ограниченная покупка (knn+ridge, 4 единицы на задачу во всех arms)

**Вердикт: INCONCLUSIVE.**

| Контроль | Δ | L (Bonferroni m=4) | U |
|---|---|---|---|
| X | +0.000384 | −0.004682 | +0.005525 |
| placebo | +0.001471 | −0.004362 | +0.007557 |
| fixed (train-best) | +0.029148 | +0.020360 | +0.038330 |
| raw-control | −0.003478 | −0.008663 | +0.001353 |

По seed (Δ vs fixed): seed0 +0.037161, seed1 +0.025631, seed2 +0.024653.

Интерпретация строго по протоколу: PASS требует Δ ≥ 0.010 и L > 0 против **каждого**
из четырёх контролей. Выполнено только против fixed. Выигрыш лишь против fixed
говорит о выборе внутри shortlist, а не о вкладе V сверх наблюдаемых признаков:
против X, placebo и raw прироста нет (Δ против raw отрицателен). U против X и
placebo < 0.010 — практически значимое преимущество V в этом канале исключено
относительно этих контролей на данном mix. Расход 4 у всех arms подтверждён
независимым пересчётом.

## A — покупка всех ответов (24 единицы) + reranking learned G8 V

**Вердикт: PASS.**

| Контроль | Δ | L (Bonferroni m=2) | U |
|---|---|---|---|
| X (baseline) | +0.014948 | +0.009979 | +0.020213 |
| placebo | +0.017385 | +0.012125 | +0.023009 |

По seed: Δ vs X = +0.018380 / +0.012655 / +0.013808; Δ vs placebo =
+0.020494 / +0.014982 / +0.016680. Оба Δ ≥ 0.010 и оба L > 0 до округления.

V_t воспроизводит признаки `src/g8_verifiers.py:84–107` (task index — исходный
индекс внутри split) и fit/sigmoid `:138–153` с shipped defaults (400 эпох,
seed=int(skey[-1]), MPS), но с предрегистрационным 5-fold OOF; builder получал
только фиктивные нули вместо corr. Головы per-tool ridge на [X,V_t] / [X] /
[X,placebo V_t], без interactions. Placebo — перестановка целых task×tools
векторов внутри family, независимые потоки SeedSequence(7103).spawn(2).

Границы вывода (по протоколу): PASS поддерживает **reranking после полной
покупки**, но не экономию и не выбор покупки. Это retrospective gate на уже
использованной панели G8 — **не независимое подтверждение**; интервал не
измеряет перенос на новые seeds. Вердикты P3/M4 не заменяются. Результат
согласуется с ранее раскрытым non-prereg V-as-input (+0.01103): канал
«score как вход policy» жив; провален именно reward-канал и экономика
получения оценок (см. P3-en v0.4.8).

## Независимая верификация
`recheck.py` (без импорта scoring-кода): из сохранённых choices и shipped labels
пересчитаны расход (B=4, A=24 на каждой задаче, 900 задач в каждом опыте), все
парные разности, стратифицированные Δ, bootstrap CI (10 000 реплик, PCG64(7103),
одни индексы для всех arms) и вердикты. Расхождений с `b_result.json` /
`a_result.json` нет (порог 1e-9). **ALL OK.**

## Отклонения
Две записи до вскрытия eval (обе — ошибки реализации, не изменения протокола):
расширение task-level folds и placebo-перестановки на tool-row матрицу в A
(IndexError/ValueError до завершения fit; перезапуск с нуля). Семантика
протокола сохранена: все tools задачи в одном fold, целые task×tools векторы
переставляются вместе. После вскрытия eval изменений не было.

## Время
B: < 1 с на seed (ridge-only). A: ~6.6 / 5.6 / 5.6 с на seed (MPS), суммарно
~18 с — существенно ниже ориентиров 3–15 / 10–40 мин; STOP по времени не сработал.

## Артефакты
- `audits/arch_close_scripts/ab_run/b_choices_seed{0,1,2}.json` — folds, perm,
  scores, choices, spend, парные eval IDs, присоединённые rewards, Δ.
- `audits/arch_close_scripts/ab_run/a_choices_seed{0,1,2}.json` — то же + device.
- `audits/arch_close_scripts/ab_run/{b,a}_result.json` — Δ/L/U, verdict, wall time, хеши.
- `audits/arch_close_scripts/ab_run/deviations.log`, `recheck.py`.

## Что дальше (не делать автоматически)
- Включение результатов в статьи — отдельное редакционное решение: A может
  войти в P3 как предрегистрационное подкрепление V-as-input канала (с явной
  оговоркой «та же панель G8, не независимая репликация»); B — как честный
  отрицательный результат ограниченной покупки. Зарегистрированные вердикты
  P3-INCONCLUSIVE / M4-REDUNDANT остаются в силе.
- Независимая репликация на новых seeds — отдельный протокол и разрешение.