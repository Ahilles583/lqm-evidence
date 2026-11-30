"""Independent recheck of A/B results from saved choices + shipped labels.
No import of run_a/run_b/common scoring code. Recomputes spend, paired
differences, stratified deltas, bootstrap CIs (fresh PCG64(7103), same
stratum order) and verdicts; compares to a_result.json / b_result.json.
Run: <venv python> recheck.py
"""
import json, hashlib
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
panel = json.loads((ROOT / "results/gates/g8_preds.json").read_bytes())
TOOLS = panel["tools"]
COSTS = panel["costs"]
PAIR = ["knn", "ridge"]
TOL = 1e-12


def strat_mean(per_seed_fams):
    return float(np.mean([np.mean([np.mean(v) for _, v in sorted(fs.items())])
                          for _, fs in sorted(per_seed_fams.items())]))


def recompute(exp, arms_tools, controls, m, spend_expect):
    per_seed_fams = {c: {} for c in controls}
    spend_ok, pair_ok = True, True
    n_tasks = 0
    for skey in sorted(panel["seeds"]):
        rec = json.loads((HERE / f"{exp.lower()}_choices_{skey}.json").read_bytes())
        ev = panel["seeds"][skey]["eval"]
        assert rec["eval_task_ids"] == [r["seed"] for r in ev], "unpaired IDs"
        assert rec["eval_fams"] == [r["fam"] for r in ev], "fam mismatch"
        for arm, sp in rec["spend"].items():
            if sp != spend_expect:
                spend_ok = False
        treat = "XV"
        for i, r in enumerate(ev):
            n_tasks += 1
            tv = arms_tools[rec["choices"][treat][i]]
            rv = r["corr"][tv]
            for c in controls:
                tc = arms_tools[rec["choices"][c][i]]
                d = rv - r["corr"][tc]
                per_seed_fams[c].setdefault(skey, {}).setdefault(
                    r["fam"], []).append(d)
    deltas = {c: strat_mean(per_seed_fams[c]) for c in controls}
    # bootstrap: strata sorted (seed, fam); same indices across controls
    meta = sorted({(s, f) for c in controls
                   for s, fs in per_seed_fams[c].items() for f in fs})
    D = []
    for s, f in meta:
        cols = [np.array(per_seed_fams[c][s][f]) for c in controls]
        assert len({len(x) for x in cols}) == 1
        D.append((s, f, np.stack(cols, axis=1)))
    rng = np.random.Generator(np.random.PCG64(7103))
    seeds = sorted({s for s, _, _ in D})
    fams_of = {s: sorted({f for ss, f, _ in D if ss == s}) for s in seeds}
    reps = np.empty((10000, len(controls)))
    for b in range(10000):
        per_seed = []
        for s in seeds:
            fm = []
            for f in fams_of[s]:
                arr = next(a for ss, ff, a in D if ss == s and ff == f)
                idx = rng.integers(0, arr.shape[0], size=arr.shape[0])
                fm.append(arr[idx].mean(0))
            per_seed.append(np.mean(fm, axis=0))
        reps[b] = np.mean(per_seed, axis=0)
    L = np.percentile(reps, 100 * 0.05 / m, axis=0, method="linear")
    U = np.percentile(reps, 100 * (1 - 0.05 / m), axis=0, method="linear")
    verdict = "PASS" if all(deltas[c] >= 0.010 and L[j] > 0
                            for j, c in enumerate(controls)) else "INCONCLUSIVE"
    shipped = json.loads((HERE / f"{exp.lower()}_result.json").read_bytes())
    ok = True
    for j, c in enumerate(controls):
        for key, mine in (("delta", deltas[c]), ("L", float(L[j])),
                          ("U", float(U[j]))):
            theirs = shipped[key][c]
            if abs(mine - theirs) > 1e-9:
                ok = False
                print(f"MISMATCH {exp} {c} {key}: mine={mine} shipped={theirs}")
    if verdict != shipped["verdict"]:
        ok = False
        print(f"VERDICT MISMATCH {exp}: {verdict} vs {shipped['verdict']}")
    print(exp, "spend_ok", spend_ok, "tasks", n_tasks,
          "deltas", {c: round(deltas[c], 9) for c in controls},
          "verdict", verdict, "MATCH" if ok and spend_ok else "FAIL")
    return ok and spend_ok


okB = recompute("B", PAIR, ["X", "placebo", "fixed", "raw"], 4,
                COSTS["knn"] + COSTS["ridge"])
okA = recompute("A", TOOLS, ["X", "placebo"], 2, sum(COSTS.values()))
print("ALL", "OK" if okB and okA else "FAIL")
raise SystemExit(0 if okB and okA else 1)