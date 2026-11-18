#!/usr/bin/env python3
"""Parent independent check of X10 (non-overlapping D1 rebuild).

Recomputes V_old_real scores, c_clip/c_unclip/non-floored correctness and
asset-cluster bootstrap CI from the RAW saved preds (results/x10/preds_d1_nonoverlap.json),
using an INDEPENDENT implementation (not importing x10_d1_nonoverlap or g8_verifiers).
Compares against results/x10/x10_results.json bit-for-bit (tolerance 1e-9 on r).

V_old_real definition (g8_verifiers.v_old_real_scores, reproduced independently):
  V1 = 1 iff all(pred in [sy.min-3*sy.std, sy.max+3*sy.std]) AND all(|pred|<1e3)
  V2 = (#other tools with mean|pred-other|<0.5) / (#other tools)
  score = 0.5*V1 + 0.5*V2
  X10 deviation D1: a 6th tool 'core_icl' = AR(3) reference twin is added so the
  agreement denominator = 5 (g8 TOOLS has 6). We reproduce that twin here.
  Reference = arima_predict(sx,sy,qx,p=3); since sx=[t,sy] sorted by t and qx=[t,0],
  arima sorts by t -> ref == preds['arima'] (verified below).

correctness (p1_collect_real.correctness): clip(1-MASE,0,1), MASE=mean|pred-qy|/(mean|qy-mean(sy)|+1e-6).
unclip = 1-MASE (no clip). non-floored = rows with c_clip>0.
r = Pearson; CI = asset-cluster bootstrap 2000 (cluster=asset), seed 20261118 (+1/+2/+3).
"""
import json, os
import numpy as np
from scipy import stats

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREDS = os.path.join(REPO, "results/x10/preds_d1_nonoverlap.json")
RESULTS = os.path.join(REPO, "results/x10/x10_results.json")
OUT = os.path.join(REPO, "audits/parent_x10_check.json")

TOOLS5 = ["knn", "ridge", "gp", "arima", "ode_solver"]
TOOLS6 = TOOLS5 + ["core_icl"]
N_BOOT = 2000
BOOT_SEED = 20261118


def arima_ref(sy, K=32, M=16, p=3):
    """Independent AR(p) recursive forecast on standardized support sy (time-ordered).
    sx[:,0]=arange(K) already sorted; qx[:,0]=arange(K,K+M) sorted. Matches arima_predict."""
    y = np.asarray(sy, dtype=np.float64)  # already time-ordered
    if len(y) <= p:
        return np.full(M, y.mean())
    X = np.array([y[i:i + p] for i in range(len(y) - p)])
    Y = y[p:]
    w = np.linalg.lstsq(X, Y, rcond=None)[0]
    hist = list(y[-p:])
    out = np.zeros(M)
    for qi in range(M):
        nxt = float(np.dot(hist[-p:], w))
        out[qi] = nxt
        hist.append(nxt)
    return out


def v_old_independent(preds6, sy, tool):
    """Independent V_old_real (0.5*V1+0.5*V2) over 6 tools (incl core_icl twin)."""
    pred = np.asarray(preds6[tool], dtype=np.float64)
    sy = np.asarray(sy, dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in TOOLS6 if t != tool]
    agree = 0
    for o in others:
        d = np.abs(pred - np.asarray(preds6[o], dtype=np.float64)).mean()
        agree += int(d < 0.5)
    v2 = agree / len(others)
    return 0.5 * v1 + 0.5 * v2


def correctness_clip(pred, qy, sy):
    base = np.abs(qy - sy.mean()).mean() + 1e-6
    mase = np.abs(pred - qy).mean() / base
    return float(np.clip(1.0 - mase, 0.0, 1.0)), float(1.0 - mase)


def pearson(s, c):
    m = np.isfinite(s) & np.isfinite(c)
    s, c = s[m], c[m]
    if len(s) > 3 and np.std(s) > 1e-9 and np.std(c) > 1e-9:
        return float(stats.pearsonr(s, c)[0])
    return float("nan")


def asset_boot(scores, corrs, assets, seed):
    scores = np.asarray(scores, float); corrs = np.asarray(corrs, float); a = np.asarray(assets)
    m = np.isfinite(scores) & np.isfinite(corrs)
    scores, corrs, a = scores[m], corrs[m], a[m]
    r = pearson(scores, corrs)
    rng = np.random.default_rng(seed)
    ua = np.unique(a)
    by_a = {x: np.where(a == x)[0] for x in ua}
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(ua, size=len(ua), replace=True)
        idx = np.concatenate([by_a[x] for x in pick])
        ss, cc = scores[idx], corrs[idx]
        if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    boots.sort()
    if len(boots) >= 100:
        lo = boots[int(0.025 * len(boots))]
        hi = boots[min(int(0.975 * len(boots)), len(boots) - 1)]
        return r, (float(lo), float(hi))
    return r, (float("nan"), float("nan"))


def main():
    d = json.load(open(PREDS))
    child = json.load(open(RESULTS))
    wins = d["windows"]
    eval_wins = [w for w in wins if w["split"] == "eval"]

    # verify ref == arima preds (sanity for twin)
    max_ref_diff = 0.0
    rows_S, rows_Cclip, rows_Cunc, rows_NF, rows_ASSET = [], [], [], [], []
    corr_mismatch = 0
    for w in eval_wins:
        sy = np.asarray(w["sy"], float); qy = np.asarray(w["qy"], float)
        ref = arima_ref(sy)
        arima_pred = np.asarray(w["preds"]["arima"], float)
        max_ref_diff = max(max_ref_diff, float(np.max(np.abs(ref - arima_pred))))
        preds6 = {t: np.asarray(w["preds"][t], float) for t in TOOLS5}
        preds6["core_icl"] = ref  # deviation D1 twin
        for tool in TOOLS5:
            s = v_old_independent(preds6, sy, tool)
            cclip, cunc = correctness_clip(preds6[tool], qy, sy)
            # verify saved corr matches recomputed c_clip
            if abs(cclip - w["corr"][tool]) > 1e-9:
                corr_mismatch += 1
            rows_S.append(s); rows_Cclip.append(cclip); rows_Cunc.append(cunc)
            rows_NF.append(cclip > 0.0); rows_ASSET.append(w["asset"])

    S = np.array(rows_S); Cc = np.array(rows_Cclip); Cu = np.array(rows_Cunc)
    NF = np.array(rows_NF); A = np.array(rows_ASSET)

    r_clip, ci_clip = asset_boot(S, Cc, A, BOOT_SEED)
    r_unc, ci_unc = asset_boot(S, Cu, A, BOOT_SEED + 1)
    r_nf, ci_nf = asset_boot(S[NF], Cc[NF], A[NF], BOOT_SEED + 2)

    ca = child["aggregate"]["V_old_real"]
    def cmp(name, mine, theirs):
        return {"metric": name, "parent": mine, "child": theirs,
                "abs_diff": abs(mine - theirs) if np.isfinite(mine) and np.isfinite(theirs) else None}

    checks = [
        cmp("r_clip", r_clip, ca["r_clip_mean"]),
        cmp("r_unclip", r_unc, ca["r_unclip_mean"]),
        cmp("r_nonfloored", r_nf, ca["r_nonfloored_mean"]),
        cmp("ci_clip_lo", ci_clip[0], ca["ci_clip_mean"][0]),
        cmp("ci_clip_hi", ci_clip[1], ca["ci_clip_mean"][1]),
        cmp("ci_unclip_lo", ci_unc[0], ca["ci_unclip_mean"][0]),
        cmp("ci_unclip_hi", ci_unc[1], ca["ci_unclip_mean"][1]),
    ]
    max_diff = max(c["abs_diff"] for c in checks if c["abs_diff"] is not None)

    # verdict recompute (frozen rule)
    r_learn = child["aggregate"]["V_learn"]["r_mean"]
    ci_learn = child["aggregate"]["V_learn"]["ci_mean"]
    h_inv = bool(r_clip < 0 and ci_clip[1] < 0)
    h_learn = bool(r_learn > 0 and ci_learn[0] > 0)
    if h_inv and h_learn:
        verdict = "INVERSION-ROBUST-TO-OVERLAP"
    elif r_clip < 0 and ci_clip[1] > 0:
        verdict = "MIXED"
    else:
        verdict = "INVERSION-OVERLAP-ARTIFACT"

    out = {
        "source_preds": PREDS, "source_child_results": RESULTS,
        "n_eval_windows": len(eval_wins), "n_eval_rows": len(S),
        "n_eval_assets": len(np.unique(A)),
        "frac_floored": float((~NF).mean()),
        "max_ref_vs_arima_diff": max_ref_diff,
        "corr_mismatch_count": corr_mismatch,
        "checks": checks, "max_abs_diff": max_diff,
        "parent_verdict": verdict, "child_verdict": child["verdict"]["verdict"],
        "verdict_match": verdict == child["verdict"]["verdict"],
        "tolerance": 1e-9,
        "PASS": bool(max_diff < 1e-9 and corr_mismatch == 0 and verdict == child["verdict"]["verdict"]),
    }
    json.dump(out, open(OUT, "w"), indent=1)
    print(f"n_eval_windows={len(eval_wins)} n_rows={len(S)} n_assets={len(np.unique(A))} frac_floored={out['frac_floored']:.4f}")
    print(f"max_ref_vs_arima_diff={max_ref_diff:.2e} corr_mismatch={corr_mismatch}")
    for c in checks:
        print(f"  {c['metric']:14s} parent={c['parent']:+.6f} child={c['child']:+.6f} |Δ|={c['abs_diff']:.2e}")
    print(f"max_abs_diff={max_diff:.2e}")
    print(f"parent_verdict={verdict} child_verdict={child['verdict']['verdict']} match={out['verdict_match']}")
    print(f"PASS={out['PASS']}")


if __name__ == "__main__":
    main()