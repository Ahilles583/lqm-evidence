"""Experiment A: buy-all (24 units) then rerank with learned G8 V.
Protocol: review/ARCH-CLOSE-prereg-ab.md section A.
V_t reproduces src/g8_verifiers.py feature order (task index = original index
within split) and train_learned_verifier defaults (400 epochs, seed=int(skey[-1]),
MPS if available), but with the prereg 5-fold OOF split. Builder gets dummy-zero
corr only; real eval corr opened after choices recorded. No interactions.
Run: <venv python> run_a.py
"""
from __future__ import annotations
import json, time
import numpy as np
import torch
from common import (PANEL, TOOLS, COSTS, ROOT, OUT, N_BOOT, DELTA_MIN,
                    ridge_fit, ridge_pred, fold_ids, placebo_perm, strat_delta,
                    boot_ci, log_dev, ENV, sha)
import g8_verifiers as G8

ARMS = ["XV", "X", "placebo"]
CONTROLS = ["X", "placebo"]
DEV = "mps" if torch.backends.mps.is_available() else "cpu"


def build_rows(recs):
    """Feature matrix via G8 builder with dummy-zero corr (labels never passed)."""
    safe = []
    for r in recs:
        rr = dict(r)
        rr["corr"] = {t: 0.0 for t in TOOLS}
        safe.append(rr)
    X, sr, sb, so, C, fams, tidx = G8.build_verifier_dataset(safe)
    assert np.all(C == 0.0)
    return np.asarray(X, dtype=np.float64)


def v_learn_oof(Xtr, ytr_rows, folds, Xev, seed_int):
    """Per-tool MLP heads: OOF on train (fit others, score held-out),
    one full-train refit scored on eval. Shipped architecture/optimizer."""
    ntr = Xtr.shape[0]
    Vtr = np.zeros((ntr, len(TOOLS)))
    Vev = np.zeros((Xev.shape[0], len(TOOLS)))
    # folds are task-level; expand to task-major tool rows (all tools of a task
    # in one fold, per protocol)
    folds_rows = np.repeat(folds, len(TOOLS))
    for tj, tool in enumerate(TOOLS):
        y = np.array([c[tool] for c in ytr_rows], dtype=np.float32)
        y_rows = np.repeat(y, len(TOOLS))
        for f in range(5):
            tr = folds_rows != f
            va = folds_rows == f
            Vtr[va, tj] = G8.train_learned_verifier(
                Xtr[tr].astype(np.float32), y_rows[tr],
                Xtr[va].astype(np.float32), seed=seed_int)
        Vev[:, tj] = G8.train_learned_verifier(
            Xtr.astype(np.float32), y_rows, Xev.astype(np.float32), seed=seed_int)
    return Vtr, Vev


def choose(scores_row):
    best, bi = -np.inf, 0
    for j in range(len(TOOLS)):
        if scores_row[j] > best:
            best, bi = scores_row[j], j
    return bi


def run_seed(skey, sdata, t_start):
    tr, ev = sdata["train"], sdata["eval"]
    corr_tr = [r["corr"] for r in tr]
    folds, fold_log = fold_ids(tr, skey)
    t0 = time.time()
    Xtr = build_rows(tr)   # (600*6, d), row order: task-major, TOOLS order
    Xev = build_rows(ev)
    build_s = time.time() - t0
    t1 = time.time()
    Vtr, Vev = v_learn_oof(Xtr, corr_tr, folds, Xev, int(skey[-1]))
    v_s = time.time() - t1
    # projection: remaining seeds x (build + V) scaled by remaining count
    remaining = 2 - int(skey[-1])
    proj = (time.time() - t_start) + (build_s + v_s) * remaining
    log_dev("A", skey, "timing-projection", "<=2400s upper bound",
            f"{proj:.0f}s projected (build {build_s:.0f}s + V {v_s:.0f}s)",
            "first seed measured", "no",
            "CONTINUE" if proj <= 2400 else "STOP")
    if proj > 2400:
        raise SystemExit("STOP: projected wall time above prereg upper bound")

    # placebo: permute whole task x tools V vectors within family.
    # V matrices are tool-row-major (600*6 rows); expand task perm to rows.
    ss = np.random.SeedSequence(7103).spawn(2)
    str_tr = np.random.Generator(np.random.PCG64(ss[0]))
    str_ev = np.random.Generator(np.random.PCG64(ss[1]))
    perm_tr, plog_tr = placebo_perm(len(tr), tr, str_tr)
    perm_ev, plog_ev = placebo_perm(len(ev), ev, str_ev)
    rowperm_tr = (perm_tr[:, None] * len(TOOLS)
                  + np.arange(len(TOOLS))[None, :]).ravel()
    rowperm_ev = (perm_ev[:, None] * len(TOOLS)
                  + np.arange(len(TOOLS))[None, :]).ravel()
    Vtr_p, Vev_p = Vtr[rowperm_tr], Vev[rowperm_ev]

    def task_tool(M):
        return M.reshape(len(M) // len(TOOLS), len(TOOLS), -1)

    Xtr_t, Xev_t = task_tool(Xtr), task_tool(Xev)
    Vtr_t, Vev_t = task_tool(Vtr), task_tool(Vev)
    Vtr_pt, Vev_pt = task_tool(Vtr_p), task_tool(Vev_p)

    # per-tool heads on [X, V] / [X] / [X, placebo V]; no interactions
    heads = {}
    for arm in ARMS:
        heads[arm] = {}
        for tj, tool in enumerate(TOOLS):
            y = np.array([c[tool] for c in corr_tr])
            if arm == "XV":
                M = np.column_stack([Xtr_t[:, tj, :], Vtr_t[:, tj]])
            elif arm == "X":
                M = Xtr_t[:, tj, :]
            else:
                M = np.column_stack([Xtr_t[:, tj, :], Vtr_pt[:, tj]])
            heads[arm][tool] = ridge_fit(M, y)

    choices, scores_log = {}, {}
    for arm in ARMS:
        sc = np.zeros((len(ev), len(TOOLS)))
        for tj, tool in enumerate(TOOLS):
            if arm == "XV":
                Me = np.column_stack([Xev_t[:, tj, :], Vev_t[:, tj]])
            elif arm == "X":
                Me = Xev_t[:, tj, :]
            else:
                Me = np.column_stack([Xev_t[:, tj, :], Vev_pt[:, tj]])
            sc[:, tj] = ridge_pred(heads[arm][tool], Me)
        scores_log[arm] = sc.tolist()
        choices[arm] = [choose(sc[i]) for i in range(len(ev))]
    spend = {a: sum(COSTS.values()) for a in ARMS}

    rec = {"seed": skey, "fold_ids": folds.tolist(), "fold_order": fold_log,
           "placebo_train_perm": plog_tr, "placebo_eval_perm": plog_ev,
           "choices": choices, "tool_scores": scores_log, "spend": spend,
           "eval_task_ids": [r["seed"] for r in ev],
           "eval_fams": [r["fam"] for r in ev],
           "device": DEV, "build_seconds": build_s, "v_seconds": v_s}
    (OUT / f"a_choices_{skey}.json").write_text(json.dumps(rec))
    log_dev("A", skey, "choices-recorded", "3 arms x 300 tasks",
            "recorded; spend=24 all arms", "choices frozen before rewards",
            "no", "OPEN-EVAL")

    corr_ev = [r["corr"] for r in ev]
    d_strata = {c: {} for c in CONTROLS}
    for i, r in enumerate(ev):
        rv = corr_ev[i][TOOLS[choices["XV"][i]]]
        for c in CONTROLS:
            rc = corr_ev[i][TOOLS[choices[c][i]]]
            d_strata[c].setdefault(r["fam"], []).append(rv - rc)
    deltas = {c: strat_delta({skey: d_strata[c]}) for c in CONTROLS}
    rec["rewards_joined"] = True
    rec["deltas"] = deltas
    (OUT / f"a_choices_{skey}.json").write_text(json.dumps(rec))
    return d_strata, deltas, time.time() - t0


def main():
    t_start = time.time()
    ENV_A = dict(ENV, torch=torch.__version__, device=DEV)
    log_dev("A", "-", "start", "prereg frozen", f"env={json.dumps(ENV_A)}",
            "B finished; A plan unchanged", "no", "RUN")
    all_strata = {c: [] for c in CONTROLS}
    per_seed = {}
    for skey in sorted(PANEL["seeds"]):
        ds, deltas, dt = run_seed(skey, PANEL["seeds"][skey], t_start)
        per_seed[skey] = {"deltas": deltas, "seconds": dt}
        for c in CONTROLS:
            for fam, arr in ds[c].items():
                all_strata[c].append((skey, fam, np.array(arr)))
        print(skey, {c: round(v, 6) for c, v in deltas.items()},
              f"{dt:.1f}s", flush=True)
    strata_meta = sorted({(s, f) for c in CONTROLS for s, f, _ in all_strata[c]})
    Dstack = []
    for s, f in strata_meta:
        cols = [next(a for ss, ff, a in all_strata[c] if ss == s and ff == f)
                for c in CONTROLS]
        Dstack.append((s, f, np.stack(cols, axis=1)))
    L, U = boot_ci(Dstack, m=len(CONTROLS))
    deltas = {c: strat_delta({s: {f: a for ss, f, a in all_strata[c] if ss == s}
                              for s in sorted(PANEL["seeds"])}) for c in CONTROLS}
    verdict = "PASS" if all(deltas[c] >= DELTA_MIN and L[j] > 0
                            for j, c in enumerate(CONTROLS)) else "INCONCLUSIVE"
    res = {"experiment": "A", "env": ENV_A, "controls": CONTROLS,
           "per_seed": per_seed, "delta": deltas,
           "L": {c: float(L[j]) for j, c in enumerate(CONTROLS)},
           "U": {c: float(U[j]) for j, c in enumerate(CONTROLS)},
           "n_boot": N_BOOT, "delta_min": DELTA_MIN, "verdict": verdict,
           "wall_seconds": time.time() - t_start,
           "script_sha256": sha(OUT / "run_a.py"),
           "common_sha256": sha(OUT / "common.py")}
    (OUT / "a_result.json").write_text(json.dumps(res, indent=2))
    log_dev("A", "-", "verdict", "PASS iff all Delta>=0.010 and L>0",
            f"{verdict}; deltas={deltas}", "single pass, Bonferroni m=2",
            "yes", "DONE")
    print(json.dumps({"verdict": verdict, "delta": deltas,
                      "L": res["L"], "U": res["U"]}, indent=2))


if __name__ == "__main__":
    main()