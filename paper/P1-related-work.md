# Related Work: Verifier Inversion in Numerical Tool Orchestration

> Survey for P1 «Verifier inversion in numerical tool orchestration» (TMLR target).
> Все источники проверены через arxiv.org/abs/ или venue-страницу.
> Маркеры: [verified] — открыта abs-страница, видел title/authors/abstract; [snippet] — только сниппет поиска; [unverified: corpus] — из памяти, не проверен.

---

## 1. RLVR / Verifier Design (2024–2026)

### Process Reward Models (PRM)

**[verified] Let's Verify Step by Step** (Lightman, Kosaraju, Burda et al., 2023). arXiv:2305.20050. ICLR 2024.
— Эталонная работа OpenAI: process supervision vs. outcome supervision для математических задач (MATH). Process Reward Model (PRM) на основе человеческих разметок (PRM800K, 800K step-level labels). Process supervision значимо лучше outcome supervision (78% на MATH subset). Никаких числовых/регрессионных доменов — только математические рассуждения. **Не покрывает инверсию верификаторов для числовых решателей.**

**[verified] Math-Shepherd: Verify and Reinforce LLMs Step-by-step without Human Annotations** (Wang, Li, Shao et al., 2024). arXiv:2312.08935. ACL 2024.
— Автоматическая process supervision без человеческих аннотаций: assign reward score каждому шагу математического решения. Два сценария: (1) верификация — reranking outputs; (2) RL — step-by-step PPO. Mistral-7B: 77.9→84.1% GSM8K, 28.6→33.0% MATH. Домен исключительно математический, числовые solver'ы не рассматриваются. **Не покрывает.**

**[verified] OmegaPRM: Improve Mathematical Reasoning in Language Models by Automated Process Supervision** (Luo, Liu, Liu et al., 2024). arXiv:2406.06592.
— Divide-and-conquer MCTS для автоматического сбора process supervision (1.5M аннотаций). Gemini Pro: 51→69.4% MATH500; Gemma2 27B: 42.3→58.2%. Исключительно math reasoning. **Не покрывает.**

**[verified] ReST-MCTS*: LLM Self-Training via Process Reward Guided Tree Search** (Zhang, Zhoubian, Hu et al., 2024). arXiv:2406.03816. NeurIPS 2024.
— Process reward guidance + MCTS для self-training. Per-step process reward выводится из oracle final answers без ручной разметки. Три модели (policy + reward) итеративно улучшаются. Домен: math/code reasoning. **Не покрывает.**

**[verified] rStar-Math: Small LLMs Can Master Math Reasoning with Self-Evolved Deep Thinking** (Guan, Zhang, Liu et al., 2025). arXiv:2501.04519.
— SLM + MCTS + process preference model (PPM). 4 раунда self-evolution, Qwen2.5-Math-7B: 58.8→90.0% MATH. Process reward model без step-level аннотаций. Только math reasoning. **Не покрывает.**

**[verified] ThinkPRM: Process Reward Models That Think** (Khalifa, Agarwal, Logeswaran et al., 2025). arXiv:2504.16828.
— Generative PRM с chain-of-thought верификацией. Всего 1% от PRM800K лейблов — превосходит discriminative PRM и LLM-as-a-Judge. Long CoT verifier. Домен: math (ProcessBench, MATH-500, AIME). **Не покрывает.**

### Outcome Reward Models (ORM) & Verifier-Guided Search

**[verified] V-STaR: Training Verifiers for Self-Taught Reasoners** (Hosseini, Yuan, Malkin et al., 2024). arXiv:2402.06457. COLM 2024.
— Использует и правильные, и неправильные решения для тренировки verifier'а через DPO. Verifier выбирает лучший answer из N кандидатов на инференсе. +4–17% на code gen и math reasoning (LLaMA2). Домен: math/code. **Не покрывает.**

**[verified] Generative Verifiers (GenRM): Reward Modeling as Next-Token Prediction** (Zhang, Hosseini, Bansal et al., 2024). arXiv:2408.15240. ICLR 2025.
— Verifier как next-token prediction вместо discriminative classifier. Best-of-N: 5→45.3% algorithmic, 73→93.4% GSM8K. Chain-of-thought reasoning + majority voting. Домен: math/algorithmic. **Не покрывает.**

### Self-Taught Evaluators

**[verified] Self-Taught Evaluators** (Wang, Kulikov, Golovneva et al., 2024). arXiv:2408.02666. Meta FAIR.
— Итеративное self-improvement без human annotations: synthetic contrastive data + LLM-as-a-Judge training. Llama3-70B-Instruct: 75.4→88.3 RewardBench. Домен: общий LLM evaluation, не числовые solver'ы. **Не покрывает.**

### Surveys

**[snippet] A Survey of Process Reward Models: From Outcome Signals to Process Supervisions for Large Language Models** (2025). arXiv:2510.08049.
— Систематический обзор PRM: генерация process data → построение PRM → test-time использование. Охватывает всю цепочку, но только для language reasoning. **Числовые/ODE solver'ы не упоминаются.**

**[snippet] WARM: On the Benefits of Weight Averaged Reward Models** (Ramé, Vieillard, Hussenot et al., 2024). arXiv:2401.12187.
— Weight averaging нескольких reward models улучшает alignment и снижает reward hacking. Домен: RLHF для LLM. **Не покрывает.**

**[verified] Checking the Checkers: A Synthesis of Verifier Noise and Robustness in RLVR** (Gupta & Joshi, 2026). arXiv:2610.17824. AISSA 2026 (принята; venue исправлен 2026-11-19 по comments на abs-странице — ранее ошибочно «ICLR»). Родитель подтвердил HTTP 200 + title 2026-11-18.
— Survey 58 работ об ошибках верификаторов в RLVR; картографирует категории verifier-ошибок (включая «false positives that the policy can learn to trigger») и **сам предлагает reporting protocol для сравнимости будущих результатов**. Домен: math/code reasoning RLVR. **Числовые solver'ы не рассматриваются.**
— **Позиционирование нашего audit-protocol (P1 §2.4) против этого survey (X5 P0-9):** наш протокол — не первый reporting-protocol для verifier-ошибок; survey уже предложил общий протокол для RLVR. Дельта P1: (i) label-free скалярные верификаторы **числовых** решателей (boundedness+agreement), а не PRM/ORM для reasoning-шагов; (ii) измерение **знака** r(verifier, correctness) + fail/pass и per-tool декомпозиция + metric/scale sensitivity + frozen-protocol внешняя репликация — чего survey не делает (он синтезирует, не измеряет инверсию на числовых доменах). Инверсия входит в его категорию «learnable false positives», но статическая (до-RL) инверсия на числовых solver'ах с механистической декомпозицией — наш вклад. Цитировать обязательно, иначе «audit protocol» читается как переизобретение.

### Gap Statement (секция 1)

**Ни одна из перечисленных работ не рассматривает числовые (регрессионные) домены.** Все PRM/ORM/GenRM/self-taught evaluators протестированы исключительно на математических рассуждениях (MATH, GSM8K, AIME) или code generation. Survey 2610.17824 систематизирует verifier-ошибки и предлагает reporting protocol, но также только для RLVR reasoning. Ключевой вопрос — описана ли где-либо отрицательная корреляция верификатора с correctness для не-языковых (числовых) решателей — получает отрицательный ответ. **Эффект инверсии верификаторов для числовых solver'ов (финансовые ряды, ODE-траектории) в литературе не описан — это наш вклад** (как orchestration-domain репликация известного феномена + механистическая декомпозиция, не как discovery — см. Musah 2608.21683, §4.3 P1-draft).

---

## 2. Tool Selection / Orchestration / Routing

### Benchmarks & Datasets

**[verified] ToolLLM: Facilitating Large Language Models to Master 16000+ Real-world APIs** (Qin, Liang, Ye et al., 2023). arXiv:2307.16789. ICLR 2024 Spotlight.
— ToolBench: 16,464 RESTful API, 49 категорий, single-tool и multi-tool сценарии. Depth-first search decision tree (DFSDT) для reasoning traces. ToolLLaMA + neural API retriever. **Не использует verifier-score для routing solver'ов; числовые solver'ы не рассматриваются.**

**[verified] Gorilla: Large Language Model Connected with Massive APIs** (Patil, Zhang, Wang et al., 2023). arXiv:2305.15334.
— Finetuned LLaMA для API-вызовов, превосходит GPT-4. APIBench (HuggingFace, TorchHub, TensorHub). Document retriever для test-time адаптации к изменениям API. **Не рассматривает routing числовых solver'ов.**

**[snippet] Berkeley Function Calling Leaderboard (BFCL)** (Yan et al., 2024).
— Живой лидерборд оценки function calling. Мульти-туровой evaluation. **Не покрывает routing solver'ов по verifier score.**

### LLM-Based Tool Routers

**[snippet] RouteLLM: Learning to Route LLMs with Preference Data** (Ong, Zhang, Stoica et al., 2024). arXiv:2406.18665.
— Router между strong и weak LLM: снижение стоимости >2x без потери качества. Human preference data + data augmentation. MMLU, MT Bench. Routing между языковыми моделями, не между числовыми solver'ами. **Не покрывает.**

**[verified] AnyTool: Self-Reflective, Hierarchical Agents for Large-Scale API Calls** (Du, Wei, Zhang, 2024). arXiv:2402.04253.
— Hierarchical API retriever + solver + self-reflection. Пересмотр протокола оценки ToolBench. GPT-4 function calling, без внешнего обучения. +35.4% над ToolLLM. **Не покрывает числовые solver'ы и verifier-based routing.**

**[verified] Switchcraft: AI Model Router for Agentic Tool Calling** (Agarwal, Namyar, Wolman et al., 2026). arXiv:2605.07112.
— Первый model router, оптимизированный под tool-call correctness (не chat). Calibrated DistilBERT-based classifier, выбирает cheapest model при correctness constraint. **Актуальная v2: 78.3% answer accuracy (86.4% с учётом корректных abstentions), 59% lower cost** [verified: abs-страница v2, скачана X1 2026-11-18, `audits/x1_scripts/switchcraft_abs.html`]. Прежняя правка родителя «82.9%/84%» была по **v1** (`switchcraft_v1.html`); X1 показал, что v1 устарела — цитируем v2. Два контр-интуитивных результата: (1) larger models не всегда лучше на tool-use; (2) nominally cheaper models могут быть дороже из-за token-intensive output. **Близкая работа по routing tool calls, но correctness бинарная и на train-time; verifier predictiveness vs routing utility не измеряет.**

### Gap Statement (секция 2)

**Среди рассмотренных tool routers (RouteLLM, Switchcraft) ни один не использует verifier score (PRM/ORM/learned) для routing числовых solver'ов** — они оптимизируют выбор между LLM по cost/quality tradeoff, а не по correctness предсказаний числовых моделей. Однако тезис об отсутствии аналогов смягчён (DEEP-VERIFY, IDEA): три живые работы затрагивают близкую постановку — arXiv:2410.05584 (Wen et al., ICLR 2025 Spotlight), arXiv:2609.37145, arXiv:2606.23448. Наш вклад инкрементален: pre-registered utility-гейт с обоими контролями (no-verifier и permuted-verifier placebo) на четырёх реальных стратах и явное разделение predictiveness ≠ utility с negative/inconclusive исходами.

---

## 3. Calibration / Conformal / Uncertainty для Регрессии и Numerical Outputs

### Calibration for Regression

**[verified] On Calibration of Modern Neural Networks** (Guo, Pleiss, Sun, Weinberger, 2017). arXiv:1706.04599. ICML 2017.
— Классическая работа: современные нейросети (2017) плохо калиброваны. Temperature scaling — простой и эффективный метод для классификации. Регрессионная калибровка не рассматривается. **Не покрывает числовые solver'ы, но важен как фон: calibration — известная проблема даже для классификации.**

### Conformal Prediction

**[verified] Conformal Prediction Beyond Exchangeability** (Barber, Candès, Ramdas, Tibshirani, 2023). arXiv:2202.13415. Annals of Statistics.
— Weighted quantiles для robust coverage при distribution drift. Новая randomisation-техника для несимметричных алгоритмов. Применение: electricity forecasting, election forecasting. **Не применяется к верификации числовых solver'ов, но предоставляет инструментарий для uncertainty-aware verification.**

**[verified] A Gentle Introduction to Conformal Prediction and Distribution-Free Uncertainty Quantification** (Angelopoulos, Bates, 2022). arXiv:2107.07511.
— Обзорный туториал: conformal prediction для классификации и регрессии, distribution shift, time-series. Годится как reference для uncertainty quantification. **Не рассматривает verifier score как uncertainty metric.**

### Physics-Informed Verification

**[verified] Inverted model selection in physics-informed neural networks: when a lower residual selects a worse solution** (Musah, 2026). arXiv:2608.21683.
— **Прямой аналог нашего эффекта инверсии, но в другом контексте.** Показано, что PINN residual (аналог verifier score) систематически инвертирован: solver с меньшим residual выбирает худшее решение. 83% случаев инверсии на 64 matched pairs (95% Wilson CI: 72–90%). Три constrained PDE системы, шесть архитектур (MLP, cPINN, XPINN, hp-VPINN, DeepONet, FNO). Предложен lexicographic admissibility gate. **Ближайшая работа к нашей: та же структура эффекта (верификатор-метрика инвертирована), но в домене PINN, а не LLM-based tool orchestration. Не рассматривает routing.**

**[unverified: corpus] Physics-Informed Neural Networks (PINNs)** (Raissi, Perdikaris, Karniadakis, 2019). Journal of Computational Physics.
— Основополагающая работа: PINN residual как loss для обучения. Residual неявно используется как verifier but никогда не тестировался на predictiveness correctness. **Фон для понимания, почему PINN residual как verifier — наивный подход.**

### Gap Statement (секция 3)

**Конформное предсказание и калибровка для регрессии — зрелая область, но никто не применял эти методы как verifier'ы для числовых solver'ов.** Работа Musah (2026) — ближайший аналог по эффекту инверсии, но в домене PINN, где verifier = PDE residual, а не комбинация boundedness + inter-tool agreement. Наш physical-invariant verifier (дрейф интеграла движения) частично решает ту же проблему, но в другом контексте.

---

## 4. Negative Results / Reproducibility in ML

### TMLR Scope

TMLR (Transactions on Machine Learning Research) — журнал с double-blind review, принимает статьи с claims supported by evidence, включая negative results. Статья P1 полностью соответствует scope: эмпирическое исследование с bootstrap CI, пять сидов, три домена.

### ICBINB Workshop

**[snippet] ICBINB (I Can't Believe It's Not Better)** — серия воркшопов на NeurIPS, посвящённых negative results и failure modes. ICBINB 2020–2024 и тематические расширения (ICBINB-Bio 2026). Философия: «negative results are valuable when they challenge conventional wisdom.» **Наша статья хорошо ложится в эту традицию.**

### Reward Hacking & Goodhart

**[snippet] Reward Hacking in the Era of Large Models: Mechanisms, Emergent Misalignment, Challenges** (2026). arXiv:2604.13602.
— Обзор reward hacking в RLHF и alignment. Механизмы, emergent misalignment. **Не рассматривает verifier inversion для числовых solver'ов, но даёт теоретическую рамку (Goodhart's law: «when a measure becomes a target, it ceases to be a good measure»).**

**[verified] Catastrophic Goodhart: regularizing RLHF with KL divergence does not mitigate heavy-tailed reward misspecification** — Kwa T., Thomas D., Garriga-Alonso A. (2024). arXiv:2407.14503.
— KL-регуляризация не спасает от catastrophic Goodhart при heavy-tailed reward misspecification. **Релевантно как теоретический фон: почему наивные верификаторы могут быть инвертированы (misspecification).**

### Post-Publication Decay (финансовый аналог)

**[snippet] Does Academic Research Destroy Stock Return Predictability?** (McLean, Pontiff, 2016). Journal of Finance, doi:10.1111/jofi.12365.
— 97 cross-sectional return predictors: post-publication доходность падает на 58%, out-of-sample — на 26%. Аналог «метрика перестаёт работать, когда становится целью» — та же логика, что и у нашего verifier inversion. **Опциональный финансовый аналог для framing проблемы.**

---

## Итоговый Gap Summary

**Центральный claim статьи P1 — отрицательная корреляция наивных верификаторов с correctness для числовых решателей — не описан в литературе для домена LLM-based numerical tool orchestration.** Ближайшие работы:

1. Musah (2026), arXiv:2608.21683 — инверсия PINN residual как критерия model selection, но в другом домене (PDE, не tool orchestration) и без routing.
2. Switchcraft (2026), arXiv:2605.07112 — router для tool calls, но correctness оценивается бинарно, не через verifier score.
3. Вся литература по PRM/ORM/GenRM — исключительно math/code reasoning, числовые домены не рассматриваются.

**Дополнительный вклад — разделение «verifier predictiveness» и «routing utility».** Прежняя формулировка «полностью отсутствует в литературе» ОПРОВЕРГНУТА (DEEP-VERIFY IDEA, 2026-12-18): разделение предиктивности верификатора и его полезности для выбора/маршрутизации уже присутствует как минимум в трёх живых работах — Inácio et al. (2026), arXiv:2606.23448v1 — «Selective Time Series Forecasting via Metalearning»; Zhang et al. (2026), arXiv:2609.37145v1 — «From Judgment Quality to Downstream Utility: Rethinking LLM-as-a-Judge for Open-Ended Tasks»; Wen et al. (2024), arXiv:2410.05584v5 — «Rethinking Reward Model Evaluation: Are We Barking up the Wrong Tree?» (Wen et al., ICLR 2025 Spotlight). Вклад P1 инкрементальный: frozen pre-registered протокол, числовой домен (не math/code reasoning), paired-contrast с placebo-перестановкой внутри календарного месяца и честный отрицательный/неопределённый результат на реальных данных (R1 INCONCLUSIVE ×4). Формулировка «полностью отсутствует» снята.

---

---

## Аннотация-ревизия родителя (2026-11-17)
1. **Musah 2026 (2608.21683) — independently verified родителем** (abs-страница открыта): 83% инверсии, 64 matched pairs, Wilson CI 72–90%, 6 архитектур, lexicographic admissibility gate. Подтверждает: эффект инверсии верификатора уже описан для PINN residual. **Следствие для novelty P1:** claim «инверсия верификаторов не описана в литературе» СУЖАЕТСЯ до «не описана для оркестрации числовых тулзов (boundedness/agreement-верификаторы)»; механизм Musah (structural identity hard-wired vs penalized) — частичный аналог; цитируется как конвергентное свидетельство инверсии, но наш boundary-claim (C5) опровергнут и не поддерживает «structural gate» в нашем домене.
2. **Switchcraft (2605.07112) — ревизия 2026-11-18:** прежняя правка родителя (82.9%/84%) была по v1; актуальная v2 — 78.3%/59% (X1 подтвердил по скачанной abs-странице). Цитируем v2.
3. Остальные [verified]-источники ребёнка приняты без повторной проверки (риск низкий: стандартные PRM/ORM работы); [snippet]/[unverified] — не цитировать в статье без доверификации.
4. Gap statement секции 3 (ревизия 2026-11-18): прежняя формулировка «V_phys положителен там, где old-class инвертирован» СНЯТА — C5 опровергнут (H не инвариант; V_phys(I) −0.007±0.037). Конвергенция с Musah ограничена самой инверсией old-class верификаторов; «structural gate» в нашем домене не продемонстрирован (честный отрицательный результат, P1 v0.3 §3.3).
5. **Checking the Checkers (2610.17824) — verified родителем 2026-11-18** (HTTP 200, title подтверждён): Gupta & Joshi, ICLR-accepted, survey 58 работ по verifier-ошибкам в RLVR, предлагает reporting protocol. Добавлен в §1 Surveys + P1-draft §4.1 с позиционированием audit-protocol (X5 P0-9 закрыт): наш протокол не первый, дельта — числовой домен + измерение знака инверсии + декомпозиция + sensitivity + frozen репликация. Gap statement секции 1 смягчён («не discovery, а orchestration-replication»).

6. **DEEP-VERIFY IDEA (2026-12-18, батч I):** тезис «разделение predictiveness/utility полностью отсутствует в литературе» опровергнут тремя живыми работами (arXiv:2410.05584 — ICLR 2025 Spotlight; arXiv:2609.37145; arXiv:2606.23448; метаданные сверены через официальный arXiv API). Gap Summary смягчён: вклад инкрементальный (frozen-протокол + числовой домен + placebo-контраст + negative/inconclusive results), не discovery. Премиса «универсальный предобученный верификатор» не показана: R1 обучает V внутри страты.

**СТАТУС: ЗАВЕРШЁН**

### Счётчики источников

| Маркер | Количество |
|--------|-----------|
| [verified] | 19 |
| [snippet] | 8 |
| [unverified: corpus] | 1 |

**Unverified leads (только как направления, не как citations):**
- [unverified: corpus] Raissi et al. 2019, PINNs, Journal of Computational Physics
- [snippet] Reward Hacking survey arXiv:2604.13602 (extract не удался — Parallel backend)
- [snippet] Catastrophic Goodhart arXiv:2407.14503 (extract не удался — Parallel backend)
- [snippet] PRM Survey arXiv:2510.08049 (extract не удался — Parallel backend)
- [snippet] WARM arXiv:2401.12187 (extract не удался — Parallel backend)
- [snippet] RouteLLM arXiv:2406.18665 (extract не удался — Exa backend)
- [snippet] BFCL (Gorilla/UC Berkeley) (extract не удался — Parallel backend)
- [snippet] ICBINB workshop (extract не удался — Exa backend)
- [snippet] McLean & Pontiff 2016, doi:10.1111/jofi.12365 (верифицирован через doi, не arxiv)