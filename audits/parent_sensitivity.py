#!/usr/bin/env python3
"""Parent sensitivity table (v0.4 follow-up): V_old_real vs correctness under
three metric treatments — clipped (as shipped), unclipped, non-floored (drop rows
where clip==0) — for G8 (synthetic, standardized), P1-D1, P1-D2, and X7-Monash
recheck. Deterministic: no training, no new predictions; recomputed from shipped
preds only. Own implementations (parent), no import of child metric code.

Correctness definitions (verbatim from shipped code):
  G8 / D1 / D2: base = mean|qy - mean(sy)| + 1e-6; mase = mean|pred-qy| / base;
                c_clip = clip(1-mase, 0, 1); c_unclip = 1-mase   [train_b2.correctness]
  X7:           den = in-sample seasonal-naive MAE on ctx (m=12 monthly, 7 daily);
                same clip/unclip                                [x7_metrics.correctness]
V_old_real = 0.5*V1 + 0.5*V2, V1 = all(pred in [min(sy)-3std, max(sy)+3std]) and
all(|pred|<1e3); V2 = share of other tools with mean|pred-other| < 0.5.
"""
import json, os
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "audits", "parent_sensitivity.json")


def pearson(s, c):
    m = np.isfinite(s) & np.isfinite(c)
    s, c = s[m], c[m]
    if len(s) < 4 or np.std(s) < 1e-12 or np.std(c) < 1e-12:
        return None, int(len(s))
    return float(np.corrcoef(s, c)[0, 1]), int(len(s))


def v_old(preds, tool, sy):
    pred = np.asarray(preds[tool], dtype=np.float64)
    sy = np.asarray(sy, dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in preds if t != tool]
    agree = sum(int(np.abs(pred - np.asarray(preds[o], dtype=np.float64)).mean() < 0.5)
                for o in others)
    return 0.5 * v1 + 0.5 * agree / len(others)


def corr_pair(pred, qy, sy):
    pred = np.asarray([np.nan if x is None else x for x in pred], dtype=np.float64)
    qy = np.asarray(qy, dtype=np.float64)
    base = np.abs(qy - np.asarray(sy, dtype=np.float64).mean()).mean() + 1e-6
    mase = np.abs(pred - qy).mean() / base
    return float(np.clip(1 - mase, 0, 1)), float(1 - mase)


def seasonal_den(ctx, m):
    y = np.asarray(ctx, dtype=np.float64)
    n = len(y)
    me = min(m, n - 1) if n > 1 else 1
    if n <= me:
        return np.nan
    den = float(np.abs(y[me:] - y[:-me]).mean())
    return den if np.isfinite(den) and den > 0 else np.nan


def summarize(scores, clips, unclips):
    s = np.asarray(scores); cl = np.asarray(clips); un = np.asarray(unclips)
    r_clip, n = pearson(s, cl)
    r_unclip, _ = pearson(s, un)
    nf = cl > 0
    r_nf, n_nf = pearson(s[nf], un[nf])
    return {"r_clip": r_clip, "r_unclip": r_unclip, "r_nonfloored": r_nf,
            "n": n, "n_nonfloored": n_nf,
            "floor_share": float(np.mean(cl == 0)) if n else None}


def run_b2style(path, domains=None, label=""):
    data = json.load(open(path))
    out = {}
    for skey, sdata in data["seeds"].items():
        ev = sdata["eval"]
        groups = {}
        for rec in ev:
            key = rec.get("domain", rec.get("fam", "ALL"))
            groups.setdefault(key, []).append(rec)
        for gkey, recs in groups.items():
            if domains and gkey not in domains:
                continue
            S, CL, UN = [], [], []
            for rec in recs:
                for tool in rec["preds"]:
                    S.append(v_old(rec["preds"], tool, rec["sy"]))
                    c, u = corr_pair(rec["preds"][tool], rec["qy"], rec["sy"])
                    CL.append(c); UN.append(u)
            out.setdefault(gkey, {})[skey] = summarize(S, CL, UN)
    # aggregate across seeds
    agg = {}
    for gkey, per_seed in out.items():
        rs = lambda k: [v[k] for v in per_seed.values() if v[k] is not None]
        agg[gkey] = {
            "r_clip_mean": float(np.mean(rs("r_clip"))) if rs("r_clip") else None,
            "r_unclip_mean": float(np.mean(rs("r_unclip"))) if rs("r_unclip") else None,
            "r_nonfloored_mean": float(np.mean(rs("r_nonfloored"))) if rs("r_nonfloored") else None,
            "floor_share_mean": float(np.mean([v["floor_share"] for v in per_seed.values()])),
            "per_seed": per_seed,
        }
    return agg


def run_x7(path):
    data = json.load(open(path))
    # FREQ_M copied verbatim from src/x7_metrics.py (child mapping, parent-verified
    # bit-for-bit in parent_x7_check.py): hospital/fred_md/cif are MONTHLY m=12 too.
    FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12, "nn5_daily": 7,
              "cif_2016": 12, "m3_monthly": 12}
    out = {}
    for ds, dd in data["datasets"].items():
        m = FREQ_M[ds]
        per_seed = {}
        for skey, sd in dd["seeds"].items():
            S, CL, UN = [], [], []
            for w in sd["windows"]:
                den = seasonal_den(w["ctx"], m)
                if not np.isfinite(den):
                    continue
                y = np.asarray(w["y"], dtype=np.float64)
                for tool in w["preds"]:
                    S.append(v_old(w["preds"], tool, w["ctx"]))
                    pred = np.asarray([np.nan if x is None else x for x in w["preds"][tool]],
                                      dtype=np.float64)
                    mase = np.abs(pred - y).mean() / den
                    CL.append(float(np.clip(1 - mase, 0, 1))); UN.append(float(1 - mase))
            per_seed[skey] = summarize(S, CL, UN)
        rs = lambda k: [v[k] for v in per_seed.values() if v[k] is not None]
        out[ds] = {"r_clip_mean": float(np.mean(rs("r_clip"))),
                   "r_unclip_mean": float(np.mean(rs("r_unclip"))),
                   "r_nonfloored_mean": float(np.mean(rs("r_nonfloored"))) if rs("r_nonfloored") else None,
                   "floor_share_mean": float(np.mean([v["floor_share"] for v in per_seed.values()])),
                   "per_seed": per_seed}
    return out


def main():
    res = {}
    res["G8"] = run_b2style(os.path.join(REPO, "results/gates/g8_preds.json"))
    # G8 pooled across families (per seed), same rows
    g8data = json.load(open(os.path.join(REPO, "results/gates/g8_preds.json")))
    pooled = {}
    for skey, sdata in g8data["seeds"].items():
        S, CL, UN = [], [], []
        for rec in sdata["eval"]:
            for tool in rec["preds"]:
                S.append(v_old(rec["preds"], tool, rec["sy"]))
                c, u = corr_pair(rec["preds"][tool], rec["qy"], rec["sy"])
                CL.append(c); UN.append(u)
        pooled[skey] = summarize(S, CL, UN)
    rs = lambda k: [v[k] for v in pooled.values() if v[k] is not None]
    res["G8_pooled"] = {"r_clip_mean": float(np.mean(rs("r_clip"))),
                        "r_unclip_mean": float(np.mean(rs("r_unclip"))),
                        "r_nonfloored_mean": float(np.mean(rs("r_nonfloored"))),
                        "floor_share_mean": float(np.mean([v["floor_share"] for v in pooled.values()])),
                        "per_seed": pooled}
    p1 = run_b2style(os.path.join(REPO, "results/p1/preds_real.json"), domains={"D1", "D2"})
    res["P1"] = p1
    res["X7"] = run_x7(os.path.join(REPO, "results/x7/preds.json"))
    with open(OUT, "w") as f:
        json.dump({"note": "parent sensitivity: clip vs unclip vs non-floored; own impl",
                   "results": res}, f, indent=1)
    # compact console summary
    lines = []
    for g, v in res["G8"].items():
        lines.append(f"G8 {g}: clip={v['r_clip_mean']:+.3f} unclip={v['r_unclip_mean']:+.3f} "
                     f"nf={v['r_nonfloored_mean']:+.3f} floor={v['floor_share_mean']:.2f}")
    for g, v in res["P1"].items():
        lines.append(f"P1 {g}: clip={v['r_clip_mean']:+.3f} unclip={v['r_unclip_mean']:+.3f} "
                     f"nf={v['r_nonfloored_mean'] if v['r_nonfloored_mean'] is None else round(v['r_nonfloored_mean'],3)} "
                     f"floor={v['floor_share_mean']:.2f}")
    for g, v in res["X7"].items():
        nf = v["r_nonfloored_mean"]
        lines.append(f"X7 {g}: clip={v['r_clip_mean']:+.3f} unclip={v['r_unclip_mean']:+.3f} "
                     f"nf={'NA' if nf is None else format(nf,'+.3f')} floor={v['floor_share_mean']:.2f}")
    txt = "\n".join(lines)
    print(txt)
    with open(os.path.join(REPO, "audits", "parent_sensitivity.log"), "w") as f:
        f.write(txt + "\n")


if __name__ == "__main__":
    main()
