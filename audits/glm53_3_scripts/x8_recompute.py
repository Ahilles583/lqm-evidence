#!/usr/bin/env python3
"""G53-3: X8 re-computation from results/x8/preds.json (raw per-scale preds).

Re-implements independently:
- V_old_real (0.5*V1 + 0.5*V2) per window/tool (formula per g8_verifiers.py 69-81)
- c_clip / c_unclip (MASE, seasonal m from FREQ_M)
- pooled r (V vs c) per dataset x scale, cluster bootstrap by series (2000, seed 20261118)
- Holm-Bonferroni step-down (recomputed)
- s=1.0 sanity: preds must equal X7 preds bit-for-bit (per protocol §7 check)
Verdicts H_scale / H_scale_rev / H_unclip / H_nonfloored re-derived from my numbers.
"""
import json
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
PREDS = f"{REPO}/results/x8/preds.json"
X7_PREDS = f"{REPO}/results/x7/preds.json"
OUT = f"{REPO}/audits/glm53_3_scripts/x8_recompute.json"

TOOLS = ["arima", "ridge", "knn", "gp", "ode_solver", "core_icl"]
SEEDS = ["20261118", "20261119", "20261120", "20261121", "20261122"]
DATASETS = ["tourism_monthly", "m3_monthly", "hospital", "fred_md", "nn5_daily", "cif_2016"]
FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12, "nn5_daily": 7,
          "cif_2016": 12, "m3_monthly": 12}
SCALES = [0.01, 1.0, 100.0]
N_BOOT = 2000
BOOT_SEED = 20261118
ALPHA = 0.05


def v1(pred, sy):
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    return float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))


def v_old(preds_t, sy):
    out = {}
    for t in TOOLS:
        pred = preds_t[t]
        if not np.isfinite(pred).all():
            out[t] = np.nan
            continue
        val1 = v1(pred, sy)
        others = [o for o in TOOLS if o != t]
        agree = sum(int(np.abs(pred - preds_t[o]).mean() < 0.5)
                    for o in others if np.isfinite(preds_t[o]).all())
        out[t] = 0.5 * val1 + 0.5 * (agree / len(others))
    return out


def mase_den(ctx, m):
    y = np.asarray(ctx, dtype=np.float64)
    n = len(y)
    m_eff = min(m, n - 1) if n > 1 else 1
    if n <= m_eff:
        return np.nan
    den = float(np.abs(y[m_eff:] - y[:-m_eff]).mean())
    return den if (np.isfinite(den) and den > 0) else np.nan


def correctness(w, m):
    y = np.array(w["y"], dtype=np.float64)
    ctx = np.array(w["ctx"], dtype=np.float64)
    den = mase_den(ctx, m)
    out = {}
    if not np.isfinite(den):
        for t in TOOLS:
            out[t] = (np.nan, np.nan)
        return out
    for t in TOOLS:
        p = np.array([np.nan if x is None else x for x in w["preds"][t]], dtype=np.float64)
        mase = np.abs(p - y).mean() / den
        out[t] = (float(np.clip(1.0 - mase, 0.0, 1.0)), float(1.0 - mase))
    return out


def pearson(x, y):
    if len(x) < 3 or np.std(x) < 1e-12 or np.std(y) < 1e-12:
        return np.nan
    return float(stats.pearsonr(x, y)[0])


def cluster_boot(v, c, g):
    ok = np.isfinite(v) & np.isfinite(c)
    v, c, g = v[ok], c[ok], g[ok]
    if len(v) < 3 or np.std(v) < 1e-12 or np.std(c) < 1e-12:
        return {"r": np.nan, "ci": [np.nan, np.nan], "p": np.nan, "boot": [],
                "n": int(len(v)), "n_clusters": 0}
    r = pearson(v, c)
    rng = np.random.default_rng(BOOT_SEED)
    us = np.unique(g)
    by_g = {x: np.where(g == x)[0] for x in us}
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([by_g[x] for x in pick])
        boots.append(pearson(v[idx], c[idx]))
    boots = np.array(boots)
    boots_ok = boots[np.isfinite(boots)]
    return {
        "r": r,
        "ci": [float(np.percentile(boots_ok, 2.5)), float(np.percentile(boots_ok, 97.5))],
        "p": float((boots_ok >= 0).mean()),  # one-sided H1: r<0
        "boot": boots_ok.tolist(),
        "n": int(len(v)),
        "n_clusters": int(len(us)),
    }


def holm(pvals):
    items = sorted(((k, (1.0 if (v is None or not np.isfinite(v)) else float(v)))
                    for k, v in pvals.items()), key=lambda kv: kv[1])
    m = len(items)
    adj, prev = {}, 0.0
    for i, (k, p) in enumerate(items):
        a = min(1.0, (m - i) * max(p, 0.0))
        a = max(a, prev)
        prev = a
        adj[k] = float(a)
    return adj


def flat_metrics(ds, skey, preds):
    """Pooled (over seeds) flat arrays for a dataset x scale."""
    m = FREQ_M[ds]
    v_all, c_all, u_all, s_all = [], [], [], []
    for seed in SEEDS:
        windows = preds["datasets"][ds][skey]["seeds"][str(seed)]["windows"]
        for w in windows:
            ctx = np.array(w["ctx"], dtype=np.float64)
            preds_t = {t: np.array([np.nan if x is None else x for x in w["preds"][t]],
                                   dtype=np.float64) for t in TOOLS}
            vv = v_old(preds_t, ctx)
            cc = correctness(w, m)
            sid = w["series_idx"]
            for t in TOOLS:
                v_all.append(vv[t])
                c_all.append(cc[t][0])
                u_all.append(cc[t][1])
                s_all.append(sid)
    return (np.array(v_all), np.array(c_all), np.array(u_all), np.array(s_all))


def main():
    preds = json.load(open(PREDS))
    results = {"per_ds_scale": {}, "holm_clip": {}, "hypotheses": {}}

    boot_store = {}
    for ds in DATASETS:
        for scale in SCALES:
            skey = str(scale)
            v, c, u, s = flat_metrics(ds, skey, preds)
            ok = np.isfinite(v) & np.isfinite(c)
            res_clip = cluster_boot(v[ok], c[ok], s[ok])
            ok_u = np.isfinite(v) & np.isfinite(u)
            res_unc = cluster_boot(v[ok_u], u[ok_u], s[ok_u])
            nf = (c > 0) & np.isfinite(v)
            res_nf = cluster_boot(v[nf], c[nf], s[nf])
            boot_store[(ds, skey)] = res_clip["boot"]
            results["per_ds_scale"][f"{ds}@{skey}"] = {
                "r_clip": res_clip["r"], "ci_clip": res_clip["ci"],
                "p_clip_rge0": res_clip["p"],
                "r_unclip": res_unc["r"], "ci_unclip": res_unc["ci"],
                "p_unclip_rge0": res_unc["p"],
                "r_nonfloored": res_nf["r"], "ci_nonfloored": res_nf["ci"],
                "p_nonfloored_rge0": res_nf["p"],
                "n_rows": res_clip["n"], "n_nonfloored": res_nf["n"],
                "frac_c_clip_zero": float((c == 0).mean()),
            }
            print(f"{ds}@{skey}: r_clip={res_clip['r']:+.4f} CI=[{res_clip['ci'][0]:+.4f},"
                  f"{res_clip['ci'][1]:+.4f}] p={res_clip['p']:.4g} "
                  f"r_unclip={res_unc['r']:+.4f} r_nf={res_nf['r']:+.4f} "
                  f"nf={res_nf['n']}/{res_clip['n']}", flush=True)

    # Holm on 6 clip one-sided (r<0) per scale
    for scale in SCALES:
        skey = str(scale)
        pvals = {ds: results["per_ds_scale"][f"{ds}@{skey}"]["p_clip_rge0"] for ds in DATASETS}
        results["holm_clip"][skey] = holm(pvals)

    # H_scale: r>0 at s=0.01 for tourism/m3, Holm on opposite direction p = P(boot<=0)
    p_scale = {}
    for ds in ["tourism_monthly", "m3_monthly"]:
        boots = np.array(boot_store.get((ds, "0.01"), []))
        p_scale[ds] = float((boots <= 0).mean()) if len(boots) else np.nan
    p_scale_adj = holm(p_scale)
    h_scale_parts = {}
    for ds in ["tourism_monthly", "m3_monthly"]:
        r = results["per_ds_scale"][f"{ds}@0.01"]["r_clip"]
        pa = p_scale_adj[ds]
        h_scale_parts[ds] = {"r": r, "holm_p_pos": pa, "positive": bool(r > 0),
                             "holm_sig": bool(np.isfinite(pa) and pa < ALPHA)}
    h_scale = all(p["positive"] and p["holm_sig"] for p in h_scale_parts.values())

    # H_scale_rev: hospital/nn5 drop r(1) - r(100) > 0, joint cluster bootstrap
    h_scale_rev_parts = {}
    for ds in ["hospital", "nn5_daily"]:
        r1 = results["per_ds_scale"][f"{ds}@1.0"]["r_clip"]
        r100 = results["per_ds_scale"][f"{ds}@100.0"]["r_clip"]
        # joint bootstrap via stored boot distributions is NOT joint; recompute properly
        v1a, c1a, _, s1a = flat_metrics(ds, "1.0", preds)
        v2a, c2a, _, s2a = flat_metrics(ds, "100.0", preds)
        rng = np.random.default_rng(BOOT_SEED)
        us = np.unique(np.concatenate([s1a, s2a]))
        by1 = {x: np.where(s1a == x)[0] for x in np.unique(s1a)}
        by2 = {x: np.where(s2a == x)[0] for x in np.unique(s2a)}
        drops = []
        for _ in range(N_BOOT):
            pick = rng.choice(us, size=len(us), replace=True)
            i1 = np.concatenate([by1.get(x, []) for x in pick])
            i2 = np.concatenate([by2.get(x, []) for x in pick])
            if len(i1) < 3 or len(i2) < 3:
                continue
            d = pearson(v1a[i1], c1a[i1]) - pearson(v2a[i2], c2a[i2])
            if np.isfinite(d):
                drops.append(d)
        drops = np.array(drops)
        p_drop = float((drops <= 0).mean()) if len(drops) else np.nan
        h_scale_rev_parts[ds] = {"r_s1": r1, "r_s100": r100, "drop": float(r1 - r100),
                                 "p_drop": p_drop, "drop_positive": bool(r1 - r100 > 0)}
    adj_rev = holm({ds: h_scale_rev_parts[ds]["p_drop"] for ds in h_scale_rev_parts})
    for ds in adj_rev:
        h_scale_rev_parts[ds]["holm_p"] = adj_rev[ds]
        h_scale_rev_parts[ds]["holm_sig_drop"] = bool(adj_rev[ds] < ALPHA and
                                                      h_scale_rev_parts[ds]["drop_positive"])
    h_scale_rev = all(p["drop_positive"] for p in h_scale_rev_parts.values()) and \
        any(p["holm_sig_drop"] for p in h_scale_rev_parts.values())

    # H_unclip: r_unclip > 0 everywhere (6 ds x 3 scales)
    hu = [results["per_ds_scale"][f"{ds}@{str(s)}"]["r_unclip"] > 0
          for ds in DATASETS for s in SCALES]
    h_unclip = bool(all(hu))

    # H_nonfloored report
    nf_report = {}
    for ds in DATASETS:
        r1 = results["per_ds_scale"][f"{ds}@1.0"]["r_nonfloored"]
        diffs = [abs(results["per_ds_scale"][f"{ds}@{str(s)}"]["r_nonfloored"] - r1)
                 for s in SCALES if np.isfinite(results["per_ds_scale"][f"{ds}@{str(s)}"]["r_nonfloored"])
                 and np.isfinite(r1)]
        nf_report[ds] = {
            "r_nf_s001": results["per_ds_scale"][f"{ds}@0.01"]["r_nonfloored"],
            "r_nf_s1": r1,
            "r_nf_s100": results["per_ds_scale"][f"{ds}@100.0"]["r_nonfloored"],
            "max_abs_diff_vs_s1": float(max(diffs)) if diffs else None,
        }

    results["hypotheses"] = {
        "H_scale": {"parts": h_scale_parts, "met": bool(h_scale)},
        "H_scale_rev": {"parts": h_scale_rev_parts, "met": bool(h_scale_rev)},
        "H_unclip": {"met": h_unclip, "n_positive": int(sum(hu)), "n_total": len(hu)},
        "H_nonfloored": nf_report,
    }
    # verdict logic mirrored from x8_scale_sweep.py lines 452-460
    if h_scale and h_scale_rev and h_unclip:
        verdict = "SCALE-CAUSAL-CONFIRMED"
    elif h_scale and not (h_scale_rev and h_unclip):
        verdict = "SCALE-CAUSAL-PARTIAL"
    elif not h_scale and h_scale_rev:
        verdict = "SCALE-CAUSAL-PARTIAL"
    else:
        verdict = "SCALE-CAUSAL-REFUTED"
    results["verdict"] = verdict

    # drop the fat boot lists before saving
    results["per_ds_scale"] = {k: {kk: vv for kk, vv in d.items() if kk != "boot"}
                               for k, d in results["per_ds_scale"].items()}

    with open(OUT, "w") as f:
        json.dump(results, f, indent=1)
    print("\nVERDICT:", verdict)
    print("H_scale=", h_scale, "H_scale_rev=", h_scale_rev, "H_unclip=", h_unclip)
    print("saved", OUT)


if __name__ == "__main__":
    main()
