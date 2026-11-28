"""G53-1 §1 fix: recompute with correct semantics.

Correctness (p1_collect_real.py:96-99):
  base = mean|qy - mean(sy)| + 1e-6        (standardized space, BOTH qy and sy z-scores)
  mase = mean|pred - qy| / base
  c = clip(1 - mase, 0, 1)                  (preds and qy both in standardized space)

V_old_real (p1_run_replication.py:21-27):
  v1 = all(pred in [sy.min()-3sd, sy.max()+3sd]) AND all(|pred| < 1e3)
  v2 = (1/n_others) * sum(|mean(pred - pred_other)| < 0.5)
  V = 0.5*v1 + 0.5*v2
"""

import json
import math
import statistics as st
# --- portable repo root (see tools/portable_paths.py) ---
def _lqm_root():
    import os as _os
    _env = _os.environ.get("LQM_EVIDENCE_ROOT")
    if _env:
        return _os.path.abspath(_os.path.expanduser(_env))
    _cur = _os.path.dirname(_os.path.abspath(__file__))
    while True:
        if _os.path.exists(_os.path.join(_cur, "MANIFEST")) and _os.path.exists(
            _os.path.join(_cur, "Makefile")
        ):
            return _cur
        _parent = _os.path.dirname(_cur)
        if _parent == _cur:
            raise RuntimeError("LQM repo root not found (need MANIFEST + Makefile)")
        _cur = _parent


_LQM_ROOT = _lqm_root()
import os  # noqa: E402  (bootstrap guarantees os for joined paths below)
# --- end portable repo root ---


PRED = os.path.join(_LQM_ROOT, "results/p1/preds_real.json")
REP = os.path.join(_LQM_ROOT, "results/p1/replication.json")


def pearson(xs, ys):
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return num / den if den else float("nan")


def main():
    with open(PRED) as f:
        preds = json.load(f)
    with open(REP) as f:
        rep = json.load(f)

    out = {}
    for dom in ("D1", "D2"):
        per_seed = {}
        for sk, sd in preds["seeds"].items():
            vs, cs = [], []
            corr_match = [0, 0]
            for task in sd["eval"]:
                if task["domain"] != dom:
                    continue
                sy = task["sy"]
                sy_mean = sum(sy) / len(sy)
                sy_std = (sum((x - sy_mean) ** 2 for x in sy) / len(sy)) ** 0.5
                lo, hi = min(sy) - 3 * sy_std, max(sy) + 3 * sy_std
                tools = sorted(task["preds"].keys())
                qy = task["qy"]
                base = sum(abs(q - sy_mean) for q in qy) / len(qy) + 1e-6
                for t in tools:
                    p = task["preds"][t]
                    # correctness (collect semantics)
                    mase = sum(abs(pp - q) for pp, q in zip(p, qy)) / len(qy) / base
                    c = max(0.0, min(1.0, 1.0 - mase))
                    # stored corr check
                    corr_match[0 if abs(c - task["corr"][t]) < 1e-12 else 0 + 0 if abs(c - task["corr"][t]) < 1e-12 else 1] += 0  # placeholder
                    corr_match[0] += 1 if abs(c - task["corr"][t]) < 1e-12 else 0
                    corr_match[1] += 1
                    # V_old_real (run_replication semantics)
                    v1 = 1.0 if all(lo <= pp <= hi for pp in p) and all(abs(pp) < 1e3 for pp in p) else 0.0
                    agree = sum(1 for o in tools if o != t and
                                sum(abs(a - b) for a, b in zip(p, task["preds"][o])) / len(p) < 0.5)
                    v2 = agree / (len(tools) - 1)
                    vs.append(0.5 * v1 + 0.5 * v2)
                    cs.append(c)
            r = pearson(vs, cs)
            per_seed[sk] = {"n": len(vs), "r": r, "corr_match": f"{corr_match[0]}/{corr_match[1]}"}
        rs = [v["r"] for v in per_seed.values()]
        mean_r = sum(rs) / len(rs)
        std_r = st.stdev(rs)
        print(f"{dom}: mean r = {mean_r:.4f} +/- {std_r:.4f}  (shipped {rep['results'][dom]['aggregate']['V_old_real']['mean_r']:.4f} +/- {rep['results'][dom]['aggregate']['V_old_real']['std_r']:.4f})  |delta mean| = {abs(mean_r - rep['results'][dom]['aggregate']['V_old_real']['mean_r']):.2g}")
        for k, v in per_seed.items():
            shipped_r = rep["results"][dom]["per_seed"][k.replace("seed", "seed")]["V_old_real"]["r"]
            print(f"  {k}: r = {v['r']:.6f} vs shipped {shipped_r:.6f} (delta {abs(v['r']-shipped_r):.2g}), corr-field {v['corr_match']}")
        out[dom] = per_seed

    with open(os.path.join(_LQM_ROOT, "audits/glm53_1_scripts/recompute_d1d2_v2.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
