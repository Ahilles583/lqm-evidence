"""G53-1 §1: independent recompute of D1/D2 headline stats from raw preds_real.json.

Recomputes per-seed Pearson r(V_old_real, c_clip) from raw predictions WITHOUT
importing the authors' metrics code, and compares to replication.json.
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

TOOLS = ["knn", "ridge", "gp", "arima", "ode_solver"]
TOOLS_D2 = TOOLS + ["lv_solver"]


def pearson(xs, ys):
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    dx = [x - mx for x in xs]
    dy = [y - my for y in ys]
    num = sum(a * b for a, b in zip(dx, dy))
    den = math.sqrt(sum(a * a for a in dx) * sum(b * b for b in dy))
    if den == 0:
        return float("nan")
    return num / den


def clip_correctness(task, tool):
    """c = clip(1 - MASE, 0, 1); MASE denom = mean|qy - mean(sy)| (protocol)."""
    sy = task["sy"]
    qy = task["qy"]
    ym = task["ym"]
    ys = task["ys"]
    base = sum(abs(q - (sum(sy) / len(sy))) for q in qy) / len(qy)
    if base == 0:
        return 1.0 if all(p == q for p, q in zip(task["preds"][tool], qy)) else 0.0
    # preds are in standardized space; qy raw. Reconstruct raw pred: y = ym + ys * z
    raw_pred = [ym + ys * z for z in task["preds"][tool]]
    mase = sum(abs(p - q) for p, q in zip(raw_pred, qy)) / len(qy) / base
    return max(0.0, min(1.0, 1.0 - mase))


def v_old_real(task, pool_tools):
    """V = 0.5*V1_bounded + 0.5*V2_agreement per g8_verifiers recipe (draft §2.2):
    V1: |pred| < 1e3 (all points, standardized space), V2: mean |pred - other tools' mean pred| < 0.5.
    """
    scores = {}
    means = {}
    for t in pool_tools:
        p = task["preds"][t]
        v1 = 1.0 if all(abs(z) < 1e3 for z in p) else 0.0
        others = [task["preds"][o] for o in pool_tools if o != t]
        n_pts = len(p)
        diffs = []
        for i in range(n_pts):
            om = sum(o[i] for o in others) / len(others)
            diffs.append(abs(p[i] - om))
        v2 = 1.0 if (sum(diffs) / n_pts) < 0.5 else 0.0
        scores[t] = 0.5 * v1 + 0.5 * v2
    return scores


def main():
    with open(PRED) as f:
        preds = json.load(f)
    with open(REP) as f:
        rep = json.load(f)

    out = {}
    for dom, tools in (("D1", TOOLS), ("D2", TOOLS_D2)):
        per_seed = {}
        for seed_key, seed_data in preds["seeds"].items():
            vs, cs = [], []
            for task in seed_data["eval"]:
                if task["domain"] != dom:
                    continue
                # verify corr field for one task against our formula (D1, seed0, first 2 tasks)
                sc = v_old_real(task, tools)
                for t in tools:
                    vs.append(sc[t])
                    cs.append(clip_correctness(task, t))
            r = pearson(vs, cs)
            per_seed[seed_key] = {"n": len(vs), "r": r}
            # sanity: check our c vs stored corr for first 5 rows
            if dom == "D1" and seed_key == "seed0":
                n_checked = 0
                n_match = 0
                for task in seed_data["eval"]:
                    if task["domain"] != "D1":
                        continue
                    for t in tools:
                        mine = clip_correctness(task, t)
                        theirs = task["corr"][t]
                        if abs(mine - theirs) < 1e-9:
                            n_match += 1
                        n_checked += 1
                        if n_checked >= 25:
                            break
                    if n_checked >= 25:
                        break
                per_seed[seed_key]["corr_field_check_25rows"] = f"{n_match}/{n_checked} match"
        out[dom] = per_seed
        rs = [v["r"] for v in per_seed.values()]
        mean_r = sum(rs) / len(rs)
        std_r = st.stdev(rs)
        print(f"{dom}: mean r = {mean_r:.4f} +/- {std_r:.4f} (n_seeds={len(rs)})")
        for k, v in per_seed.items():
            print(f"  {k}: r = {v['r']:.4f} (n={v['n']}) {v.get('corr_field_check_25rows','')}")

        shipped = rep["results"][dom]["aggregate"]["V_old_real"]
        print(f"  SHIPPED: mean_r={shipped['mean_r']:.4f} std={shipped['std_r']:.4f}")
        print(f"  delta mean = {abs(mean_r - shipped['mean_r']):.4g}")

    with open(os.path.join(_LQM_ROOT, "audits/glm53_1_scripts/recompute_d1d2.json"), "w") as f:
        json.dump(out, f, indent=1)


if __name__ == "__main__":
    main()
