"""R1 independent recheck (protocol §8.5): recompute spend, all paired
differences and bootstrap from FROZEN choices; no refit, no re-choice.
Run AFTER verdict. Compares against r1_result.json; ALL OK or FAIL list.
"""
from __future__ import annotations
import gzip, json, sys
from pathlib import Path
import numpy as np
from common import (ROOT, TOOLS, COSTS, SPEND, SEEDS, STRATA,
                    N_BOOT, ALPHA, DELTA_MIN, correctness, boot_ci_clusters)
import tasks as T
from run_r1 import query_values, load_tasks, cache_path, CONTROLS

DATA = ROOT / "data/r1"
fails = []


def check(name, cond, detail=""):
    print(("OK  " if cond else "FAIL"), name, detail)
    if not cond:
        fails.append(name)


def main():
    prov = json.loads((DATA / "provenance.json").read_text())
    res = json.loads((ROOT / "results/r1/r1_result.json").read_text())
    check("protocol-sha", res["protocol_sha256"] == prov["protocol_sha256"])
    for s in STRATA:
        if s not in res["strata"]:
            continue
        d = load_tasks(s)
        ev = d["tasks"]["eval"]
        qmap = T.load_query_map(s)
        Pf = np.load(cache_path(s, "eval", "preds"))
        preds, mus, sds = Pf["preds"], Pf["mu"], Pf["sd"]
        per_seed_delta = {}
        pooled = {c: {} for c in CONTROLS}
        for seed in SEEDS:
            p = ROOT / f"results/r1/r1_choices_{s}_seed{seed}.json"
            if not p.exists():
                continue
            rec = json.loads(p.read_text())
            check(f"{s}:s{seed}:spend", all(v == SPEND for v in rec["spend"].values()))
            check(f"{s}:s{seed}:n-choices",
                  all(len(rec["choices"][a]) == len(ev) for a in rec["choices"]))
            dbc = {c: {} for c in CONTROLS}
            for i, tk in enumerate(ev):
                sup = np.asarray(tk["support"], dtype=np.float64)
                z = (sup - sup.mean()) / (sup.std() + 1e-12)
                qv = query_values(s, tk, qmap)
                qz = (qv - mus[i]) / (sds[i] + 1e-12)
                corr = [correctness(preds[i, j], qz, z)
                        for j in range(len(TOOLS))]
                rv = corr[rec["choices"]["XV"][i]]
                for c in CONTROLS:
                    diff = rv - corr[rec["choices"][c][i]]
                    dbc[c].setdefault(tk["cluster"], []).append(diff)
                    pooled[c].setdefault(tk["cluster"], []).append(diff)
            delta = {c: float(np.mean([np.mean(v) for v in dbc[c].values()]))
                     for c in CONTROLS}
            per_seed_delta[str(seed)] = delta
            for c in CONTROLS:
                check(f"{s}:s{seed}:delta-{c}",
                      abs(delta[c] - rec["delta"][c]) < 1e-12,
                      f"{delta[c]:.6f} vs {rec['delta'][c]:.6f}")
        agg = res["strata"][s]
        for c in CONTROLS:
            v = float(np.mean([per_seed_delta[k][c] for k in per_seed_delta]))
            check(f"{s}:agg-delta-{c}", abs(v - agg["delta"][c]) < 1e-12)
        stack = []
        for cl in sorted(pooled["X"]):
            cols = [np.array(pooled[c][cl]) for c in CONTROLS]
            n = min(len(a) for a in cols)
            stack.append((s, cl, np.stack([a[:n] for a in cols], axis=1)))
        m = agg["m_bonferroni"]
        L, U = boot_ci_clusters(stack, m=m)
        for j, c in enumerate(CONTROLS):
            check(f"{s}:L-{c}", abs(L[j] - agg["L"][c]) < 1e-9,
                  f"{L[j]:.6f} vs {agg['L'][c]:.6f}")
            check(f"{s}:U-{c}", abs(U[j] - agg["U"][c]) < 1e-9)
        passed = all(agg["delta"][c] >= DELTA_MIN and L[j] > 0
                     for j, c in enumerate(CONTROLS))
        check(f"{s}:verdict", ("PASS" if passed else "INCONCLUSIVE") == agg["verdict"])
    print("ALL OK" if not fails else f"FAILURES: {fails}")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()