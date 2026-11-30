"""Experiment B: bounded purchase (knn+ridge, 2+2 units every task, all arms).
Protocol: review/ARCH-CLOSE-prereg-ab.md section B. One pass, no eval peeking
before choices are recorded. Run: <venv python> run_b.py
"""
from __future__ import annotations
import json, time
import numpy as np
from common import (PANEL, TOOLS, COSTS, PAIR, ROOT, OUT, N_BOOT, DELTA_MIN,
                    ridge_fit, ridge_pred, fold_ids, placebo_perm, strat_delta,
                    boot_ci, log_dev, ENV, sha)

ARMS = ["X", "XV", "placebo", "fixed", "raw"]
CONTROLS = ["X", "placebo", "fixed", "raw"]


def pair_R(rec):
    p = {t: np.array(rec["preds"][t], dtype=np.float64) for t in PAIR}
    R = {}
    for t in PAIR:
        o = PAIR[1 - PAIR.index(t)]
        R[t] = np.array([p[t].mean(), p[t].std(ddof=0),
                         np.abs(p[t] - p[o]).mean()])
    return R


def strip_unpaid(rec):
    """Physically remove unpaid predictions before feature construction."""
    return {"feats": rec["feats"], "fam": rec["fam"],
            "preds": {t: rec["preds"][t] for t in PAIR}}


def build_V(rows, folds, corr_tr):
    """OOF V_t: ridge of shipped corr[t] on [X, R_t]. Returns train OOF and
    a full-train refit model per tool."""
    rows = [strip_unpaid(r) for r in rows]
    X = np.array([r["feats"] for r in rows], dtype=np.float64)
    Rs = [pair_R(r) for r in rows]
    V = {t: np.zeros(len(rows)) for t in PAIR}
    models = {}
    for t in PAIR:
        M = np.column_stack([X, np.stack([R[t] for R in Rs])])
        y = np.array([c[t] for c in corr_tr])
        for f in range(5):
            tr = folds != f
            va = folds == f
            mdl = ridge_fit(M[tr], y[tr])
            V[t][va] = ridge_pred(mdl, M[va])
        models[t] = ridge_fit(M, y)
    return V, models


def eval_V(models, rows):
    rows = [strip_unpaid(r) for r in rows]
    X = np.array([r["feats"] for r in rows], dtype=np.float64)
    Rs = [pair_R(r) for r in rows]
    return {t: ridge_pred(models[t], np.column_stack(
        [X, np.stack([R[t] for R in Rs])])) for t in PAIR}


def head_scores(M_by_tool, y_by_tool):
    """Per-tool ridge heads; returns dict tool -> fitted model."""
    return {t: ridge_fit(M_by_tool[t], y_by_tool[t]) for t in PAIR}


def choose(scores):
    """argmax over available tools; ties -> first in shipped PAIR order."""
    best, bi = -np.inf, 0
    for j, t in enumerate(PAIR):
        if scores[t] > best:
            best, bi = scores[t], j
    return bi


def run_seed(skey, sdata, t_start):
    tr, ev = sdata["train"], sdata["eval"]
    corr_tr = [r["corr"] for r in tr]  # train labels only
    folds, fold_log = fold_ids(tr, skey)
    y_tr = {t: np.array([c[t] for c in corr_tr]) for t in PAIR}

    # --- V (OOF) ---
    t0 = time.time()
    Vtr, Vmodels = build_V(tr, folds, corr_tr)
    Vev = eval_V(Vmodels, ev)
    first_fold_s = time.time() - t0
    # projection after first stage: remaining work ~ 2 more seeds x (V + 5 heads)
    # conservative: full B per-seed cost estimated from this V stage x 3 (heads ~ V)
    proj = (time.time() - t_start) + first_fold_s * 3 * (3 - int(skey[-1])) * 2
    log_dev("B", skey, "timing-projection", "<=900s upper bound",
            f"{proj:.0f}s projected", "first V stage measured", "no",
            "CONTINUE" if proj <= 900 else "STOP")
    if proj > 900:
        raise SystemExit("STOP: projected wall time above prereg upper bound")

    # --- placebo permutation (independent streams, reinit per seed) ---
    ss = np.random.SeedSequence(7103).spawn(2)
    str_tr = np.random.Generator(np.random.PCG64(ss[0]))
    str_ev = np.random.Generator(np.random.PCG64(ss[1]))
    perm_tr, plog_tr = placebo_perm(len(tr), tr, str_tr)
    perm_ev, plog_ev = placebo_perm(len(ev), ev, str_ev)
    Vtr_p = {t: Vtr[t][perm_tr] for t in PAIR}
    Vev_p = {t: Vev[t][perm_ev] for t in PAIR}

    Xtr = np.array([r["feats"] for r in tr], dtype=np.float64)
    Xev = np.array([r["feats"] for r in ev], dtype=np.float64)
    Rtr = [pair_R(strip_unpaid(r)) for r in tr]
    Rev = [pair_R(strip_unpaid(r)) for r in ev]

    def mats(X, V, R, inter):
        M = {}
        for t in PAIR:
            cols = [X]
            if V is not None:
                cols.append(V[t][:, None])
            if R is not None:
                cols.append(np.stack([r[t] for r in R]))
            base = np.column_stack(cols)
            if inter:
                iv = V[t][:, None] if V is not None else np.stack([r[t] for r in R])
                # pairwise products of every X column with each V/R component
                prods = (X[:, :, None] * iv[:, None, :]).reshape(len(X), -1)
                base = np.column_stack([base, prods])
            M[t] = base
        return M

    heads = {
        "X": head_scores(mats(Xtr, None, None, False), y_tr),
        "XV": head_scores(mats(Xtr, Vtr, None, True), y_tr),
        "placebo": head_scores(mats(Xtr, Vtr_p, None, True), y_tr),
        "raw": head_scores(mats(Xtr, None, Rtr, True), y_tr),
    }
    # train-best fixed: tool with max mean train corr (ties -> shipped order)
    means = {t: float(y_tr[t].mean()) for t in PAIR}
    fixed_j = choose(means)

    # --- eval choices (NO eval corr access yet) ---
    Mev = {
        "X": mats(Xev, None, None, False),
        "XV": mats(Xev, Vev, None, True),
        "placebo": mats(Xev, Vev_p, None, True),
        "raw": mats(Xev, None, Rev, True),
    }
    choices = {}
    scores_log = {}
    for arm in ["X", "XV", "placebo", "raw"]:
        sc = {t: ridge_pred(heads[arm][t], Mev[arm][t]) for t in PAIR}
        scores_log[arm] = {t: sc[t].tolist() for t in PAIR}
        choices[arm] = [choose({t: sc[t][i] for t in PAIR}) for i in range(len(ev))]
    choices["fixed"] = [fixed_j] * len(ev)
    spend = {arm: COSTS["knn"] + COSTS["ridge"] for arm in ARMS}

    rec = {"seed": skey, "fold_ids": folds.tolist(), "fold_order": fold_log,
           "placebo_train_perm": plog_tr, "placebo_eval_perm": plog_ev,
           "fixed_tool": PAIR[fixed_j], "train_corr_means": means,
           "choices": {a: choices[a] for a in ARMS},
           "tool_scores": scores_log, "spend": spend,
           "eval_task_ids": [r["seed"] for r in ev],
           "eval_fams": [r["fam"] for r in ev]}
    (OUT / f"b_choices_{skey}.json").write_text(json.dumps(rec))
    log_dev("B", skey, "choices-recorded", "5 arms x 300 tasks",
            "recorded; spend=4 all arms", "choices frozen before rewards", "no",
            "OPEN-EVAL")

    # --- open eval corr, join rewards ---
    corr_ev = [r["corr"] for r in ev]
    d_strata = {c: {} for c in CONTROLS}
    for i, r in enumerate(ev):
        fam = r["fam"]
        rv = corr_ev[i][PAIR[choices["XV"][i]]]
        for c in CONTROLS:
            rc = corr_ev[i][PAIR[choices[c][i]]]
            d_strata[c].setdefault(fam, []).append(rv - rc)
    deltas = {c: strat_delta({skey: d_strata[c]}) for c in CONTROLS}
    rec["rewards_joined"] = True
    rec["deltas"] = deltas
    (OUT / f"b_choices_{skey}.json").write_text(json.dumps(rec))
    return d_strata, deltas, time.time() - t0


def main():
    t_start = time.time()
    log_dev("B", "-", "start", "prereg frozen", f"env={json.dumps(ENV)}",
            "preflight passed", "no", "RUN")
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
    # one bootstrap pass over stacked controls (same resample indices per arm)
    Dstack = []
    strata_meta = sorted({(s, f) for c in CONTROLS for s, f, _ in all_strata[c]})
    for s, f in strata_meta:
        cols = []
        for c in CONTROLS:
            arr = next(a for ss, ff, a in all_strata[c] if ss == s and ff == f)
            cols.append(arr)
        Dstack.append((s, f, np.stack(cols, axis=1)))
    L, U = boot_ci(Dstack, m=len(CONTROLS))
    deltas = {c: strat_delta({s: {f: a for ss, f, a in all_strata[c] if ss == s}
                              for s in sorted(PANEL["seeds"])}) for c in CONTROLS}
    verdict = "PASS" if all(deltas[c] >= DELTA_MIN and L[j] > 0
                            for j, c in enumerate(CONTROLS)) else "INCONCLUSIVE"
    res = {"experiment": "B", "env": ENV, "controls": CONTROLS,
           "per_seed": per_seed,
           "delta": deltas,
           "L": {c: float(L[j]) for j, c in enumerate(CONTROLS)},
           "U": {c: float(U[j]) for j, c in enumerate(CONTROLS)},
           "n_boot": N_BOOT, "delta_min": DELTA_MIN, "verdict": verdict,
           "wall_seconds": time.time() - t_start,
           "script_sha256": sha(OUT / "run_b.py"),
           "common_sha256": sha(OUT / "common.py")}
    (OUT / "b_result.json").write_text(json.dumps(res, indent=2))
    log_dev("B", "-", "verdict", "PASS iff all Delta>=0.010 and L>0",
            f"{verdict}; deltas={deltas}", "single pass, Bonferroni m=4",
            "yes", "DONE")
    print(json.dumps({"verdict": verdict, "delta": deltas,
                      "L": res["L"], "U": res["U"]}, indent=2))


if __name__ == "__main__":
    main()