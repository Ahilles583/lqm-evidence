#!/usr/bin/env python3
"""G53-6 independent recompute: r(V_old_real, c_clip) and r(V_old_real, c_unclip) on D1/D2
from raw preds_real.json — own implementation, no import of author metrics code.
Also: fail/pass decomposition, per-tool r, V1/V2 saturation shares.
Saves JSON next to this script."""
import json, math, sys
import numpy as np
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


BASE = _LQM_ROOT
TOOLS_D1 = ["knn", "ridge", "gp", "arima", "ode_solver"]
TOOLS_D2 = TOOLS_D1 + ["lv_solver"]

def mase(pred, qy, sy):
    denom = np.mean(np.abs(np.array(sy) - np.mean(sy))) + 1e-6
    return float(np.mean(np.abs(np.array(pred) - np.array(qy))) / denom)

def v_old(rec, tool, tools):
    pred = np.array(rec["preds"][tool], dtype=float)
    sy = np.array(rec["sy"], dtype=float)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = 1.0 if (np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3)) else 0.0
    agree = 0
    for o in tools:
        if o == tool:
            continue
        d = np.abs(pred - np.array(rec["preds"][o], dtype=float)).mean()
        agree += int(d < 0.5)
    v2 = agree / (len(tools) - 1)
    return 0.5 * v1 + 0.5 * v2, v1, v2

def pearson(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    xm, ym = x - x.mean(), y - y.mean()
    denom = math.sqrt((xm * xm).sum() * (ym * ym).sum())
    if denom == 0:
        return float("nan")
    return float((xm * ym).sum() / denom)

def run(domain, tools, out):
    per_seed = {}
    for sk in ["seed0", "seed1", "seed2", "seed3", "seed4"]:
        rows = out[sk]
        V, C, Vc, TOOL, V1s, V2s = [], [], [], [], [], []
        for rec in rows:
            if rec.get("domain") != domain or rec.get("split") != "eval":
                continue
            for tool in tools:
                # correctness EXACTLY as shipped (p1_collect_real.py::correctness):
                # base = mean|qy - mean(sy)|; mase = mean|pred - qy| / base; c = clip(1 - mase)
                pred = np.array(rec["preds"][tool], dtype=float)
                qy = np.array(rec["qy"], dtype=float)
                sy = np.array(rec["sy"], dtype=float)
                base = np.abs(qy - sy.mean()).mean() + 1e-6
                m = float(np.abs(pred - qy).mean() / base)
                c_clip = min(max(1.0 - m, 0.0), 1.0)
                c_uncl = 1.0 - m
                v, v1, v2 = v_old(rec, tool, tools)
                V.append(v); C.append(c_clip); Vc.append(c_uncl)
                TOOL.append(tool); V1s.append(v1); V2s.append(v2)
        V = np.array(V); C = np.array(C); Vc = np.array(Vc)
        r_clip = pearson(V, C)
        r_uncl = pearson(V, Vc)
        fail = C < 0.5
        r_fail = pearson(V[fail], C[fail]) if fail.sum() > 2 else float("nan")
        r_pass = pearson(V[~fail], C[~fail]) if (~fail).sum() > 2 else float("nan")
        per_seed[sk] = dict(
            n=len(V), r_clip=round(r_clip, 4), r_unclip=round(r_uncl, 4),
            r_fail=round(r_fail, 4) if r_fail == r_fail else None,
            r_pass=round(r_pass, 4) if r_pass == r_pass else None,
            floored_share=round(float((C == 0).mean()), 4),
            v1_sat=round(float(np.mean(V1s)), 4), v2_frac=round(float(np.mean([v for v in V2s if 0 < v < 1])), 4) if any(0 < v < 1 for v in V2s) else 0.0,
            v2_mean=round(float(np.mean(V2s)), 4),
        )
    return per_seed

def main():
    data = json.load(open(f"{BASE}/results/p1/preds_real.json"))
    seeds = data["seeds"]
    # structure: seeds = {seedN: {"train": [recs], "eval": [recs]}} — verify
    first_key = list(seeds.keys())[0]
    if isinstance(seeds[first_key], dict) and "train" in seeds[first_key]:
        merged = {}
        for sk, sv in seeds.items():
            merged[sk] = list(sv.get("train", [])) + list(sv.get("eval", []))
        seeds = merged
    res = {}
    res["D1"] = run("D1", TOOLS_D1, seeds)
    res["D2"] = run("D2", TOOLS_D2, seeds)
    # aggregate means
    agg = {}
    for dom in ["D1", "D2"]:
        rs = [res[dom][s]["r_clip"] for s in res[dom]]
        agg[dom] = dict(mean_r_clip=round(float(np.mean(rs)), 4), per_seed_rs=rs)
    out = {"per_seed": res, "aggregate": agg,
           "note": "own implementation; MASE denominator uses last-value naive on support; compare to shipped D1 -0.306 / D2 -0.362"}
    path = f"{BASE}/audits/glm53_6_scripts/g53_6_recompute.json"
    json.dump(out, open(path, "w"), indent=1)
    print(json.dumps(agg, indent=1))
    for dom in ["D1", "D2"]:
        for s, v in res[dom].items():
            print(dom, s, v)

if __name__ == "__main__":
    main()
