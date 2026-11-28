#!/usr/bin/env python3
"""X1 audit part 3: the LV invariant check + robustness sweeps.
Key question: is H = b*prey - ln(prey) + a*pred - ln(pred) actually conserved by the
simulated system x'=a*x-b*x*y, y'=-0.8*y+0.4*x*y? The true first integral is
I = d*x - c*ln(x) + b*y - a*ln(y) with c=0.8, d=0.4.
Also: V_phys scale sensitivity, agreement-threshold sensitivity, V2-only,
train/eval D1 window overlap within seed, cross-asset return corr, t-CIs."""
import json, os, glob
import numpy as np
from scipy import stats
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


REPO = _LQM_ROOT
PREDS = os.path.join(REPO, "results/p1/preds_real.json")
OUT = os.path.join(REPO, "audits/x1_scripts/x1_recompute3_out.json")
C, D = 0.8, 0.4  # predator dynamics fixed in protocol/code

def H_paper(prey, pred, a, b):
    return b * prey - np.log(prey) + a * pred - np.log(pred)

def I_true(prey, pred, a, b):
    return D * prey - C * np.log(prey) + b * pred - a * np.log(pred)

def v_phys_generic(rec, tool, Hfun, scale_mode="protocol"):
    m = rec["meta"]; a, b = m["a"], m["b"]
    pred_std = np.array(rec["preds"][tool], dtype=np.float64)
    prey_pred = np.maximum(pred_std * rec["ys"] + rec["ym"], 1e-6)
    sy = np.array(rec["sy"], dtype=np.float64)
    K = len(sy)
    pred_true = np.maximum(np.array(m["pred_true"])[K:], 1e-6)
    Hq = Hfun(prey_pred, pred_true, a, b)
    H0 = float(np.mean(Hfun(np.maximum(np.array(m["prey_true"])[:K], 1e-6),
                            np.maximum(np.array(m["pred_true"])[:K], 1e-6), a, b)))
    if scale_mode == "protocol":
        Hs = Hfun(np.maximum(np.array(m["prey_true"])[:K], 1e-6),
                  np.maximum(np.array(m["pred_true"])[:K], 1e-6), a, b)
        scale = float(np.std(Hs)) + 1e-6
    else:
        scale = 1.0
    return float(-np.mean(np.abs(Hq - H0)) / scale)

def v2_agree_frac(rec, tool, thr):
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    others = [t for t in rec["preds"] if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o], dtype=np.float64)).mean() < thr) for o in others)
    return agree / len(others)

def v_old_thr(rec, tool, thr):
    sy = np.array(rec["sy"], dtype=np.float64)
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    return 0.5 * v1 + 0.5 * v2_agree_frac(rec, tool, thr)

def pooled(recs, scorefn):
    S, Cc = [], []
    for rec in recs:
        for t in rec["preds"]:
            S.append(scorefn(rec, t)); Cc.append(rec["corr"][t])
    return float(stats.pearsonr(np.array(S), np.array(Cc))[0])

def main():
    data = json.load(open(PREDS))
    out = {}

    # ============ 1. H conservation test ============
    print("== 1. H conservation along TRUE trajectories (D2) ==")
    drifts_paper, drifts_true = [], []
    ev = [r for r in data["seeds"]["seed0"]["eval"] if r["domain"] == "D2"][:150]
    for rec in ev:
        m = rec["meta"]; a, b = m["a"], m["b"]
        prey = np.maximum(np.array(m["prey_true"]), 1e-6)
        pred = np.maximum(np.array(m["pred_true"]), 1e-6)
        K = len(rec["sy"])
        Hp = H_paper(prey, pred, a, b)
        It = I_true(prey, pred, a, b)
        scale_p = np.std(Hp[:K]) + 1e-6
        scale_t = np.std(It[:K]) + 1e-6
        # drift of the TRUE trajectory under each candidate invariant
        drifts_paper.append(float(np.max(np.abs(Hp - Hp[:K].mean())) / scale_p))
        drifts_true.append(float(np.max(np.abs(It - It[:K].mean())) / scale_t))
    out["H_conservation"] = {
        "paper_H_drift_mean": float(np.mean(drifts_paper)),
        "paper_H_drift_median": float(np.median(drifts_paper)),
        "paper_H_drift_p90": float(np.percentile(drifts_paper, 90)),
        "true_I_drift_mean": float(np.mean(drifts_true)),
        "true_I_drift_p90": float(np.percentile(drifts_true, 90)),
        "n_tasks": len(ev),
    }
    print(json.dumps(out["H_conservation"], indent=1))

    # ============ 2. V_phys variants ============
    print("== 2. V_phys: paper H vs true invariant I vs unnormalized ==")
    vphys = {}
    for dom in ["D2"]:
        for skey, sdata in data["seeds"].items():
            ev = [r for r in sdata["eval"] if r["domain"] == dom]
            rs = {}
            for name, fn in [
                ("paper_H_norm", lambda r, t: v_phys_generic(r, t, H_paper, "protocol")),
                ("paper_H_nonorm", lambda r, t: v_phys_generic(r, t, H_paper, "no")),
                ("true_I_norm", lambda r, t: v_phys_generic(r, t, I_true, "protocol")),
                ("true_I_nonorm", lambda r, t: v_phys_generic(r, t, I_true, "no")),
            ]:
                rs[name] = pooled(ev, fn)
            vphys[skey] = rs
            print(dom, skey, json.dumps(rs))
    out["V_phys_variants"] = vphys
    for name in ["paper_H_norm", "paper_H_nonorm", "true_I_norm", "true_I_nonorm"]:
        vals = [vphys[s][name] for s in vphys]
        print(f"  MEAN {name}: {np.mean(vals):+.4f} ± {np.std(vals):.4f}")

    # ============ 3. agreement threshold + V2-only ============
    print("== 3. V_old threshold sensitivity (agreement thr) + V2-only ==")
    thr_sens = {}
    for dom in ["D1", "D2"]:
        for thr in [0.25, 0.5, 0.75, 1.0]:
            rs = []
            for skey, sdata in data["seeds"].items():
                ev = [r for r in sdata["eval"] if r["domain"] == dom]
                rs.append(pooled(ev, lambda r, t: v_old_thr(r, t, thr)))
            thr_sens[f"{dom}_thr{thr}"] = float(np.mean(rs))
        # V2 only (drop V1 entirely)
        rs = []
        for skey, sdata in data["seeds"].items():
            ev = [r for r in sdata["eval"] if r["domain"] == dom]
            rs.append(pooled(ev, lambda r, t: v2_agree_frac(r, t, 0.5)))
        thr_sens[f"{dom}_V2only"] = float(np.mean(rs))
    out["threshold_sensitivity"] = thr_sens
    print(json.dumps(thr_sens, indent=1))

    # ============ 4. D1 same-seed train/eval window overlap ============
    print("== 4. D1 train-eval window overlap within same seed ==")
    per_seed_overlap = {}
    for skey, sdata in data["seeds"].items():
        tr = {(r["asset"], tuple(np.round(np.array(r["sy"]) * r["ys"] + r["ym"], 4).tolist())) for r in sdata["train"] if r["domain"] == "D1"}
        ov = 0; tot = 0
        for rec in [r for r in sdata["eval"] if r["domain"] == "D1"]:
            ev_w = np.round(np.array(rec["sy"]) * rec["ys"] + rec["ym"], 4)
            for (asset, tr_w) in tr:
                if asset != rec["asset"]:
                    continue
                tot += 1
                tw = np.array(tr_w)
                # check any suffix-prefix overlap >= 8 days
                hit = any(np.allclose(tw[-k:], ev_w[:k]) for k in range(8, 49))
                if hit: ov += 1
        per_seed_overlap[skey] = {"train_eval_pairs": tot, "overlapping": ov,
                                  "share": float(ov / max(tot, 1))}
    out["D1_train_eval_overlap_same_seed"] = per_seed_overlap
    print(json.dumps(per_seed_overlap, indent=1))

    # ============ 5. cross-asset return correlation (53 assets) ============
    print("== 5. Cross-asset daily-return correlation, 53 D1 assets ==")
    CANDLES = os.path.join(os.environ.get("SCREENER_DATA", os.path.expanduser("~/crypto-screener/data")), "candles")
    prio = {"binance": 0, "bybit": 1, "okx": 2}
    best = {}
    for f in glob.glob(CANDLES + "/*/*_1d.json"):
        ex = f.split("/")[-2]; sym = os.path.basename(f).replace("_1d.json", "")
        base = sym.replace("-USDT-SWAP", "").replace("USDT", "")
        if base not in best or prio.get(ex, 9) < prio.get(best[base][0], 9):
            best[base] = (ex, f)
    def bar_ts(b):
        ts = int(b.get("ts", b.get("open_time", b.get("t")))) if isinstance(b, dict) else int(b[0])
        return ts // 1000 if ts > 10**12 else ts
    assets_used = data["assets"]
    rets = {}
    for base in assets_used:
        if base not in best: continue
        d = json.load(open(best[base][1]))
        bars = d if isinstance(d, list) else d.get("bars", d.get("candles", []))
        cl = {bar_ts(b) // 86400: float(b.get("close", b.get("c")) if isinstance(b, dict) else b[4]) for b in bars}
        days = sorted(cl)
        r = {days[i]: (cl[days[i]] / cl[days[i - 1]] - 1) for i in range(1, len(days))}
        rets[base] = r
    common = sorted(set.intersection(*[set(r.keys()) for r in rets.values()])) if rets else []
    if len(common) > 60:
        M = np.array([[rets[a][d] for d in common] for a in assets_used if a in rets])
        corr = np.corrcoef(M)
        iu = np.triu_indices(len(assets_used), 1)
        out["cross_asset_return_corr"] = {
            "mean_pairwise": float(np.mean(corr[iu])),
            "median_pairwise": float(np.median(corr[iu])),
            "n_common_days": len(common),
            "n_assets": M.shape[0],
        }
    else:
        out["cross_asset_return_corr"] = {"n_common_days": len(common), "skipped": True}
    print(json.dumps(out["cross_asset_return_corr"], indent=1))

    # ============ 6. t-based CIs (proper 5-seed inference) ============
    print("== 6. t-based CI vs paper's mean-of-CIs ==")
    from scipy import stats as st
    rep = json.load(open(os.path.join(REPO, "results/p1/replication.json")))
    tci = {}
    for dom in ["D1", "D2"]:
        for arm in ["V_old_real", "V_learn", "V_phys", "V_ref", "V_boot"]:
            agg = rep["results"][dom]["aggregate"].get(arm)
            if not agg: continue
            m, s = agg["mean_r"], agg["std_r"]
            lo, hi = st.t.interval(0.95, 4, loc=m, scale=s / np.sqrt(5))
            tci[f"{dom}_{arm}"] = {"mean": m, "t_ci": [float(lo), float(hi)],
                                   "paper_ci": [agg["ci_lo_mean"], agg["ci_hi_mean"]]}
    out["t_CIs"] = tci
    for k, v in tci.items():
        print(f"  {k}: mean={v['mean']:+.3f} t_CI=[{v['t_ci'][0]:+.3f},{v['t_ci'][1]:+.3f}] paper_CI=[{v['paper_ci'][0]:+.3f},{v['paper_ci'][1]:+.3f}]")

    # ============ 7. fail share ============
    fs = {}
    for dom in ["D1", "D2"]:
        shares = []
        for skey, sdata in data["seeds"].items():
            ev = [r for r in sdata["eval"] if r["domain"] == dom]
            Cc = [rec["corr"][t] for rec in ev for t in rec["preds"]]
            shares.append(float(np.mean([c < 0.5 for c in Cc])))
        fs[dom] = {"per_seed": shares, "mean": float(np.mean(shares))}
    out["fail_share"] = fs
    print("fail_share:", json.dumps(fs))

    json.dump(out, open(OUT, "w"), indent=1)
    print("saved", OUT)

if __name__ == "__main__":
    main()
