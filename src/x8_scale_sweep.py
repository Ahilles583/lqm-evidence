#!/usr/bin/env python3
"""X8: scale-sweep on Monash — causal test of scale-dependence of V_old_real
(absolute thresholds V1=1e3 / V2=0.5) at fixed dataset identity.

Protocol (frozen, x8 protocol §2): for each of the 6 Monash datasets and each
s in {0.01, 1, 100}: multiply the ENTIRE raw series (context + future +
core_icl support pool) by s BEFORE window construction and BEFORE tools.
Tools standardize on their own context exactly as X7 (unchanged). V_old_real
is IMPORTED unmodified from src/g8_verifiers.py and applied to raw (scaled)
predictions — the absoluteness of the thresholds is what makes the sweep a
causal test.

Windows / split / seeds / tools: bit-identical to X7 (x7_run_tools).
Eval-series check: eval_series_ids must match results/x7/preds.json exactly,
else STOP before metrics (protocol §7).

Outputs:
  results/x8/preds.json      raw per dataset x scale x seed window records
  results/x8/x8_results.json r_clip / r_unclip / r_nonfloored + CI + Holm p
                             per dataset x scale; verdict per §4.
Deviation rule: any deviation is logged in results/x8/deviations.md BEFORE
metrics are computed.
"""
import importlib.util
import json, os, sys, time
import numpy as np
from scipy import stats

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "src")
sys.path.insert(0, SRC)

import x7_run_tools as x7  # load_series, make_windows, tools, run_tool, constants

OUT = os.path.join(REPO, "results", "x8")
os.makedirs(OUT, exist_ok=True)

SCALES = [0.01, 1.0, 100.0]
DATASETS = list(x7.DATASETS)
SEEDS = list(x7.SEEDS)
TOOLS = list(x7.TOOLS)
FREQ_M = {"tourism_monthly": 12, "hospital": 12, "fred_md": 12, "nn5_daily": 7,
          "cif_2016": 12, "m3_monthly": 12}
N_BOOT = 2000
BOOT_SEED = 20261118
ALPHA = 0.05
VERIFIER = "V_old_real"  # imported unmodified from g8_verifiers

# ---- import g8_verifiers (v_old_real_scores) unmodified ----
spec = importlib.util.spec_from_file_location("g8_verifiers", os.path.join(SRC, "g8_verifiers.py"))
g8 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g8)


# ---------------- metric helpers (as X7) ----------------

def mase_denominator(ctx, m):
    y = np.asarray(ctx, dtype=np.float64)
    n = len(y)
    m_eff = min(m, n - 1) if n > 1 else 1
    if n <= m_eff:
        return np.nan
    num = np.abs(y[m_eff:] - y[:-m_eff])
    den = float(num.mean())
    if not np.isfinite(den) or den <= 0:
        return np.nan
    return den


def correctness(rec_window, m):
    """c_clip = clip(1-MASE,0,1); c_unclip = 1-MASE; per tool. X7 semantics."""
    y = np.array(rec_window["y"], dtype=np.float64)
    ctx = np.array(rec_window["ctx"], dtype=np.float64)
    den = mase_denominator(ctx, m)
    out = {}
    if not np.isfinite(den):
        for t in TOOLS:
            out[t] = (np.nan, np.nan)
        return out
    for t in TOOLS:
        p = np.array([np.nan if x is None else x for x in rec_window["preds"][t]], dtype=np.float64)
        mae = np.abs(p - y).mean()
        mase = mae / den
        out[t] = (float(np.clip(1.0 - mase, 0.0, 1.0)), float(1.0 - mase))
    return out


def v_old_scores_for_windows(windows):
    """V_old_real via g8_verifiers.v_old_real_scores (imported). rec: preds + sy."""
    out = []
    for w in windows:
        ctx = np.array(w["ctx"], dtype=np.float64)
        preds = {t: np.array([np.nan if x is None else x for x in w["preds"][t]]) for t in TOOLS}
        rec = {"preds": preds, "sy": ctx}
        row = []
        for t in TOOLS:
            try:
                row.append(float(g8.v_old_real_scores(rec, t)))
            except Exception:
                row.append(np.nan)
        out.append(row)
    return out


def cluster_boot(samples, corr, sids, n_boot=N_BOOT, seed=BOOT_SEED):
    """Series-cluster bootstrap of Pearson r; returns dict with r, CI, and the
    full bootstrap distribution (needed for p-values and Holm)."""
    s = np.asarray(samples, dtype=np.float64)
    c = np.asarray(corr, dtype=np.float64)
    g = np.asarray(sids)
    ok = np.isfinite(s) & np.isfinite(c)
    s, c, g = s[ok], c[ok], g[ok]
    if len(s) < 3 or np.std(s) < 1e-12 or np.std(c) < 1e-12:
        return {"r": np.nan, "ci_lo": np.nan, "ci_hi": np.nan, "p_one_sided": np.nan,
                "boot_median": np.nan, "n": int(len(s)), "boot_r": []}
    r = float(stats.pearsonr(s, c)[0])
    rng = np.random.default_rng(seed)
    us = np.unique(g)
    by_g = {x: np.where(g == x)[0] for x in us}
    boots = []
    for _ in range(n_boot):
        pick = rng.choice(us, size=len(us), replace=True)
        idx = np.concatenate([by_g[x] for x in pick])
        ss, cc = s[idx], c[idx]
        if np.std(ss) > 1e-12 and np.std(cc) > 1e-12:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    if len(boots) < 100:
        return {"r": r, "ci_lo": np.nan, "ci_hi": np.nan, "p_one_sided": np.nan,
                "boot_median": np.nan, "n": int(len(s)), "boot_r": []}
    boots.sort()
    lo = boots[int(0.025 * len(boots))]
    hi = boots[min(int(0.975 * len(boots)), len(boots) - 1)]
    return {"r": r, "ci_lo": float(lo), "ci_hi": float(hi),
            "p_one_sided": float(np.mean(np.array(boots) >= 0)),
            "boot_median": float(np.median(boots)), "n": int(len(s)),
            "boot_r": boots}


# ---------------- Holm ----------------

def holm_adjs(pvals):
    """Holm-Bonferroni step-down on a dict {key: p}. Returns {key: adj_p}.
    NaN p-values are treated as 1.0 (no evidence) but kept as keys."""
    items = sorted(((k, (1.0 if (v is None or not np.isfinite(v)) else float(v))) for k, v in pvals.items()),
                   key=lambda kv: kv[1])
    m = len(items)
    adj = {}
    prev = 0.0
    for i, (k, p) in enumerate(items):
        a = min(1.0, (m - i) * max(p, 0.0))
        a = max(a, prev)
        prev = a
        adj[k] = float(a)
    return adj


# ---------------- scaled window construction (X8 core) ----------------

def scale_series(sers, s):
    return [y * s for y in sers]


def build_ds_records(ds, scale, x7_eval_ids):
    """Replicate x7_run_tools main() for one dataset, but on series scaled by
    `scale` BEFORE window construction. Returns (ds_rec, match) where match is
    True iff eval_series_ids == X7's bit-for-bit."""
    ids, sers = x7.load_series(ds)
    clean, kept_ids = [], []
    for sid, y in zip(ids, sers):
        if len(y) < x7.MIN_SERIES:
            continue
        fin = np.where(np.isfinite(y))[0]
        if len(fin) < x7.MIN_SERIES:
            continue
        y2 = y[fin[0]:fin[-1] + 1]
        y2 = x7.interpolate_missing(y2)
        clean.append(y2)
        kept_ids.append(sid)
    clean = clean[:x7.MAX_SERIES]
    kept_ids = kept_ids[:x7.MAX_SERIES]
    n_series_total = len(sers)

    # --- SCALE THE WHOLE SERIES BEFORE ANY WINDOWING ---
    clean = scale_series(clean, scale)

    rng = np.random.default_rng(x7.SPLIT_SEED)
    perm = rng.permutation(len(clean))
    n_sup = int(0.7 * len(clean))
    sup_idx, ev_idx = sorted(perm[:n_sup]), sorted(perm[n_sup:])
    L, H = x7.L_DEFAULT, x7.H_DEFAULT
    support_pool = []
    for i in sup_idx:
        y = clean[i]
        LL = L if len(y) >= L + H else max(12, len(y) // 3)
        if len(y) >= LL + H:
            cut = len(y) - H
            support_pool.append((y[cut - LL:cut], y[cut:cut + H]))
    ds_rec = {"n_series_total": n_series_total, "n_series_kept": len(clean),
              "n_support_series": len(sup_idx), "n_eval_series": len(ev_idx),
              "n_support_analogs": len(support_pool),
              "series_lengths": [int(len(y)) for y in clean],
              "eval_series_ids": [kept_ids[i] for i in ev_idx],
              "seeds": {}}
    match = ds_rec["eval_series_ids"] == x7_eval_ids
    return ds_rec, match, ev_idx, clean, support_pool


def run_windows(ev_idx, clean, support_pool, scale):
    """Run all tools x all windows for one (dataset, scale), per X7 seed loop.
    Returns dict seed -> window records (with ctx/y SCALED raw values)."""
    L, H = x7.L_DEFAULT, x7.H_DEFAULT
    seeds_out = {}
    for seed in SEEDS:
        srng = np.random.default_rng(seed)
        pool = [support_pool[j] for j in sorted(srng.choice(len(support_pool),
                                                            size=len(support_pool), replace=True))]
        eval_windows = []
        for i in ev_idx:
            y = clean[i]
            LL = L if len(y) >= L + H else max(12, len(y) // 3)
            if LL < 12:
                continue
            wins = x7.make_windows(y, LL, H)
            for (ctx, fut) in wins:
                rec = {"series_idx": int(i), "L": int(LL), "H": int(H),
                       "ctx": [float(x) for x in ctx],
                       "y": [float(x) for x in fut],
                       "preds": {}, "fail": {}}
                for tl in TOOLS:
                    out, fail = x7.run_tool(tl, ctx, H, pool)
                    rec["preds"][tl] = [float(x) if np.isfinite(x) else None for x in out]
                    rec["fail"][tl] = bool(fail)
                eval_windows.append(rec)
        seeds_out[str(seed)] = {"n_windows": len(eval_windows), "windows": eval_windows}
    return seeds_out


BOOT_STORE = {}  # (dataset, scale_key) -> bootstrap r distribution (for H_scale p-direction)

# ---------------- main ----------------

def main():
    t0 = time.time()
    # --- STEP 0: eval-series check vs X7 (STOP rule, protocol §7) ---
    x7_preds = json.load(open(os.path.join(REPO, "results", "x7", "preds.json")))
    all_match = True
    for ds in DATASETS:
        x7_ids = x7_preds["datasets"][ds]["eval_series_ids"]
        # rebuild (unscaled) to verify split reproduction
        ds_rec, match, _, _, _ = build_ds_records(ds, 1.0, x7_ids)
        all_match &= match
        print(f"[{time.time()-t0:.0f}s] eval-check {ds}: match={match}", flush=True)
    if not all_match:
        print("STOP: eval_series_ids do not match X7 — logging deviation, aborting before metrics.",
              flush=True)
        with open(os.path.join(OUT, "deviations.md"), "w") as f:
            f.write("# X8 deviations (pre-metric STOP)\n\n"
                    "## D0. eval_series_ids mismatch vs X7\n\n"
                    "Rebuilt split does not reproduce results/x7/preds.json eval_series_ids "
                    "bit-for-bit. Protocol §7 STOP rule triggered: no metrics computed.\n")
        sys.exit(2)

    all_preds = {"config": {"scales": SCALES, "L": x7.L_DEFAULT, "H": x7.H_DEFAULT,
                            "stride": x7.H_DEFAULT, "split_seed": x7.SPLIT_SEED,
                            "seeds": SEEDS, "max_series": x7.MAX_SERIES,
                            "tools": TOOLS, "verifier": VERIFIER},
                 "datasets": {}}
    # --- STEP 1: run tools per dataset x scale x seed ---
    for ds in DATASETS:
        x7_ids = x7_preds["datasets"][ds]["eval_series_ids"]
        ds_scales = {}
        for scale in SCALES:
            ds_rec, match, ev_idx, clean, support_pool = build_ds_records(ds, scale, x7_ids)
            assert match, f"eval ids mismatch at {ds} s={scale}"
            ds_rec["seeds"] = run_windows(ev_idx, clean, support_pool, scale)
            ds_scales[str(scale)] = ds_rec
            nwin = ds_rec["seeds"][str(SEEDS[0])]["n_windows"]
            print(f"[{time.time()-t0:.0f}s] {ds} s={scale}: windows/seed={nwin}", flush=True)
        all_preds["datasets"][ds] = ds_scales
        with open(os.path.join(OUT, "preds.json"), "w") as f:
            json.dump(all_preds, f)

    # --- STEP 2: metrics (verifier on raw scaled preds; MASE scale-invariant) ---
    results = {"config": {"n_boot": N_BOOT, "boot_seed": BOOT_SEED, "alpha": ALPHA,
                          "metrics": ["clip", "unclip", "nonfloored"], "primary": "clip",
                          "g8_verifiers_imported": True, "verifier": VERIFIER,
                          "scales": SCALES},
               "datasets": {ds: {} for ds in DATASETS},
               "holm": {}, "hypotheses": {}, "verdict": None}

    for ds in DATASETS:
        m = FREQ_M[ds]
        for scale in SCALES:
            skey = str(scale)
            windows_all = []
            v_all, c_clip_all, c_unc_all, c_nf_all, sids_all = [], [], [], [], []
            for seed in SEEDS:
                windows = all_preds["datasets"][ds][skey]["seeds"][str(seed)]["windows"]
                corr_rows = [correctness(w, m) for w in windows]
                c_clip = np.array([[cc[t][0] for t in TOOLS] for cc in corr_rows])
                c_unc = np.array([[cc[t][1] for t in TOOLS] for cc in corr_rows])
                v_old = np.array(v_old_scores_for_windows(windows))
                flat = lambda a: a.reshape(-1)
                ok = np.isfinite(flat(v_old)) & np.isfinite(flat(c_clip))
                v = flat(v_old)[ok]
                cc_ = flat(c_clip)[ok]
                cu = flat(c_unc)[ok]
                sid = np.repeat([w["series_idx"] for w in windows], len(TOOLS))[ok]
                v_all.append(v); c_clip_all.append(cc_); c_unc_all.append(cu); sids_all.append(sid)
                windows_all.append(windows)
            v = np.concatenate(v_all); c_clip = np.concatenate(c_clip_all)
            c_unc = np.concatenate(c_unc_all); sids = np.concatenate(sids_all)
            # clip metric (primary)
            res_clip = cluster_boot(v, c_clip, sids)
            # store the bootstrap distribution for H_scale direction-corrected p
            BOOT_STORE[(ds, skey)] = res_clip["boot_r"]
            # unclip metric
            ok_u = np.isfinite(v) & np.isfinite(c_unc)
            res_unc = cluster_boot(v[ok_u], c_unc[ok_u], sids[ok_u])
            # non-floored subset (c_clip > 0)
            nf = c_clip > 0
            ok_nf = nf & np.isfinite(v)
            res_nf = cluster_boot(v[ok_nf], c_clip[ok_nf], sids[ok_nf])
            results["datasets"][ds][skey] = {
                "r_clip": res_clip["r"],
                "ci_clip": [res_clip["ci_lo"], res_clip["ci_hi"]],
                "p_clip_one_sided_r_ge_0": res_clip["p_one_sided"],
                "n_rows": res_clip["n"],
                "r_unclip": res_unc["r"],
                "ci_unclip": [res_unc["ci_lo"], res_unc["ci_hi"]],
                "p_unclip_one_sided_r_ge_0": res_unc["p_one_sided"],
                "n_nonfloored": int(ok_nf.sum()),
                "r_nonfloored": res_nf["r"],
                "ci_nonfloored": [res_nf["ci_lo"], res_nf["ci_hi"]],
                "p_nonfloored_one_sided_r_ge_0": res_nf["p_one_sided"],
                "frac_c_clip_zero": float((c_clip == 0).mean()),
                "v1_finite_frac": float(np.isfinite(v).mean()),
            }
            print(f"[{time.time()-t0:.0f}s] METRIC {ds} s={skey}: r_clip={res_clip['r']:+.4f} "
                  f"CI=[{res_clip['ci_lo']:+.4f},{res_clip['ci_hi']:+.4f}] "
                  f"r_unclip={res_unc['r']:+.4f} r_nf={res_nf['r']:+.4f} "
                  f"(nf={int(ok_nf.sum())}/{len(c_clip)})", flush=True)
            with open(os.path.join(OUT, "x8_results.json"), "w") as f:
                json.dump(results, f, indent=1)

    # --- STEP 3: Holm-Bonferroni on 6 datasets within each scale (clip, one-sided r<0) ---
    for scale in SCALES:
        skey = str(scale)
        pvals = {}
        for ds in DATASETS:
            pvals[ds] = results["datasets"][ds][skey]["p_clip_one_sided_r_ge_0"]
        adj = holm_adjs(pvals)
        results["holm"][skey] = {}
        for ds in DATASETS:
            results["holm"][skey][ds] = adj[ds]
    # H_scale needs the OPPOSITE one-sided direction (H1: r > 0 at s=0.01):
    # p = P(boot r <= 0) from the same bootstrap distribution (deviations D1).
    p_scale = {}
    for ds in ["tourism_monthly", "m3_monthly"]:
        boots = np.array(BOOT_STORE.get((ds, "0.01"), []))
        p_scale[ds] = float((boots <= 0).mean()) if len(boots) > 0 else np.nan
    p_scale_adj = holm_adjs(p_scale)

    # --- STEP 4: hypotheses (§3) and verdict (§4) ---
    # H_scale: r_clip(tourism, 0.01) > 0 AND r_clip(m3, 0.01) > 0, Holm-significant
    h_scale_parts = {}
    for ds in ["tourism_monthly", "m3_monthly"]:
        r = results["datasets"][ds]["0.01"]["r_clip"]
        p_adj = p_scale_adj.get(ds, np.nan)
        h_scale_parts[ds] = {"r_clip_s001": r, "holm_p_r_pos": p_adj,
                              "positive": bool(r > 0), "holm_sig": bool(p_adj is not None and
                                                                     np.isfinite(p_adj) and p_adj < ALPHA)}
    h_scale = all(v["positive"] and v["holm_sig"] for v in h_scale_parts.values())

    # H_scale_rev: r_clip(x,100) < r_clip(x,1) for both hospital/nn5;
    # Holm-significant drop on >=1 of the two.
    # Test: drop = r(s=1) - r(s=100) > 0. p-value via one-sided bootstrap on the
    # difference distribution: resample clusters jointly, r(1) - r(100) per boot.
    h_scale_rev_parts = {}
    for ds in ["hospital", "nn5_daily"]:
        r1 = results["datasets"][ds]["1.0"]["r_clip"]
        r100 = results["datasets"][ds]["100.0"]["r_clip"]
        # joint cluster bootstrap of the drop
        p_drop = np.nan
        try:
            # rebuild pooled arrays for both scales
            arrs = {}
            for sc in [1.0, 100.0]:
                vv, cc_, ss_ = [], [], []
                for seed in SEEDS:
                    windows = all_preds["datasets"][ds][str(sc)]["seeds"][str(seed)]["windows"]
                    corr_rows = [correctness(w, m) for m in [FREQ_M[ds]] for w in windows]
                    c_clip = np.array([[cc[t][0] for t in TOOLS] for cc in corr_rows])
                    v_old = np.array(v_old_scores_for_windows(windows))
                    flat = lambda a: a.reshape(-1)
                    ok = np.isfinite(flat(v_old)) & np.isfinite(flat(c_clip))
                    vv.append(flat(v_old)[ok]); cc_.append(flat(c_clip)[ok])
                    ss_.append(np.repeat([w["series_idx"] for w in windows], len(TOOLS))[ok])
                arrs[sc] = (np.concatenate(vv), np.concatenate(cc_), np.concatenate(ss_))
            rng = np.random.default_rng(BOOT_SEED)
            us = np.unique(np.concatenate([np.unique(arrs[1.0][2]), np.unique(arrs[100.0][2])]))
            by = {sc: {x: np.where(arrs[sc][2] == x)[0] for x in np.unique(arrs[sc][2])} for sc in [1.0, 100.0]}
            drops = []
            for _ in range(N_BOOT):
                pick = rng.choice(us, size=len(us), replace=True)
                i1 = np.concatenate([by[1.0].get(x, np.array([], int)) for x in pick])
                i100 = np.concatenate([by[100.0].get(x, np.array([], int)) for x in pick])
                if len(i1) < 3 or len(i100) < 3:
                    continue
                s1, c1 = arrs[1.0][0][i1], arrs[1.0][1][i1]
                s2, c2 = arrs[100.0][0][i100], arrs[100.0][1][i100]
                if np.std(s1) > 1e-12 and np.std(c1) > 1e-12 and np.std(s2) > 1e-12 and np.std(c2) > 1e-12:
                    drops.append(float(stats.pearsonr(s1, c1)[0] - stats.pearsonr(s2, c2)[0]))
            drops = np.array(drops)
            p_drop = float((drops <= 0).mean())  # one-sided: drop > 0
        except Exception as e:
            p_drop = np.nan
        h_scale_rev_parts[ds] = {"r_clip_s1": r1, "r_clip_s100": r100,
                                 "drop": float(r1 - r100), "p_drop_one_sided": p_drop,
                                 "drop_positive": bool(r1 - r100 > 0)}
        # Holm over the 2 rev tests (family = hospital/nn5 per protocol §3)
    p_rev = {ds: h_scale_rev_parts[ds]["p_drop_one_sided"] for ds in h_scale_rev_parts}
    adj_rev = holm_adjs(p_rev)
    for ds in adj_rev:
        h_scale_rev_parts[ds]["holm_p"] = adj_rev[ds]
        h_scale_rev_parts[ds]["holm_sig_drop"] = bool(adj_rev[ds] < ALPHA and
                                                      h_scale_rev_parts[ds]["drop_positive"])
    h_scale_rev = all(v["drop_positive"] for v in h_scale_rev_parts.values()) and \
        any(v["holm_sig_drop"] for v in h_scale_rev_parts.values())

    # H_unclip: r_unclip > 0 on all 6 datasets at all 3 scales
    h_unclip_ok = []
    for ds in DATASETS:
        for scale in SCALES:
            h_unclip_ok.append(results["datasets"][ds][str(scale)]["r_unclip"] > 0)
    h_unclip = bool(all(h_unclip_ok))

    # H_nonfloored: r_nonfloored negative-ish and scale-stable: |r(s) - r(1)| small
    # Protocol §3 H_nonfloored: anti-correlation preserved within non-floored subset
    # and does not depend on scale. Report: per ds x scale r_nf; stability = max |r_nf(s) - r_nf(1)|.
    nf_report = {}
    for ds in DATASETS:
        r1 = results["datasets"][ds]["1.0"]["r_nonfloored"]
        diffs = {str(s): float(results["datasets"][ds][str(s)]["r_nonfloored"] - r1) for s in SCALES}
        nf_report[ds] = {"r_nf_s001": results["datasets"][ds]["0.01"]["r_nonfloored"],
                         "r_nf_s1": r1,
                         "r_nf_s100": results["datasets"][ds]["100.0"]["r_nonfloored"],
                         "max_abs_diff_vs_s1": float(max(abs(x) for x in diffs.values()))}

    results["hypotheses"] = {
        "H_scale": {"parts": h_scale_parts, "met": bool(h_scale)},
        "H_scale_rev": {"parts": h_scale_rev_parts, "met": bool(h_scale_rev)},
        "H_unclip": {"met": h_unclip,
                     "n_positive": int(sum(h_unclip_ok)),
                     "n_total": len(h_unclip_ok)},
        "H_nonfloored": {"per_dataset": nf_report},
    }

    # --- verdict per §4 ---
    if h_scale and h_scale_rev and h_unclip:
        verdict = "SCALE-CAUSAL-CONFIRMED"
    elif h_scale and not (h_scale_rev and h_unclip):
        verdict = "SCALE-CAUSAL-PARTIAL"
    elif not h_scale and h_scale_rev:
        verdict = "SCALE-CAUSAL-PARTIAL"
    else:
        verdict = "SCALE-CAUSAL-REFUTED"
    results["verdict"] = verdict

    with open(os.path.join(OUT, "x8_results.json"), "w") as f:
        json.dump(results, f, indent=1)
    print(f"\nVERDICT: {verdict}", flush=True)
    print(f"H_scale={h_scale} H_scale_rev={h_scale_rev} H_unclip={h_unclip}", flush=True)
    print(f"saved {OUT}/x8_results.json total {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
