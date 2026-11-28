"""Parent independent check of X1 P0-1 (V_phys built on non-invariant H)
and P0-2 (clipping dependence of inversion).

System (p1_collect_real.make_d2_task): x' = a*x - b*x*y ; y' = -c*y + d*x*y, c=0.8 d=0.4.
True integral: I = d*x - c*ln(x) + b*y - a*ln(y)   (dI/dt cancels identically)
Code's H (p1_run_replication.v_phys): H = b*x - ln(x) + a*y - ln(y)

Checks:
1. drift of H vs I along TRUE trajectories (from meta, noiseless), normalized by std on support.
2. V_phys recomputed with H (paper) and with I (true), same normalization as code:
   std(H_support)+1e-6 (for I: std(I_support)+1e-6), plus no-normalization variant.
3. r(V_phys, clipped corr) and r(V_phys, unclipped 1-MASE) per seed, mean over 5 seeds.
4. r(V_old_real, clipped corr) vs r(V_old_real, unclipped) on D1 and D2 -- clipping sensitivity.

No imports from child scripts or pipeline code; formulas re-derived from source reading.
"""
import json, numpy as np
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


R = _LQM_ROOT
d = json.load(open(R + "/results/p1/preds_real.json"))
C, D = 0.8, 0.4

def pearson(a, b):
    a = np.asarray(a); b = np.asarray(b)
    if a.std() < 1e-12 or b.std() < 1e-12: return float("nan")
    return float(np.corrcoef(a, b)[0, 1])

def v_old(rec, tool):
    pred = np.array(rec["preds"][tool]); sy = np.array(rec["sy"])
    lo, hi = sy.min() - 3*sy.std(), sy.max() + 3*sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in sorted(rec["preds"]) if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others)
    return 0.5*v1 + 0.5*agree/len(others)

def unclipped(rec, tool):
    pred = np.array(rec["preds"][tool]); qy = np.array(rec["qy"]); sy = np.array(rec["sy"])
    base = np.abs(qy - sy.mean()).mean() + 1e-6
    return 1.0 - float(np.abs(pred - qy).mean()/base)

def h_val(x, y, a, b): return b*x - np.log(x) + a*y - np.log(y)
def i_val(x, y, a, b): return D*x - C*np.log(x) + b*y - a*np.log(y)

out = {}
# --- 1+2+3: D2 V_phys ---
per_seed = []
for si in range(5):
    recs = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == "D2"]
    driftH, driftI = [], []
    rows = {k: [] for k in ("corr","unc","vpH","vpI","vpH_raw","vpI_raw")}
    for rec in recs:
        m = rec["meta"]; a, b = m["a"], m["b"]
        x = np.maximum(np.array(m["prey_true"]), 1e-6)
        y = np.maximum(np.array(m["pred_true"]), 1e-6)
        K = len(rec["sy"])
        Hs = h_val(x[:K], y[:K], a, b); Is = i_val(x[:K], y[:K], a, b)
        sH, sI = Hs.std()+1e-6, Is.std()+1e-6
        # drift along the full TRUE trajectory, in support-std units
        driftH.append(float(np.abs(h_val(x,y,a,b) - m["H_support_mean"]).mean()/sH))
        driftI.append(float(np.abs(i_val(x,y,a,b) - Is.mean()).mean()/sI))
        for tool in sorted(rec["preds"]):
            pred_std = np.array(rec["preds"][tool])
            xp = np.maximum(pred_std*rec["ys"] + rec["ym"], 1e-6)
            yt = y[K:]
            H = h_val(xp, yt, a, b); I = i_val(xp, yt, a, b)
            rawH = -float(np.abs(H - m["H_support_mean"]).mean())
            rawI = -float(np.abs(I - Is.mean()).mean())
            rows["corr"].append(rec["corr"][tool])
            rows["unc"].append(unclipped(rec, tool))
            rows["vpH"].append(rawH/sH); rows["vpI"].append(rawI/sI)
            rows["vpH_raw"].append(rawH); rows["vpI_raw"].append(rawI)
    rs = {f"{v}_vs_{c}": pearson(rows[v], rows[c])
          for v in ("vpH","vpI","vpH_raw","vpI_raw") for c in ("corr","unc")}
    rs["driftH_mean"] = float(np.mean(driftH)); rs["driftI_mean"] = float(np.mean(driftI))
    per_seed.append(rs)

keys = per_seed[0].keys()
agg = {k: {"mean": float(np.nanmean([p[k] for p in per_seed])),
           "std": float(np.nanstd([p[k] for p in per_seed]))} for k in keys}
out["D2_vphys"] = {"per_seed": per_seed, "agg": agg}

# --- 4: clipping sensitivity of V_old inversion on D1/D2 ---
out["clip_sensitivity"] = {}
for dom in ("D1","D2"):
    pr = []
    for si in range(5):
        recs = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == dom]
        vo, cc, uu = [], [], []
        for rec in recs:
            for tool in sorted(rec["preds"]):
                vo.append(v_old(rec, tool)); cc.append(rec["corr"][tool]); uu.append(unclipped(rec, tool))
        nz = float(np.mean(np.array(cc) == 0))
        pr.append({"r_clip": pearson(vo, cc), "r_unclip": pearson(vo, uu), "zero_share": nz})
    out["clip_sensitivity"][dom] = {
        "per_seed": pr,
        "r_clip_mean": float(np.nanmean([p["r_clip"] for p in pr])),
        "r_unclip_mean": float(np.nanmean([p["r_unclip"] for p in pr])),
        "zero_share_mean": float(np.mean([p["zero_share"] for p in pr]))}

with open(R + "/audits/parent_x1_vphys_check.json", "w") as f:
    json.dump(out, f, indent=1)

print("=== D2 V_phys (5 seeds, mean±std) ===")
for k, v in agg.items():
    print(f"{k:24s} {v['mean']:+.4f} ± {v['std']:.4f}")
print("=== clip sensitivity (V_old) ===")
for dom, o in out["clip_sensitivity"].items():
    print(dom, "r_clip", round(o["r_clip_mean"],4), "r_unclip", round(o["r_unclip_mean"],4),
          "zero_share", round(o["zero_share_mean"],3))
print("per-seed vpI_vs_corr:", [round(p["vpI_vs_corr"],4) for p in per_seed])