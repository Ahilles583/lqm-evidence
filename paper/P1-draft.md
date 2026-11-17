# Verifier Inversion in Numerical Tool Orchestration: When Agreement Rewards the Confidently Wrong

**Target:** TMLR (rolling submission). Draft v0.1, 2026-11-17.
**Evidence repository:** `lqm-evidence` (protocols, raw JSON, recompute scripts, `make reproduce`).

## Abstract

Verifier-guided selection is a core mechanism of modern LLM systems: process reward models, outcome verifiers, and best-of-N reranking assume that a higher verifier score indicates a better output. We show that this assumption **systematically inverts** for a common class of verifiers applied to *numerical* solvers — verifiers built from output boundedness and inter-tool agreement. On synthetic numerical tasks the correlation between such a verifier and correctness is r = −0.158 (3/3 seeds). We pre-registered and replicated the effect on two real domains: daily closes of 53 crypto assets (r = −0.306 ± 0.067, asset-cluster bootstrap CI [−0.432, −0.189]) and high-precision Lotka–Volterra trajectories (r = −0.362 ± 0.054, CI [−0.445, −0.275]). The mechanism is *confident-wrong selection*: agreement rewards tools that fail in the same plausible way, and |r| is larger on failed outputs than on correct ones. A learned verifier is positive on both domains (+0.589 / +0.943), and a physical-invariant verifier (drift of the LV first integral) is positive (+0.188) exactly where the agreement verifier is inverted — bounding the effect to verifiers without structural domain knowledge. We contribute a **verifier-audit protocol** (fail/pass decomposition, per-tool analysis, invariant control, pre-registered thresholds) and release all protocols, raw predictions, and recompute scripts.

## 1. Introduction

- RLVR/PRM literature verifies *reasoning steps* in math/code (Lightman et al. 2023; Wang et al. 2024; Luo et al. 2024). Numerical orchestration — choosing among regression/forecasting/ODE solvers — instead verifies *outputs* with cheap heuristics: boundedness, smoothness, agreement across tools.
- Dogma: "a verifier that correlates with correctness can select better tools." We test the dogma directly and find a sign inversion for the cheap verifier class.
- Concurrent evidence in a different domain: Musah (2026, arXiv:2608.21683) shows PINN residual inversion (83% of 64 matched pairs) when a structural identity is penalized rather than hard-wired. Our V_phys result is the orchestration analogue of their admissibility gate.
- Contributions: (1) replication of verifier inversion on two real domains with pre-registered thresholds and cluster bootstrap; (2) mechanism evidence (confident-wrong); (3) boundary via invariant verifier; (4) verifier-audit protocol + full evidence release.

## 2. Setup

### 2.1 Tasks and tools
- **Synthetic pool (G8):** 6 families (AR, GP, NL, ODE, SCM, SW) × 3 seeds; tools: core_icl, knn, ridge, gp, arima, ode_solver. Correctness = clip(1 − MASE, 0, 1).
- **D1 (real financial):** daily closes from a live crypto screener; all assets with contiguous ≥58-day stretches → **53 assets** (pre-registered target 60; deviation logged before metrics). Per seed: 2 train windows + 1 eval window per asset; windows may overlap; start positions drawn rng(seed) without replacement. Tools: knn, ridge, gp, arima, ode_solver (core_icl excluded — no pretraining on real domains, $0 constraint).
- **D2 (real ODE):** Lotka–Volterra trajectories integrated with RK45 (rtol 1e-9); 300 train / 150 eval tasks per seed; tools as D1 plus lv_solver (the structurally correct solver).

### 2.2 Verifier arms
- **V_old_real** = 0.5·boundedness + 0.5·inter-tool agreement (mean abs difference < 0.5 on standardized support). The cheap verifier class under audit.
- **V_ref**: negative residual vs an AR(3) reference forecast, scaled by support std.
- **V_boot**: bootstrap-residual verifier.
- **V_learn**: MLP head on leakage-free features (task features + tool one-hot + verifier signals + pred-vs-support stats; correctness never an input), trained per domain.
- **V_phys** (D2 only): −mean|H − H0| / (std(H_support) + 1e-6), H = b·prey − ln(prey) + a·pred − ln(pred). **Oracle disclosure:** uses true predator trajectory and true a, b — an upper bound on invariant-based verification, not a deployable verifier.

### 2.3 Pre-registration
Protocol fixed before collection (`protocols/p1_replication-protocol.md`). Thresholds: inversion confirmed iff mean r < −0.1 with mechanism |r_fail| > |r_pass|; learnability iff V_learn > 0; boundary iff V_phys > 0 while V_old_real < 0. Bootstrap: 2000 reps, seed 20261117. Deviations (53 vs 60 assets) logged before any metric computation. Run ONCE; thresholds never tuned.

## 3. Results

### 3.1 Inversion replicates and strengthens on real domains

| Domain | V_old_real r (5 seeds) | Bootstrap CI | r_fail / r_pass | V_learn r |
|---|---|---|---|---|
| Synthetic G8 | −0.158 ± 0.029 | — | — | +0.908 |
| D1 real closes (53 assets) | **−0.306 ± 0.067** | [−0.432, −0.188] | −0.188 / −0.080 | **+0.589 ± 0.072** |
| D2 LV trajectories | **−0.362 ± 0.054** | [−0.445, −0.275] | −0.166 / −0.140 | **+0.943 ± 0.014** |

Asset-cluster bootstrap (post-hoc robustness, does not change verdict): D1 mean CI [−0.432, −0.189]; all 5 seeds exclude 0.

### 3.2 Mechanism: confident-wrong
- |r_fail| > |r_pass| on both domains (means); per-seed D1 4/5, D2 3/5.
- Per-tool (D2, seed0): lv_solver **+0.206** (only positive — the structurally correct tool benefits from agreement), ode_solver −0.462, ridge −0.376, knn −0.350, arima −0.262, gp −0.019.
- Failed-output share: D1 92% (243/265), D2 81% (727/900) — real domains are harder than synthetic, amplifying inverted selection.

### 3.3 Boundary: structural knowledge breaks the inversion
- V_phys r = **+0.188 ± 0.022**, CI [+0.147, +0.267] on D2, where V_old_real = −0.362.
- V_ref is domain-dependent: +0.319 on smooth ODE trajectories, +0.004 on real prices.
- Interpretation: inversion is a property of verifiers *without structural domain knowledge*, convergent with Musah (2026)'s PINN admissibility-gate finding.

### 3.4 Independent verification
Headline numbers recomputed by the orchestrating researcher from raw predictions with an independent implementation (no reuse of the metrics script): D1 −0.306, D2 −0.362, fail/pass decomposition — bit-for-bit match. Claim ledger: 8/8 claims mapped to artifacts with SHA-256 and protocol lines; `make reproduce` re-runs all tables from raw data.

## 4. Related Work (summary; full survey in `P1-related-work.md`)

- **PRM/ORM/GenRM** (2305.20050, 2312.08935, 2406.06592, 2406.03816, 2501.04519, 2504.16828, 2402.06457, 2408.15240, 2408.02666): all math/code reasoning; no numerical-solver verification, no inversion analysis.
- **Tool routing** (2307.16789, 2305.15334, 2402.04253, 2406.18665, 2605.07112): routing between LLMs/APIs by cost-quality; Switchcraft optimizes tool-call correctness but binary, not verifier-score based; none measures routing utility separately from verifier accuracy.
- **Closest analogue:** Musah 2026 (2608.21683) — PINN residual inversion, 83% of matched pairs, lexicographic admissibility gate. Different domain (PDE model selection, not orchestration), no routing analysis. We cite as convergent evidence and position our contribution as the orchestration-domain replication + audit protocol + boundary via invariant verifier.
- **Calibration/conformal** (1706.04599, 2202.13415, 2107.07511): mature uncertainty toolbox, not applied as solver verifiers.
- **Goodhart/reward hacking** (2407.14503): theoretical framing — a measure that becomes a target ceases to be a good measure.

## 5. Limitations

1. D1: 53 assets (data gaps), overlapping windows → asset-cluster bootstrap reported; correctness = clip(1−MASE), not direction accuracy.
2. D2: LV is a real mathematical system but not natural data; V_phys has an oracle component (true predator, true parameters) — upper bound, not deployable.
3. core_icl excluded on real domains ($0 constraint); inversion tested on 5 classical tools + lv_solver.
4. Verifier class audited is boundedness+agreement; other cheap heuristics (smoothness, likelihood) not exhaustively covered.
5. Synthetic G8 pool is small (3 seeds); real replication uses 5 seeds but two domains only.
6. V_learn features include verifier signals — learnability claim is about the head, not about removing agreement information.

## 6. Adversarial appendix (summary)

- E06 audit of the experimental codebase found and fixed: cyclic V1/V2 features, support-standardization leakage, deflated z-formulas, fixed quantile baselines, post-hoc condition changes, ignored clustering. All fixes pre-date the replication reported here.
- K03/K05 attacks on universality and tool-native claims: scoped claims survived; universal-transfer dogma rejected (G0v3: SW/AR transfer works, NL/tabular does not).
- Musah-convergence check: our inversion is not the PINN residual effect (different verifier construction, different task structure), but both support "structural identity before scalar competition."
- What would falsify P1: a real domain where V_old_real > 0 with the same construction, or V_phys ≤ 0 where V_old_real < 0. Neither observed in 5 seeds × 2 domains.

## 7. Reproducibility

`lqm-evidence`: `make reproduce` → p1_metrics, p1_ledger, p2_check, p3_routing, p3_diag, verify. Raw preds (22 MB + 20 MB) shipped / HF-hosted. Protocols with timestamps; deviations logs; claim ledger with independent rechecks. Seeds pinned (bootstrap 20261117).

---
**Status:** draft v0.1 — numbers final (verified), text needs full expansion of §2/§4 and figure generation before arXiv/TMLR submission.