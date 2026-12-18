"""Parent audit 2: absolute correctness levels on EVAL per arm vs best fixed tool.
Critic statistician F3 verification. DESCRIPTIVE, post-hoc, no new eval opening,
no refit, no re-choices. Per-task arm correctness = C[i, choices[arm][i]] where C
is recomputed EXACTLY as stage_open (run_r1.py): z-scored support, query
standardized by cached mu/sd, clip(1-MASE). NOTE: frozen choices 'tool_scores'
are ridge HEAD PREDICTIONS, not correctness -- do not use them as outcomes.
Cluster-balanced means (equal cluster weight), seed-mean over seeds 0/1/2.
"""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "audits" / "r1_scripts"))
from common import correctness, TOOLS, SEEDS
from run_r1 import query_values, load_tasks, cache_path
import tasks as T

out = {"kind": "descriptive-post-hoc",
       "source": "frozen choices (arm selections) + eval preds cache; correctness recomputed as in stage_open",
       "note": "choices.tool_scores are ridge head predictions, NOT correctness",
       "strata": {}}
for s in ["S1", "S2", "S3", "S4"]:
    d = load_tasks(s)
    ev = d["tasks"]["eval"]
    qmap = T.load_query_map(s)
    Pf = np.load(cache_path(s, "eval", "preds"))
    preds, mus, sds = Pf["preds"], Pf["mu"], Pf["sd"]
    clusters = np.array([tk["cluster"] for tk in ev])
    uniq = sorted(set(clusters.tolist()))
    masks = [(clusters == c) for c in uniq]
    C = np.empty((len(ev), len(TOOLS)))
    for i, tk in enumerate(ev):
        sup = np.asarray(tk["support"], dtype=np.float64)
        z = (sup - sup.mean()) / (sup.std() + 1e-12)
        qv = query_values(s, tk, qmap)
        qz = (qv - mus[i]) / (sds[i] + 1e-12)
        for j in range(len(TOOLS)):
            C[i, j] = correctness(preds[i, j], qz, z)
    fixed_cb = {TOOLS[j]: float(np.mean([C[m, j].mean() for m in masks]))
                for j in range(len(TOOLS))}
    arm_cb, arm_task = {}, {}
    idx = np.arange(len(ev))
    for seed in SEEDS:
        rec = json.load(open(ROOT / "results" / "r1" / f"r1_choices_{s}_seed{seed}.json"))
        for a, ch in rec["choices"].items():
            corr = C[idx, np.array(ch)]
            arm_cb.setdefault(a, []).append(float(np.mean([corr[m].mean() for m in masks])))
            arm_task.setdefault(a, []).append(float(corr.mean()))
    arms_cb = {a: float(np.mean(v)) for a, v in arm_cb.items()}
    arms_task = {a: float(np.mean(v)) for a, v in arm_task.items()}
    best = max(fixed_cb, key=lambda k: fixed_cb[k])
    out["strata"][s] = {"cluster_balanced_arms": arms_cb, "task_mean_arms": arms_task,
                        "cluster_balanced_fixed": fixed_cb, "best_fixed": best,
                        "best_fixed_cb": fixed_cb[best],
                        "XV_minus_best_fixed_cb": arms_cb["XV"] - fixed_cb[best]}
    print(s, "arms_cb", {k: round(v, 4) for k, v in arms_cb.items()},
          "| best fixed", best, round(fixed_cb[best], 4),
          "| XV-best", round(arms_cb["XV"] - fixed_cb[best], 4), flush=True)

p = ROOT / "audits" / "parent_r1_absolute_levels.json"
json.dump(out, open(p, "w"), indent=1)
print("saved", p)