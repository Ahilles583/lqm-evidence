#!/usr/bin/env python3
"""X1 audit: independent recompute of P1 headline numbers from preds_real.json.
Own implementation of the protocol formulas (no import of p1_run_replication).
Covers: V_old_real pooled r per seed, fail/pass, per-tool, Spearman vs Pearson,
V1/V2 decomposition (discreteness), task vs asset bootstrap CI, fail share,
cross-seed window overlap on D1, screener asset counts."""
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
OUT = os.path.join(REPO, "audits/x1_scripts/x1_recompute_out.json")
N_BOOT = 2000
BOOT_SEED = 20261117
FAIL_THR = 0.5

def v_old_parts(rec, tool):
    sy = np.array(rec["sy"], dtype=np.float64)
    pred = np.array(rec["preds"][tool], dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in rec["preds"] if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o], dtype=np.float64)).mean() < 0.5) for o in others)
    v2 = agree / len(others)
    return 0.5 * v1 + 0.5 * v2, v1, v2

def boot_ci(S, C, cluster, n_boot=N_BOOT, seed=BOOT_SEED):
    rng = np.random.default_rng(seed)
    uc = np.unique(cluster)
    by = {t: np.where(cluster == t)[0] for t in uc}
    boots = []
    for _ in range(n_boot):
        pick = rng.choice(uc, size=len(uc), replace=True)
        idx = np.concatenate([by[t] for t in pick])
        ss, cc = S[idx], C[idx]
        if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
            boots.append(float(stats.pearsonr(ss, cc)[0]))
    boots.sort()
    return [boots[int(0.025 * len(boots))], boots[int(0.975 * len(boots)) - 1]]

def main():
    data = json.load(open(PREDS))
    rep = json.load(open(os.path.join(REPO, "results/p1/replication.json")))
    out = {}
    for dom in ["D1", "D2"]:
        per_seed = {}
        v1_ones, all_volds = [], []
        for skey, sdata in data["seeds"].items():
            ev = [r for r in sdata["eval"] if r["domain"] == dom]
            tools = sorted(ev[0]["preds"].keys())
            S, C, tidx, task, v1s = [], [], [], [], []
            asset = []
            for ti, rec in enumerate(ev):
                for tj, t in enumerate(tools):
                    s, v1, v2 = v_old_parts(rec, t)
                    S.append(s); C.append(rec["corr"][t]); tidx.append(tj)
                    task.append(ti); v1s.append(v1)
                    if dom == "D1": asset.append(rec["asset"])
            S, C = np.array(S), np.array(C)
            tidx, task = np.array(tidx), np.array(task)
            r, p = stats.pearsonr(S, C)
            rho, _ = stats.spearmanr(S, C)
            fail = C < FAIL_THR
            rf = stats.pearsonr(S[fail], C[fail])[0]
            rp = stats.pearsonr(S[~fail], C[~fail])[0]
            ci_task = boot_ci(S, C, task)
            ci_asset = boot_ci(S, C, np.array(asset)) if dom == "D1" else None
            pt = {t: float(stats.pearsonr(S[tidx == j], C[tidx == j])[0])
                  for j, t in enumerate(tools)}
            per_seed[skey] = {
                "r": float(r), "p": float(p), "rho": float(rho),
                "r_fail": float(rf), "r_pass": float(rp),
                "n_fail": int(fail.sum()), "n_pass": int((~fail).sum()),
                "ci_task": ci_task, "ci_asset": ci_asset,
                "per_tool": pt,
                "v1_share": float(np.mean(v1s)),
                "r_V2_only": float(stats.pearsonr(0.5 * S, C)[0]) if False else None,
            }
            v1_ones.append(float(np.mean(v1s)))
            all_volds.extend(S.tolist())
            # compare against replication.json
            orig = rep["results"][dom]["per_seed"][skey]["V_old_real"]
            per_seed[skey]["orig_r"] = orig["r"]
            per_seed[skey]["orig_ci"] = orig["ci95_task_bootstrap"]
            per_seed[skey]["abs_diff_r"] = abs(float(r) - orig["r"])
        rs = [per_seed[s]["r"] for s in per_seed]
        out[dom] = {
            "per_seed": per_seed,
            "mean_r": float(np.mean(rs)), "std_r": float(np.std(rs)),
            "mean_rho": float(np.mean([per_seed[s]["rho"] for s in per_seed])),
            "mean_r_fail": float(np.mean([per_seed[s]["r_fail"] for s in per_seed])),
            "mean_r_pass": float(np.mean([per_seed[s]["r_pass"] for s in per_seed])),
            "fail_share_mean": float(np.mean([per_seed[s]["n_fail"] / (per_seed[s]["n_fail"] + per_seed[s]["n_pass"]) for s in per_seed])),
            "v1_share_mean": float(np.mean(v1_ones)),
            "vold_unique_values": sorted(set(np.round(all_volds, 6)))[:12],
            "orig_aggregate": rep["results"][dom]["aggregate"]["V_old_real"],
        }
    # ---- D1 structure: cross-seed window overlap + asset counts ----
    d1_struct = {}
    # rebuild raw 48-point windows per asset per seed (train+eval)
    windows = {}  # asset -> list of (seed, split, tuple48)
    for skey, sdata in data["seeds"].items():
        for split in ["train", "eval"]:
            for rec in sdata[split]:
                if rec["domain"] != "D1": continue
                w = tuple(np.round(np.array(rec["sy"]) * rec["ys"] + rec["ym"], 4).tolist() +
                          np.round(np.array(rec["qy"]) * rec["ys"] + rec["ym"], 4).tolist())
                windows.setdefault(rec["asset"], []).append((skey, split, w))
    dup_exact, pairs_checked, overlap_hist = 0, 0, {}
    train_eval_overlap = 0
    for asset, ws in windows.items():
        for i in range(len(ws)):
            for j in range(i + 1, len(ws)):
                a, b = ws[i], ws[j]
                if a[2] == b[2]:
                    dup_exact += 1
                    if {a[0], b[0]} != {a[0]} or True:
                        pass
                # overlap via suffix/prefix match
                wa, wb = a[2], b[2]
                k = 0
                for kk in range(48, 7, -1):
                    if wa[-kk:] == wb[:kk]:
                        k = kk; break
                    if wb[-kk:] == wa[:kk]:
                        k = kk; break
                pairs_checked += 1
                if k > 0:
                    overlap_hist[k] = overlap_hist.get(k, 0) + 1
                    if a[1] != b[1]:
                        train_eval_overlap += 1
    d1_struct["assets"] = len(windows)
    d1_struct["windows_per_asset"] = {a: len(ws) for a, _ in list(windows.items())[:3]}
    d1_struct["exact_duplicate_windows_crossseed"] = dup_exact
    d1_struct["pairs_checked"] = pairs_checked
    d1_struct["overlapping_pairs_hist"] = {str(k): v for k, v in sorted(overlap_hist.items())}
    d1_struct["overlap_share_of_pairs"] = float(sum(overlap_hist.values()) / max(pairs_checked, 1))
    d1_struct["train_eval_overlapping_pairs"] = train_eval_overlap
    out["D1_structure"] = d1_struct
    # ---- screener counts ----
    CANDLES = os.path.join(os.environ.get("SCREENER_DATA",
                        os.path.expanduser("~/crypto-screener/data")), "candles")
    prio = {"binance": 0, "bybit": 1, "okx": 2}
    best = {}
    files = glob.glob(CANDLES + "/*/*_1d.json")
    for f in files:
        ex = f.split("/")[-2]
        sym = os.path.basename(f).replace("_1d.json", "")
        base = sym.replace("-USDT-SWAP", "").replace("USDT", "")
        if base not in best or prio.get(ex, 9) < prio.get(best[base][0], 9):
            best[base] = (ex, f)
    long_enough = 0
    def bar_ts(b):
        if isinstance(b, dict):
            ts = int(b.get("ts", b.get("open_time", b.get("t"))))
        else:
            ts = int(b[0])
        return ts // 1000 if ts > 10**12 else ts
    for base, (ex, f) in best.items():
        d = json.load(open(f))
        bars = d if isinstance(d, list) else d.get("bars", d.get("candles", []))
        days = sorted({bar_ts(b) // 86400 for b in bars})
        runs, cur = [], [days[0]]
        for x, y in zip(days, days[1:]):
            if y == x + 1: cur.append(y)
            else: runs.append(cur); cur = [y]
        runs.append(cur)
        if any(len(r) >= 58 for r in runs):
            long_enough += 1
    out["screener"] = {"files": len(files), "unique_base_assets": len(best),
                       "assets_with_run_ge_58": long_enough}
    json.dump(out, open(OUT, "w"), indent=1)
    # compact print
    for dom in ["D1", "D2"]:
        o = out[dom]
        print(f"== {dom}: mean_r={o['mean_r']:.4f} (orig {o['orig_aggregate']['mean_r']:.4f}), "
              f"std={o['std_r']:.4f}, rho_mean={o['mean_rho']:.4f}, "
              f"fail_share={o['fail_share_mean']:.3f}, v1_share={o['v1_share_mean']:.4f}")
        for s in o["per_seed"]:
            ps = o["per_seed"][s]
            print(f"  {s}: r={ps['r']:.4f} (orig {ps['orig_r']:.4f}, diff {ps['abs_diff_r']:.2e}) "
                  f"rho={ps['rho']:.3f} ci_task={ps['ci_task']} ci_asset={ps['ci_asset']} "
                  f"orig_ci={ps['orig_ci']}")
    print("D1 structure:", json.dumps(out["D1_structure"], indent=1))
    print("Screener:", out["screener"])
    print("V_old unique values (D1):", out["D1"]["vold_unique_values"])

if __name__ == "__main__":
    main()
