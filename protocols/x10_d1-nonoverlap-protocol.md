# X10 — Non-overlapping D1 rebuild: устранение перекрытия окон для camera-ready

**Статус: PRE-REGISTERED (frozen).** Заморожен родителем 2026-11-18 ДО любого X10-прогона.
Изменение правила после просмотра результатов ЗАПРЕЩЕНО; отклонения — в `results/x10/deviations.md` ДО метрик.

## 1. Цель и связь с P1
X4-аудит показал: в shipped D1 (`src/p1_collect_real.py`) train/eval окна выбираются `rng.choice` независимо → окна перекрываются (реконструкция родителя: 45/53 активов имеют перекрытие; r_all 0.623 vs shipped +0.589, nonoverlap-подмножество 0.607, Δ−0.016). Перекрытие — potential leakage/dependency, требующий устранения для camera-ready. X10 пересобирает D1 на **детерминированной неперекрывающейся сетке** и проверяет, сохраняется ли инверсия.

## 2. Замороженная конструкция
- **Данные:** те же D1-активы (`load_d1_assets`, тот же CANDLES path, тот же отбор long_runs ≥ K+M+10). Никаких новых активов.
- **Окна (НОВОЕ правило, frozen):** для каждого run каждого актива — детерминированная сетка start ∈ {0, K+M, 2(K+M), …} пока start+K+M ≤ len(run). **Никакого rng.choice.** Окна не перекрываются ни внутри run, ни между train/eval (сетка глобальна по run).
- **Split (frozen):** неперекрывающиеся окна run назначаются в train/eval **series-disjoint по активам**: 70% активов (детерминированный permutation seed=20261118, как X7) → все их окна train; 30% → все их окна eval. Это устраняет и window-overlap, и asset-leakage между train/eval. (В shipped D1 один актив давал и train, и eval окна — X10 это тоже убирает.)
- **K=32, M=16, N_SEEDS=5** — как shipped. Сид влияет только на V_learn-обучение и bootstrap (инструменты детерминированы).
- **Инструменты:** те же 5 D1 (`knn, ridge, gp, arima, ode_solver`), тот же код `run_tools_d1`, reference=arima(p=3) без tool-identity (X3 leak fix).
- **Верификатор:** V_old_real импорт из `src/g8_verifiers.py` без изменений.
- **Метрики:** c_clip primary; c_unclip; non-floored subset. r = Pearson, **asset-cluster bootstrap 2000** (кластер = актив, не окно — устраняет within-asset dependency), Holm не нужен (один домен D1, primary один).

## 3. Гипотезы (frozen)
- **H_inv_persists (primary):** r_clip(V_old_real, c_clip) на non-overlapping D1 < 0, bootstrap 95% CI entirely < 0. → инверсия не артефакт перекрытия окон.
- **H_learn_persists:** V_learn (leak-fixed, asset-disjoint) > 0, CI > 0. → learnability сохраняется.
- **H_unclip:** r_unclip > 0 (как shipped D1 +0.262). → metric scoping §3.5 сохраняется.
- **H_nonfloored:** r_nonfloored < 0 (как sensitivity table −0.499). → within-regime антикорреляция сохраняется.

## 4. Вердикт (frozen rule)
- **INVERSION-ROBUST-TO-OVERLAP:** H_inv_persists выполняется (r_clip < 0, CI < 0) И H_learn_persists. → shipped инверсия D1 не объясняется перекрытием; camera-ready может ссылаться на non-overlapping rebuild как подтверждение.
- **INVERSION-OVERLAP-ARTIFACT:** r_clip ≥ 0 или CI включает 0. → shipped инверсия D1 была (частично) артефактом перекрытия; claim сужается, P1 §3.2 обновляется честно.
- **MIXED:** r_clip < 0 но CI включает 0 (незначимо). → отчёт честно: направление сохраняется, значимость теряется при устранении зависимости; effective n меньше.
- Контроли H_unclip/H_nonfloored обязательны.

## 5. Сравнение с shipped (обязательный отчёт)
- r_clip shipped (+0.589 V_learn / −0.306 V_old_real) vs X10 non-overlapping: Δ и объяснение (asset-disjoint split уменьшает n; неперекрывающиеся окна уменьшают n).
- Число активов train/eval, число окон train/eval, доля floored — таблица.
- Если n_eval < 30 активов или < 100 окон — CI широкий, вердикт MIXED вероятен; это честно, не подгонять.

## 6. Артефакты
- `results/x10/preds_d1_nonoverlap.json` (сырые окна, preds, corr, asset, split, seed).
- `results/x10/x10_results.json` (r_clip/r_unclip/r_nonfloored + CI, V_learn, вердикт, counts).
- `results/x10/deviations.md`.
- `src/x10_d1_nonoverlap.py` (НОВЫЙ коллектор с детерминированной сеткой; НЕ модифицирует p1_collect_real.py).
- `review/X10-d1-nonoverlap-results.md` (vault, ≤1500 слов, футер СТАТУС).
- Родительский пересчёт: `audits/parent_x10_check.py`.

## 7. Бюджет и ограничения
- $0, локально, numpy/scipy. ≤ 20 мин.
- Данные screener read-only (`file:...?mode=ro` не нужен — читаем JSON-файлы candles, не БД).
- Исполнитель не вправе менять вердикт по §4; родитель проверяет независимо.
- Все числа ТОЛЬКО из results/x10/*.json. CJK-аудит. write_file скелета ПЕРВЫМ вызовом после прогона.

## 8. Связь с P1
При INVERSION-ROBUST-TO-OVERLAP: P1 §3.2 limitation об overlap снимается/смягчается ссылкой на X10; ledger C2 обновляется. При ARTIFACT: P1 §3.2 честно сужается. В обоих случаях — НЕ переписывать shipped числа, а добавить X10 как отдельный контрольный прогон.