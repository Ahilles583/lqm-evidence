"""M1 full: learned scale-adapted tool selection on X7 pool.
Protocol: protocols/m1-full-protocol.md @81c9e24 (frozen before computation).
CPU only, no new data. Reuses X7 shipped eval predictions; refits tools on
ctx[:36] prefixes for pseudo-horizon features (legal: ctx only).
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
N_TRAIN_SERIES = 12  # of 18 eval series; rest 6 = verifier-test
B = 2000
BOOT_SEED = 20261120
LAM = 1.0
T0 = time.time()

def log(msg):
    print(f"[{time.time()-T0:.0f}s] {msg}", flush=True)

def pseudo_features(ctx, pred36, tool_idx):
    """Features from ctx[:36] prefix prediction vs ctx[36:48] truth."""
    pre = np.asarray(ctx[:36], dtype=np.float64)
    truth = np.asarray(ctx[36:48], dtype=np.float64)
    p = np.asarray(pred36, dtype=np.float64)
    denom = np.abs(np.diff(pre)).mean() + 1e-9
    err = np.abs(p - truth)
    mase_raw = err.mean() / denom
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
        # support pool for core_icl (same as x7)
        L, H = 48, 12
        support_pool = []
        for i in sup_idx:
            y = clean[i]
            LL = L if len(y) >= L + H else max(12, len(y)//3)
            if len(y) >= LL + H:
                cut = len(y) - H
                support_pool.append((y[cut-LL:cut], y[cut:cut+H]))
        ds_meta = preds["datasets"][ds]
        eval_ids = ds_meta["eval_series_ids"]
        # eval series sorted by id; first 12 train, last 6 test (frozen)
        order = sorted(range(len(eval_ids)), key=lambda j: eval_ids[j])
        train_series = set(ev_idx[j] for j in order[:N_TRAIN_SERIES])
        test_series = set(ev_idx[j] for j in order[N_TRAIN_SERIES:])
        # fixed_dev: best tool on SUPPORT series windows (native MSE)
        sup_err = np.zeros(len(TOOLS)); sup_n = 0
        for i in sup_idx:
            y = clean[i]
            LL = L if len(y) >= L + H else max(12, len(y)//3)
            if LL < 12: continue
            for ctx, fut in make_windows(y, LL, H):
                for ti, tl in enumerate(TOOLS):
                    out, fail = run_tool(tl, ctx, H, support_pool)
                    if not fail:
                        sup_err[ti] += float(((out - fut)**2).mean()); sup_n += 1
        fixed_tool = int(np.argmin(sup_err))
        ds_res = {"fixed_tool": TOOLS[fixed_tool], "seeds": {}}
        for seed in SEEDS:
            srng = np.random.default_rng(seed)
            pool = [support_pool[j] for j in sorted(srng.choice(len(support_pool), size=len(support_pool), replace=True))]
            windows = ds_meta["seeds"][str(seed)]["windows"]
            # build feature/target arrays; refit tools on ctx[:36]
            F, Ynorm, MSE, SID, MRAW, MSCALED, FAIL = [], [], [], [], [], [], []
            for w in windows:
                if len(w["ctx"]) != 48 or len(w["y"]) != 12: continue
                ctx = np.asarray(w["ctx"]); y = np.asarray(w["y"])
                scale2 = (ctx.std() + 1e-9)**2
                feats = np.zeros((len(TOOLS), 5 + len(TOOLS)))
                mraw = np.zeros(len(TOOLS)); msc = np.zeros(len(TOOLS))
                fails = np.zeros(len(TOOLS), dtype=bool)
                mse = np.zeros(len(TOOLS))
                for ti, tl in enumerate(TOOLS):
                    p_eval = w["preds"][tl]
                    fails[ti] = w["fail"][tl] or any(v is None for v in p_eval)
                    pe = np.asarray([v if v is not None else np.nan for v in p_eval])
                    mse[ti] = float(((pe - y)**2).mean()) if not fails[ti] else np.inf
                    # pseudo-horizon refit on ctx[:36] -> predict ctx[36:48]
                    out36, f36 = run_tool(tl, ctx[:36], 12, pool)
                    if f36 or not np.all(np.isfinite(out36)):
                        out36 = np.full(12, ctx[:36].mean())
                    feats[ti], mraw[ti], msc[ti] = pseudo_features(ctx, out36, ti)
                F.append(feats); Ynorm.append(mse / scale2); MSE.append(mse)
                SID.append(w["series_idx"]); MRAW.append(mraw); MSCALED.append(msc); FAIL.append(fails)
            F = np.array(F); Ynorm = np.array(Ynorm); MSE = np.array(MSE)
            SID = np.array(SID); MRAW = np.array(MRAW); MSCALED = np.array(MSCALED); FAIL = np.array(FAIL)
            tr = np.isin(SID, list(train_series)); te = np.isin(SID, list(test_series))
            # train verifier on train-series windows (all tools, finite targets)
            Xtr = F[tr].reshape(-1, F.shape[2])
            ytr = Ynorm[tr].reshape(-1)
            ok = np.isfinite(ytr)
            model = ridge_fit(Xtr[ok], ytr[ok])
            # placebo: permute targets WITHIN series (kills feature->error mapping)
            ypl = ytr.copy()
            sids_tr = np.repeat(SID[tr], len(TOOLS))
            prng = np.random.default_rng(seed + 555)
            for s in np.unique(sids_tr):
                m = sids_tr == s
                ypl[m] = ytr[m][prng.permutation(m.sum())]
            okp = np.isfinite(ypl)
            model_pl = ridge_fit(Xtr[okp], ypl[okp])
            # test windows selection
            Ft = F[te]; Mt = MSE[te]; Fl = FAIL[te]; St = SID[te]
            nte = len(Ft)
            pred_v = ridge_pred(model, Ft.reshape(-1, F.shape[2])).reshape(nte, len(TOOLS))
            pred_pl = ridge_pred(model_pl, Ft.reshape(-1, F.shape[2])).reshape(nte, len(TOOLS))
            pred_v[Fl] = np.inf; pred_pl[Fl] = np.inf
            mraw_t = MRAW[te].copy(); mraw_t[Fl] = np.inf
            msc_t = MSCALED[te].copy(); msc_t[Fl] = np.inf
            sel = {
                "fixed": np.full(nte, fixed_tool),
                "raw_pseudo": mraw_t.argmin(1),
                "scaled_pseudo": msc_t.argmin(1),
                "verifier": pred_v.argmin(1),
                "placebo_verifier": pred_pl.argmin(1),
                "oracle": np.where(Fl, np.inf, Mt).argmin(1),
            }
            mse_arm = {k: Mt[np.arange(nte), v] for k, v in sel.items()}
            # series-clustered bootstrap of Delta vs fixed (per seed)
            uniq = np.unique(St)
            brng = np.random.default_rng(BOOT_SEED + seed)
            deltas = {k: [] for k in mse_arm if k != "fixed"}
            fixed_mean = mse_arm["fixed"].mean()
            for _ in range(B):
                pick = brng.choice(uniq, size=len(uniq), replace=True)
                idx = np.concatenate([np.where(St == s)[0] for s in pick])
                fm = mse_arm["fixed"][idx].mean()
                for k in deltas:
                    deltas[k].append((fm - mse_arm[k][idx].mean()) / max(fm, 1e-12))
            seed_res = {"n_test_windows": nte, "n_test_series": len(uniq),
                        "mse_means": {k: float(v.mean()) for k, v in mse_arm.items()},
                        "delta_vs_fixed": {}, "changed_frac_verifier_vs_fixed": float((sel["verifier"] != sel["fixed"]).mean())}
            for k, vals in deltas.items():
                a = np.array(vals)
                seed_res["delta_vs_fixed"][k] = {"mean": float((fixed_mean - mse_arm[k].mean()) / max(fixed_mean, 1e-12)),
                                                  "ci_lo": float(np.percentile(a, 2.5)), "ci_hi": float(np.percentile(a, 97.5))}
            ds_res["seeds"][str(seed)] = seed_res
            log(f"{ds} seed {seed}: test_w={nte} verifier_delta={seed_res['delta_vs_fixed']['verifier']['mean']:.4f}")
        # aggregate over seeds
        agg = {}
        for k in ["raw_pseudo", "scaled_pseudo", "verifier", "placebo_verifier", "oracle"]:
            means = [ds_res["seeds"][str(s)]["delta_vs_fixed"][k]["mean"] for s in SEEDS]
            agg[k] = float(np.mean(means))
        ds_res["delta_mean_over_seeds"] = agg
        results[ds] = ds_res
        log(f"{ds} DONE: verifier={agg['verifier']:.4f} placebo={agg['placebo_verifier']:.4f} oracle={agg['oracle']:.4f}")
        json.dump(results, open(os.path.join(OUT, "m1_full_results.json"), "w"), indent=1)
    # primary estimand: balanced mean over datasets of verifier delta
    per_ds = {ds: results[ds]["delta_mean_over_seeds"]["verifier"] for ds in DATASETS}
    primary = float(np.mean(list(per_ds.values())))
    n_pos = sum(1 for v in per_ds.values() if v > 0)
    n_ge003 = sum(1 for v in per_ds.values() if v >= 0.03)
    # dataset-level clustered CI: bootstrap datasets x seeds jointly (series clusters within)
    # conservative: bootstrap over the 30 (ds,seed) delta estimates' series-CI midpoints is wrong;
    # use per-seed series-bootstrap distributions averaged across seeds then across ds:
    # approximate with dataset-level resampling of seed-mean deltas (6 clusters) - documented.
    brng = np.random.default_rng(BOOT_SEED)
    ds_names = list(per_ds.keys())
    boot = []
    for _ in range(B):
        pick = brng.choice(len(ds_names), size=len(ds_names), replace=True)
        boot.append(np.mean([per_ds[ds_names[i]] for i in pick]))
    lo, hi = float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))
    placebo_mean = float(np.mean([results[ds]["delta_mean_over_seeds"]["placebo_verifier"] for ds in DATASETS]))
    if lo > 0 and n_ge003 >= 3:
        verdict = "M1-POSITIVE"
    elif hi < 0:
        verdict = "M1-NEGATIVE"
    else:
        verdict = "M1-INCONCLUSIVE"
    summary = {"protocol": "m1-full-protocol.md@81c9e24",
               "primary_delta": primary, "ci_lo": lo, "ci_hi": hi,
               "ci_note": "dataset-cluster bootstrap (6 clusters) over seed-mean series-clustered deltas; conservative",
               "per_dataset_delta": per_ds, "n_datasets_positive": n_pos, "n_datasets_ge_003": n_ge003,
               "placebo_mean_delta": placebo_mean, "verdict": verdict,
               "wall_s": round(time.time() - T0, 1),
               "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024*1024), 1)}
    json.dump(summary, open(os.path.join(OUT, "m1_full_summary.json"), "w"), indent=1)
    log("SUMMARY " + json.dumps(summary))

if __name__ == "__main__":
    main()