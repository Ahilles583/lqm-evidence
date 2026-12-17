"""R1 runner per frozen protocol protocols/R1-protocol.md.
Stages:
  prepare <S>   : tool preds + V features + train correctness cache (no eval outcomes)
  dev <S>       : Q2 pilot — heads on train, scored on DEV; cluster sd -> MDE_80
  choices <S> <seed> : heads on train, EVAL choices frozen to JSON (no outcomes)
  open <S> <seed>    : OPEN-EVAL — join outcomes, paired diffs (after choices frozen)
  verdict       : aggregate seeds, bootstrap, PASS/INCONCLUSIVE per protocol §7
Run: <venv python> run_r1.py <stage> [args]
"""
from __future__ import annotations
import gzip, json, sys, time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from common import (ROOT, OUT, TOOLS, COSTS, SPEND, SEEDS, STRATA,
                    N_BOOT, ALPHA, DELTA_MIN, log_dev, sha,
                    tool_preds, build_feature_rows, ridge_fit, ridge_pred,
                    temporal_folds, boot_ci_clusters, correctness)
import tasks as T
import torch
import g8_verifiers as G8

DATA = ROOT / "data/r1"
ARMS = ["XV", "X", "placebo"]
CONTROLS = ["X", "placebo"]
DEV = "mps" if torch.backends.mps.is_available() else "cpu"
Z_CONST = 2.8016  # z_{0.975}+z_{0.8}, alpha=0.05, m=2


def load_tasks(s):
    with gzip.open(DATA / f"tasks_{s}.json.gz", "rt") as f:
        return json.load(f)


def cache_path(s, split, kind):
    return DATA / f"cache_{s}_{split}_{kind}.npz"


def prepare(s):
    d = load_tasks(s)
    season = d["season"]
    for split in ("train", "dev", "eval"):
        tks = d["tasks"][split]
        cp = cache_path(s, split, "preds")
        if cp.exists():
            print(s, split, "preds cached", flush=True)
        else:
            t0 = time.time()
            preds = []
            for i, tk in enumerate(tks):
                sup = np.asarray(tk["support"], dtype=np.float64)
                mu, sd = sup.mean(), sup.std()
                z = (sup - mu) / (sd + 1e-12)
                p = tool_preds(z, (6 if s in ("S1", "S3") else 5), season)
                preds.append(np.stack([p[t] for t in TOOLS]))
                if (i + 1) % 2000 == 0:
                    print(s, split, i + 1, "/", len(tks),
                          round(time.time() - t0), "s", flush=True)
            np.savez_compressed(cp, preds=np.stack(preds),
                                mu=np.array([np.mean(t["support"]) for t in tks]),
                                sd=np.array([np.std(t["support"]) for t in tks]))
            print(s, split, "preds done", round(time.time() - t0), "s", flush=True)
        # features (no outcomes)
        fp = cache_path(s, split, "feats")
        if not fp.exists():
            t0 = time.time()
            P = np.load(cp)["preds"]
            rows_tasks = []
            for i, tk in enumerate(tks):
                sup = np.asarray(tk["support"], dtype=np.float64)
                z = (sup - sup.mean()) / (sup.std() + 1e-12)
                rows_tasks.append({"support": z,
                                   "H": 6 if s in ("S1", "S3") else 5,
                                   "season": season,
                                   "preds": {t: P[i, j] for j, t in enumerate(TOOLS)},
                                   "idx": i})
            X = build_feature_rows(rows_tasks)
            np.savez_compressed(fp, X=X)
            print(s, split, "feats done", X.shape,
                  round(time.time() - t0), "s", flush=True)
        # train correctness labels (TRAIN ONLY — dev/eval outcomes stay closed)
        if split == "train":
            lp = cache_path(s, split, "labels")
            if not lp.exists():
                # TRAIN ONLY: task builder already attached train query values
                P = np.load(cp)["preds"]
                musd = np.load(cp)
                C = np.zeros((len(tks), len(TOOLS)))
                for i, tk in enumerate(tks):
                    sup = np.asarray(tk["support"], dtype=np.float64)
                    z = (sup - sup.mean()) / (sup.std() + 1e-12)
                    qv = np.asarray(tk["query"], dtype=np.float64)
                    qz = (qv - musd["mu"][i]) / (musd["sd"][i] + 1e-12)
                    for j, t in enumerate(TOOLS):
                        C[i, j] = correctness(P[i, j], qz, z)
                np.savez_compressed(lp, C=C)
                print(s, "train labels done", flush=True)


def query_values(s, tk, qmap):
    m = qmap[tk["series"]]
    if s in ("S1", "S3"):
        return np.array([m[tk["target_ms"] + j * 3600_000] for j in range(6)])
    if s == "S2":
        # business-day grid: targets are the next H present business days
        # (window eligibility already verified contiguity Mon-Fri)
        from datetime import datetime, timedelta
        d0 = datetime.strptime(tk["target_date"], "%Y-%m-%d")
        out, d = [], d0
        while len(out) < 5:
            k = d.strftime("%Y-%m-%d")
            if k in m:
                out.append(m[k])
            d += timedelta(days=1)
            if (d - d0).days > 12:
                raise KeyError(f"query gap too large for {tk['series']} {k}")
        return np.array(out)
    from datetime import datetime, timedelta
    d0 = datetime.strptime(tk["target_date"], "%Y-%m-%d")
    return np.array([m[(d0 + timedelta(days=j)).strftime("%Y-%m-%d")]
                     for j in range(5)])


def v_learn_oof(Xtr, C, folds, Xev, seed_int):
    ntr_tasks = len(C)
    nt = len(TOOLS)
    Vtr = np.zeros((ntr_tasks * nt, nt))
    Vev = np.zeros((Xev.shape[0], nt))
    folds_rows = np.repeat(folds, nt)
    for tj in range(nt):
        y_rows = np.repeat(C[:, tj], nt).astype(np.float32)
        for f in range(5):
            tr = folds_rows != f
            va = folds_rows == f
            if va.sum() == 0 or tr.sum() == 0:
                continue
            Vtr[va, tj] = G8.train_learned_verifier(
                Xtr[tr].astype(np.float32), y_rows[tr],
                Xtr[va].astype(np.float32), seed=seed_int)
        Vev[:, tj] = G8.train_learned_verifier(
            Xtr.astype(np.float32), y_rows, Xev.astype(np.float32),
            seed=seed_int)
    return Vtr, Vev


def task_tool(M, n_tasks):
    return M.reshape(n_tasks, len(TOOLS), -1)


def placebo_perm_blocks(tasks, rng):
    """Permute whole task V-vectors within (series-month) block? Protocol:
    within (domain, calendar month of target). Domain fixed per stratum."""
    blocks = {}
    for i, tk in enumerate(tasks):
        if "target_date" in tk:
            b = tk["target_date"][:7]
        else:
            b = datetime.fromtimestamp(tk["target_ms"] / 1000,
                                       tz=timezone.utc).strftime("%Y-%m")
        blocks.setdefault(b, []).append(i)
    perm = np.arange(len(tasks))
    log = {}
    for b, idxs in sorted(blocks.items()):
        idxs = np.array(idxs)
        p = rng.permutation(idxs)
        perm[idxs] = p
        log[b] = p.tolist()
    return perm, log


def fit_heads(Xtr_t, Vtr_t, Vtr_pt, C):
    heads = {}
    for arm in ARMS:
        heads[arm] = {}
        for tj, tool in enumerate(TOOLS):
            y = C[:, tj]
            if arm == "XV":
                M = np.column_stack([Xtr_t[:, tj, :], Vtr_t[:, tj]])
            elif arm == "X":
                M = Xtr_t[:, tj, :]
            else:
                M = np.column_stack([Xtr_t[:, tj, :], Vtr_pt[:, tj]])
            heads[arm][tool] = ridge_fit(M, y)
    return heads


def score_heads(heads, Xev_t, Vev_t, Vev_pt):
    n = Xev_t.shape[0]
    scores, choices = {}, {}
    for arm in ARMS:
        sc = np.zeros((n, len(TOOLS)))
        for tj, tool in enumerate(TOOLS):
            if arm == "XV":
                Me = np.column_stack([Xev_t[:, tj, :], Vev_t[:, tj]])
            elif arm == "X":
                Me = Xev_t[:, tj, :]
            else:
                Me = np.column_stack([Xev_t[:, tj, :], Vev_pt[:, tj]])
            sc[:, tj] = ridge_pred(heads[arm][tool], Me)
        scores[arm] = sc
        choices[arm] = np.argmax(sc, axis=1).tolist()  # ties -> lower index
    return scores, choices


def prepare_heads(s, seed_int):
    d = load_tasks(s)
    tr, ev = d["tasks"]["train"], d["tasks"]["eval"]
    Xtr = np.load(cache_path(s, "train", "feats"))["X"]
    Xev = np.load(cache_path(s, "eval", "feats"))["X"]
    C = np.load(cache_path(s, "train", "labels"))["C"]
    def month_of(tk):
        if "target_date" in tk:
            return tk["target_date"][:7]
        return datetime.fromtimestamp(tk["target_ms"] / 1000,
                                      tz=timezone.utc).strftime("%Y-%m")
    folds = np.array([int(month_of(tk)[5:7]) % 5 for tk in tr], dtype=int)
    months = sorted({month_of(tk) for tk in tr})
    Vtr, Vev = v_learn_oof(Xtr, C, folds, Xev, seed_int)
    ss = np.random.SeedSequence(7103 + seed_int).spawn(2)
    perm_tr, plog_tr = placebo_perm_blocks(tr, np.random.Generator(np.random.PCG64(ss[0])))
    perm_ev, plog_ev = placebo_perm_blocks(ev, np.random.Generator(np.random.PCG64(ss[1])))
    nt = len(TOOLS)
    rp_tr = (perm_tr[:, None] * nt + np.arange(nt)[None, :]).ravel()
    rp_ev = (perm_ev[:, None] * nt + np.arange(nt)[None, :]).ravel()
    Xtr_t, Xev_t = task_tool(Xtr, len(tr)), task_tool(Xev, len(ev))
    Vtr_t, Vev_t = task_tool(Vtr, len(tr)), task_tool(Vev, len(ev))
    Vtr_pt, Vev_pt = task_tool(Vtr[rp_tr], len(tr)), task_tool(Vev[rp_ev], len(ev))
    heads = fit_heads(Xtr_t, Vtr_t, Vtr_pt, C)
    return d, heads, Xev_t, Vev_t, Vev_pt, {"train": plog_tr, "eval": plog_ev}, months


def stage_dev(s):
    """Q2 pilot: DEV outcomes only. Heads fit on train; score dev."""
    d = load_tasks(s)
    tr, dv = d["tasks"]["train"], d["tasks"]["dev"]
    Xtr = np.load(cache_path(s, "train", "feats"))["X"]
    Xdv = np.load(cache_path(s, "dev", "feats"))["X"]
    C = np.load(cache_path(s, "train", "labels"))["C"]
    def month_of(tk):
        if "target_date" in tk:
            return tk["target_date"][:7]
        return datetime.fromtimestamp(tk["target_ms"] / 1000,
                                      tz=timezone.utc).strftime("%Y-%m")
    folds = np.array([int(month_of(tk)[5:7]) % 5 for tk in tr], dtype=int)
    months = sorted({month_of(tk) for tk in tr})
    Vtr, Vdv = v_learn_oof(Xtr, C, folds, Xdv, 0)
    ss = np.random.SeedSequence(7103).spawn(2)
    perm_tr, _ = placebo_perm_blocks(tr, np.random.Generator(np.random.PCG64(ss[0])))
    perm_dv, _ = placebo_perm_blocks(dv, np.random.Generator(np.random.PCG64(ss[1])))
    nt = len(TOOLS)
    rp_tr = (perm_tr[:, None] * nt + np.arange(nt)[None, :]).ravel()
    rp_dv = (perm_dv[:, None] * nt + np.arange(nt)[None, :]).ravel()
    heads = fit_heads(task_tool(Xtr, len(tr)), task_tool(Vtr, len(tr)),
                      task_tool(Vtr[rp_tr], len(tr)), C)
    scores, choices = score_heads(heads, task_tool(Xdv, len(dv)),
                                  task_tool(Vdv, len(dv)),
                                  task_tool(Vdv[rp_dv], len(dv)))
    # DEV outcomes opened (allowed: Q2 is dev-only)
    log_dev("R1-Q2", s, "open-dev", "dev outcomes for power pilot",
            f"{len(dv)} dev tasks", "protocol §8.4", "dev-only", "OPEN-DEV")
    qmap = T.load_query_map(s)
    P = np.load(cache_path(s, "dev", "preds"))
    musd = np.load(cache_path(s, "dev", "preds"))
    d_by_cluster = {c: {} for c in CONTROLS}
    for i, tk in enumerate(dv):
        sup = np.asarray(tk["support"], dtype=np.float64)
        z = (sup - sup.mean()) / (sup.std() + 1e-12)
        qv = query_values(s, tk, qmap)
        qz = (qv - musd["mu"][i]) / (musd["sd"][i] + 1e-12)
        corr = {t: correctness(P["preds"][i, j], qz, z)
                for j, t in enumerate(TOOLS)}
        rv = corr[TOOLS[choices["XV"][i]]]
        for c in CONTROLS:
            rc = corr[TOOLS[choices[c][i]]]
            d_by_cluster[c].setdefault(tk["cluster"], []).append(rv - rc)
    inv = json.loads((ROOT / "results/r1/q1_inventory.json").read_text())
    if s == "S1":
        cl = set()
        for v in inv["S1"].values():
            if isinstance(v, dict) and "eval" in v:
                cl |= set(v["eval"].get("clusters", {}))
        n_eval = len(cl)
    else:
        n_eval = len({t["cluster"] for t in d["tasks"]["eval"]})
    out = {"stratum": s, "n_dev_tasks": len(dv), "n_eval_clusters": n_eval}
    for c in CONTROLS:
        cm = np.array([np.mean(v) for v in d_by_cluster[c].values()])
        sd = float(cm.std(ddof=1)) if len(cm) > 1 else float("nan")
        mde = Z_CONST * sd / np.sqrt(n_eval) if n_eval else float("nan")
        out[c] = {"n_dev_clusters": len(cm), "sd_cluster": sd,
                  "MDE_80": float(mde), "delta_dev": float(cm.mean()) if len(cm) else None}
    return out


def stage_choices(s, seed_int):
    t0 = time.time()
    d, heads, Xev_t, Vev_t, Vev_pt, plog, months = prepare_heads(s, seed_int)
    scores, choices = score_heads(heads, Xev_t, Vev_t, Vev_pt)
    ev = d["tasks"]["eval"]
    rec = {"stratum": s, "seed": seed_int,
           "protocol_sha256": json.loads((DATA / "provenance.json").read_text())["protocol_sha256"],
           "choices": choices, "tool_scores": {a: scores[a].tolist() for a in ARMS},
           "spend": {a: SPEND for a in ARMS},
           "eval_task_ids": [{"series": t["series"],
                              "start": t.get("start_ms", t.get("start_date")),
                              "cluster": t["cluster"]} for t in ev],
           "placebo_perm": plog, "fold_months": months,
           "device": DEV, "seconds": time.time() - t0,
           "script_sha256": sha(Path(__file__)),
           "common_sha256": sha(OUT / "common.py")}
    p = ROOT / f"results/r1/r1_choices_{s}_seed{seed_int}.json"
    p.write_text(json.dumps(rec))
    log_dev("R1-main", f"{s}:{seed_int}", "choices-recorded",
            f"3 arms x {len(ev)} tasks", f"recorded; spend={SPEND} all arms",
            "choices frozen before rewards", "no", "OPEN-EVAL")
    print(s, seed_int, "choices frozen", len(ev), "tasks",
          round(time.time() - t0), "s", flush=True)


def stage_open(s, seed_int):
    p = ROOT / f"results/r1/r1_choices_{s}_seed{seed_int}.json"
    rec = json.loads(p.read_text())
    if rec.get("rewards_joined"):
        print(s, seed_int, "already opened; skip (idempotent)", flush=True)
        return
    d = load_tasks(s)
    ev = d["tasks"]["eval"]
    qmap = T.load_query_map(s)
    Pf = np.load(cache_path(s, "eval", "preds"))
    preds, mus, sds = Pf["preds"], Pf["mu"], Pf["sd"]
    d_by_cluster = {c: {} for c in CONTROLS}
    per_task = []
    for i, tk in enumerate(ev):
        sup = np.asarray(tk["support"], dtype=np.float64)
        z = (sup - sup.mean()) / (sup.std() + 1e-12)
        qv = query_values(s, tk, qmap)
        qz = (qv - mus[i]) / (sds[i] + 1e-12)
        corr = [correctness(preds[i, j], qz, z) for j in range(len(TOOLS))]
        rv = corr[rec["choices"]["XV"][i]]
        row = {"i": i, "cluster": tk["cluster"], "corr_XV": rv}
        for c in CONTROLS:
            rc = corr[rec["choices"][c][i]]
            d_by_cluster[c].setdefault(tk["cluster"], []).append(rv - rc)
            row[f"d_{c}"] = rv - rc
        per_task.append(row)
    rec["rewards_joined"] = True
    rec["d_by_cluster"] = {c: {k: v for k, v in d_by_cluster[c].items()} for c in CONTROLS}
    rec["delta"] = {c: float(np.mean([np.mean(v) for v in d_by_cluster[c].values()]))
                    for c in CONTROLS}
    p.write_text(json.dumps(rec))
    np.savez_compressed(DATA / f"cache_{s}_seed{seed_int}_d.npz",
                        d_X=np.array([r["d_X"] for r in per_task]),
                        d_placebo=np.array([r["d_placebo"] for r in per_task]),
                        clusters=np.array([r["cluster"] for r in per_task]))
    print(s, seed_int, "OPEN-EVAL done", rec["delta"], flush=True)


def stage_verdict():
    res = {"protocol_sha256": json.loads((DATA / "provenance.json").read_text())["protocol_sha256"],
           "strata": {}, "n_boot": N_BOOT, "delta_min": DELTA_MIN}
    for s in STRATA:
        per_seed = {}
        strata_d = {c: {} for c in CONTROLS}
        for seed in SEEDS:
            p = ROOT / f"results/r1/r1_choices_{s}_seed{seed}.json"
            if not p.exists():
                continue
            rec = json.loads(p.read_text())
            assert rec.get("rewards_joined")
            per_seed[str(seed)] = rec["delta"]
            for c in CONTROLS:
                for cl, arr in rec["d_by_cluster"][c].items():
                    strata_d[c].setdefault(cl, []).extend(arr)
        if not per_seed:
            continue
        delta = {c: float(np.mean([per_seed[k][c] for k in per_seed])) for c in CONTROLS}
        # bootstrap on seed-pooled cluster diffs (equal seed weight via pooling)
        stack = []
        for cl in sorted(strata_d["X"]):
            cols = [np.array(strata_d[c][cl]) for c in CONTROLS]
            n = min(len(a) for a in cols)
            stack.append((s, cl, np.stack([a[:n] for a in cols], axis=1)))
        m = 2 if s == "S1" else 8
        L, U = boot_ci_clusters(stack, m=m)
        passed = all(delta[c] >= DELTA_MIN and L[j] > 0
                     for j, c in enumerate(CONTROLS))
        res["strata"][s] = {
            "per_seed": per_seed, "delta": delta,
            "L": {c: float(L[j]) for j, c in enumerate(CONTROLS)},
            "U": {c: float(U[j]) for j, c in enumerate(CONTROLS)},
            "m_bonferroni": m, "n_clusters": len(stack),
            "verdict": "PASS" if passed else "INCONCLUSIVE",
            "role": "primary" if s == "S1" else "replication-descriptor"}
    pooled = {c: float(np.mean([v["delta"][c] for v in res["strata"].values()]))
              for c in CONTROLS} if res["strata"] else {}
    res["pooled_delta_descriptive"] = pooled
    (ROOT / "results/r1/r1_result.json").write_text(json.dumps(res, indent=2))
    log_dev("R1-main", "-", "verdict", "PASS iff Delta>=0.010 and L>0 both controls",
            json.dumps({s: v["verdict"] for s, v in res["strata"].items()}),
            "single pass", "yes", "DONE")
    print(json.dumps({s: {"verdict": v["verdict"], "delta": v["delta"]}
                      for s, v in res["strata"].items()}, indent=2))


if __name__ == "__main__":
    stage = sys.argv[1]
    if stage == "prepare":
        prepare(sys.argv[2])
    elif stage == "dev":
        out = stage_dev(sys.argv[2])
        p = ROOT / "results/r1/q2_power.json"
        agg = json.loads(p.read_text()) if p.exists() else {}
        agg[out["stratum"]] = out
        p.write_text(json.dumps(agg, indent=2))
        print(json.dumps(out, indent=2))
    elif stage == "choices":
        stage_choices(sys.argv[2], int(sys.argv[3]))
    elif stage == "open":
        stage_open(sys.argv[2], int(sys.argv[3]))
    elif stage == "verdict":
        stage_verdict()
    else:
        raise SystemExit(f"unknown stage {stage}")