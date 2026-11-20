"""M1-v2: native log-target verifier, 3-fold series cross-fit, full eval panel.
Protocol: protocols/m1-v2-protocol.md @e5db09a (frozen before computation).
CPU only, no new data. Fixes v1 defects: normalized-target/native-eval mismatch
and degenerate test panel. Thresholds unchanged (>=log(1.03) on >=3/6 datasets).
"""
import json, os, sys, time, resource
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from x7_run_tools import (load_series, interpolate_missing, make_windows,
                          run_tool, TOOLS, MIN_SERIES, MAX_SERIES, SPLIT_SEED)

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(REPO, "results", "expansion")
os.makedirs(OUT, exist_ok=True)
DATASETS = ["tourism_monthly", "hospital", "fred_md", "nn5_daily", "cif_2016", "m3_monthly"]
SEEDS = [20261118, 20261119, 20261120, 20261121, 20261122]
B = 2000
BOOT_SEED = 20261120
LAM = 1.0
NFOLD = 3
THR = np.log(1.03)
T0 = time.time()
HARD_STOP_S = 3600

def log(msg):
    print(f"[{time.time()-T0:.0f}s] {msg}", flush=True)

def pseudo_features(ctx, pred36, tool_idx):
    pre = np.asarray(ctx[:36], dtype=np.float64)
    truth = np.asarray(ctx[36:48], dtype=np.float64)
    p = np.asarray(pred36, dtype=np.float64)
    denom = np.abs(np.diff(pre)).mean() + 1e-9
    mase_raw = np.abs(p - truth).mean() / denom
    m, s = pre.mean(), pre.std() + 1e-9
    pn, tn = (p - m) / s, (truth - m) / s
    denom_n = np.abs(np.diff((pre - m) / s)).mean() + 1e-9
    mase_scaled = np.abs(pn - tn).mean() / denom_n
    c = np.asarray(ctx, dtype=np.float64)
    cm, cs = c.mean(), c.std() + 1e-9
    trend = (c[-12:].mean() - c[:12].mean()) / cs
    onehot = np.zeros(len(TOOLS)); onehot[tool_idx] = 1.0
    return np.concatenate([[mase_raw, mase_scaled, np.log1p(abs(cm)), cs / (abs(cm) + 1e-9), trend], onehot]), mase_raw, mase_scaled

def ridge_fit(X, y, lam=LAM):
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Xs = (X - mu) / sd
    w = np.linalg.solve(Xs.T @ Xs + lam * np.eye(X.shape[1]), Xs.T @ (y - y.mean()))
    return (mu, sd, w, y.mean())

def ridge_pred(model, X):
    mu, sd, w, ym = model
    return ((X - mu) / sd) @ w + ym

def main():
    preds = json.load(open(os.path.join(REPO, "results", "x7", "preds.json")))
    results = {}
    for ds in DATASETS:
        ids, sers = load_series(ds)
        clean, kept = [], []
        for sid, y in zip(ids, sers):
            if len(y) < MIN_SERIES: continue
            fin = np.where(np.isfinite(y))[0]
            if len(fin) < MIN_SERIES: continue
            y2 = interpolate_missing(y[fin[0]:fin[-1]+1])
            clean.append(y2); kept.append(sid)
        clean, kept = clean[:MAX_SERIES], kept[:MAX_SERIES]
        rng = np.random.default_rng(SPLIT_SEED)
        perm = rng.permutation(len(clean))
        n_sup = int(0.7 * len(clean))
        sup_idx, ev_idx = sorted(perm[:n_sup]), sorted(perm[n_sup:])
        L, H = 48, 12
        support_pool = []
        sup_err = np.zeros(len(TOOLS))
        for i in sup_idx:
            y = clean[i]
            LL = L if len(y) >= L + H else max(12, len(y)//3)
            if len(y) >= LL + H:
                cut = len(y) - H
                support_pool.append((y[cut-LL:cut], y[cut:cut+H]))
            if LL < 12: continue
            for ctx, fut in make_windows(y, LL, H):
                for ti, tl in enumerate(TOOLS):
                    out, fail = run_tool(tl, ctx, H, support_pool)
                    if not fail:
                        sup_err[ti] += float(((out - fut)**2).mean())
        fixed_tool = int(np.argmin(sup_err))
        ds_meta = preds["datasets"][ds]
        eval_ids = ds_meta["eval_series_ids"]
        order = sorted(range(len(eval_ids)), key=lambda j: eval_ids[j])
        fold_of = {}
        for pos, j in enumerate(order):
            fold_of[ev_idx[j]] = pos % NFOLD
        ds_res = {"fixed_tool": TOOLS[fixed_tool], "seeds": {}}
        for seed in SEEDS:
            if time.time() - T0 > HARD_STOP_S:
                log("HARD STOP"); break
            srng = np.random.default_rng(seed)
            pool = [support_pool[j] for j in sorted(srng.choice(len(support_pool), size=len(support_pool), replace=True))]
            windows = ds_meta["seeds"][str(seed)]["windows"]
            F, MSE, SID, MRAW, MSCALED, FAIL = [], [], [], [], [], []
            for w in windows:
                if len(w["ctx"]) != 48 or len(w["y"]) != 12: continue
                ctx = np.asarray(w["ctx"]); y = np.asarray(w["y"])
                feats = np.zeros((len(TOOLS), 5 + len(TOOLS)))
                mraw = np.zeros(len(TOOLS)); msc = np.zeros(len(TOOLS))
                fails = np.zeros(len(TOOLS), dtype=bool)
                mse = np.zeros(len(TOOLS))
                for ti, tl in enumerate(TOOLS):
                    p_eval = w["preds"][tl]
                    fails[ti] = w["fail"][tl] or any(v is None for v in p_eval)
                    pe = np.asarray([v if v is not None else np.nan for v in p_eval])
                    mse[ti] = float(((pe - y)**2).mean()) if not fails[ti] else np.inf
                    out36, f36 = run_tool(tl, ctx[:36], 12, pool)
                    if f36 or not np.all(np.isfinite(out36)):
                        out36 = np.full(12, ctx[:36].mean())
                    feats[ti], mraw[ti], msc[ti] = pseudo_features(ctx, out36, ti)
                F.append(feats); MSE.append(mse); SID.append(w["series_idx"])
                MRAW.append(mraw); MSCALED.append(msc); FAIL.append(fails)
            F = np.array(F); MSE = np.array(MSE); SID = np.array(SID)
            MRAW = np.array(MRAW); MSCALED = np.array(MSCALED); FAIL = np.array(FAIL)
            n = len(F)
            # primary windows: fixed tool not failed and finite
            valid = ~FAIL[:, fixed_tool] & np.isfinite(MSE[:, fixed_tool])
            folds = np.array([fold_of.get(s, -1) for s in SID])
            sel_v = np.full(n, -1, dtype=int); sel_pl = np.full(n, -1, dtype=int)
            ylog = np.log1p(np.where(np.isfinite(MSE), MSE, 0.0))
            for f in range(NFOLD):
                tr = folds != f; te = folds == f
                if te.sum() == 0 or tr.sum() == 0: continue
                Xtr = F[tr].reshape(-1, F.shape[2]); ytr = ylog[tr].reshape(-1)
                ok = np.isfinite(MSE[tr]).reshape(-1)
                model = ridge_fit(Xtr[ok], ytr[ok])
                ypl = ytr.copy(); sids_tr = np.repeat(SID[tr], len(TOOLS))
                prng = np.random.default_rng(seed + 555 + f)
                for s in np.unique(sids_tr):
                    m = sids_tr == s
                    ypl[m] = ytr[m][prng.permutation(m.sum())]
                model_pl = ridge_fit(Xtr[ok], ypl[ok])
                Xte = F[te].reshape(-1, F.shape[2])
                pv = ridge_pred(model, Xte).reshape(te.sum(), len(TOOLS))
                pp = ridge_pred(model_pl, Xte).reshape(te.sum(), len(TOOLS))
                pv[FAIL[te]] = np.inf; pp[FAIL[te]] = np.inf
                sel_v[te] = pv.argmin(1); sel_pl[te] = pp.argmin(1)
            mraw_s = MRAW.copy(); mraw_s[FAIL] = np.inf
            msc_s = MSCALED.copy(); msc_s[FAIL] = np.inf
            sel = {
                "fixed": np.full(n, fixed_tool),
                "raw_pseudo": mraw_s.argmin(1),
                "scaled_pseudo": msc_s.argmin(1),
                "verifier": sel_v,
                "placebo_verifier": sel_pl,
                "oracle": np.where(FAIL, np.inf, MSE).argmin(1),
            }
            idx = np.where(valid & (sel_v >= 0))[0]
            excl = int(n - len(idx))
            mf = MSE[idx, fixed_tool]
            mse_arm = {k: MSE[idx, v[idx]] for k, v in sel.items()}
            lr = {k: np.log(np.maximum(mf, 1e-300) / np.maximum(v, 1e-300)) for k, v in mse_arm.items() if k != "fixed"}
            # winsorized native ratio (secondary): cap per-window MSE at Q99 of fixed
            cap = np.percentile(mf, 99)
            wr = {k: float(np.minimum(v, cap).mean() / np.minimum(mf, cap).mean()) for k, v in mse_arm.items()}
            sids_i = SID[idx]; uniq = np.unique(sids_i)
            brng = np.random.default_rng(BOOT_SEED + seed)
            ci = {}
            for k, vals in lr.items():
                boot = []
                for _ in range(B):
                    pick = brng.choice(uniq, size=len(uniq), replace=True)
                    ii = np.concatenate([np.where(sids_i == s)[0] for s in pick])
                    boot.append(vals[ii].mean())
                ci[k] = {"mean": float(vals.mean()), "ci_lo": float(np.percentile(boot, 2.5)), "ci_hi": float(np.percentile(boot, 97.5))}
            ds_res["seeds"][str(seed)] = {
                "n_windows": n, "n_primary_windows": len(idx), "excluded_w": excl,
                "logratio_vs_fixed": ci, "winsorized_mse_ratio": wr,
                "changed_frac_verifier_vs_fixed": float((sel_v[idx] != fixed_tool).mean()),
            }
            log(f"{ds} seed {seed}: n={len(idx)} verifier_lr={ci['verifier']['mean']:.4f} [{ci['verifier']['ci_lo']:.4f},{ci['verifier']['ci_hi']:.4f}]")
        agg = {}
        for k in ["raw_pseudo", "scaled_pseudo", "verifier", "placebo_verifier", "oracle"]:
            agg[k] = float(np.mean([ds_res["seeds"][str(s)]["logratio_vs_fixed"][k]["mean"] for s in SEEDS if str(s) in ds_res["seeds"]]))
        ds_res["logratio_mean_over_seeds"] = agg
        results[ds] = ds_res
        log(f"{ds} DONE: verifier={agg['verifier']:.4f} placebo={agg['placebo_verifier']:.4f} oracle={agg['oracle']:.4f}")
        json.dump(results, open(os.path.join(OUT, "m1v2_results.json"), "w"), indent=1)
    per_ds = {ds: results[ds]["logratio_mean_over_seeds"]["verifier"] for ds in DATASETS}
    primary = float(np.mean(list(per_ds.values())))
    n_ge = sum(1 for v in per_ds.values() if v >= THR)
    brng = np.random.default_rng(BOOT_SEED)
    names = list(per_ds.keys())
    boot = [np.mean([per_ds[names[i]] for i in brng.choice(len(names), size=len(names), replace=True)]) for _ in range(B)]
    lo, hi = float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))
    placebo_mean = float(np.mean([results[ds]["logratio_mean_over_seeds"]["placebo_verifier"] for ds in DATASETS]))
    if placebo_mean > 0.03:
        verdict = "INVALID"
    elif lo > 0 and n_ge >= 3:
        verdict = "M1V2-POSITIVE"
    elif hi < 0:
        verdict = "M1V2-NEGATIVE"
    else:
        verdict = "M1V2-INCONCLUSIVE"
    summary = {"protocol": "m1-v2-protocol.md@e5db09a",
               "primary_logratio": primary, "ci_lo": lo, "ci_hi": hi,
               "ci_note": "dataset-cluster bootstrap (6 clusters) over seed-mean series-clustered log-ratios",
               "per_dataset_logratio": per_ds, "threshold": float(THR), "n_datasets_ge_thr": n_ge,
               "placebo_mean_logratio": placebo_mean, "verdict": verdict,
               "wall_s": round(time.time() - T0, 1),
               "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024*1024), 1)}
    json.dump(summary, open(os.path.join(OUT, "m1v2_summary.json"), "w"), indent=1)
    log("SUMMARY " + json.dumps(summary))

if __name__ == "__main__":
    main()