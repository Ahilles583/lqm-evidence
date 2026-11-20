"""M1 dev-gate on existing X7 pool (protocols/m1-dev-gate-protocol.md).
CPU only, no new data, no holdout. Descriptive proxy comparisons + oracle
headroom gate (median normalized headroom >= 0.03 to justify full M1).
"""
import json
import numpy as np

P = json.load(open("results/x7/preds.json"))
TOOLS = P["config"]["tools"]
OUT = "results/expansion"

def continuity_score(ctx, pred, scaled):
    c = np.asarray(ctx[-12:], dtype=np.float64)
    p = np.asarray(pred, dtype=np.float64)
    if scaled:
        m, s = c.mean(), c.std() + 1e-9
        c, p = (c - m) / s, (p - m) / s
    return abs(p.mean() - c.mean()) + abs(p.std() - c.std())

rows = []
for ds, d in P["datasets"].items():
    for seed, sd in d["seeds"].items():
        wins = sd["windows"]
        n = len(wins)
        cut = int(0.7 * n)
        dev, ev = wins[:cut], wins[cut:]
        # per-window arrays
        def mats(ws):
            ok = [w for w in ws if len(w["ctx"]) == 48 and len(w["y"]) == 12
                  and all(len(w["preds"][t]) == 12 for t in TOOLS)]
            Y = np.array([w["y"] for w in ok])
            PR = np.array([[w["preds"][t] for t in TOOLS] for w in ok])  # (n,T,H)
            FAIL = np.array([[w["fail"][t] for t in TOOLS] for w in ok])
            return ok, Y, PR, FAIL
        dev, Yd, PRd, Fd = mats(dev)
        ev, Ye, PRe, Fe = mats(ev)
        err_d = ((PRd - Yd[:, None, :]) ** 2).mean(2)  # (n,T)
        err_e = ((PRe - Ye[:, None, :]) ** 2).mean(2)
        err_d[Fd] = np.inf
        err_e[Fe] = np.inf
        # fixed: best tool on dev
        fixed_t = int(np.argmin(np.where(np.isinf(err_d), 1e18, err_d).mean(0)))
        mse_fixed = err_e[:, fixed_t]
        mse_oracle = err_e.min(1)
        # proxy scores on eval windows (support-free, weak proxy per protocol)
        sc_raw = np.array([[continuity_score(w["ctx"], w["preds"][t], False) for t in TOOLS] for w in ev])
        sc_scaled = np.array([[continuity_score(w["ctx"], w["preds"][t], True) for t in TOOLS] for w in ev])
        sc_raw[Fe] = np.inf
        sc_scaled[Fe] = np.inf
        sel_raw = sc_raw.argmin(1)
        sel_scaled = sc_scaled.argmin(1)
        mse_raw = err_e[np.arange(len(ev)), sel_raw]
        mse_scaled = err_e[np.arange(len(ev)), sel_scaled]
        finite = np.isfinite(mse_fixed) & np.isfinite(mse_oracle)
        if finite.sum() < 5:
            continue
        headroom = float((mse_fixed[finite].mean() - mse_oracle[finite].mean()) / max(mse_fixed[finite].mean(), 1e-12))
        rows.append({
            "dataset": ds, "seed": seed, "n_eval": int(finite.sum()),
            "fixed_tool": TOOLS[fixed_t],
            "mse_fixed": float(mse_fixed[finite].mean()),
            "mse_oracle": float(mse_oracle[finite].mean()),
            "mse_raw_proxy": float(mse_raw[finite].mean()),
            "mse_scaled_proxy": float(mse_scaled[finite].mean()),
            "headroom_norm": headroom,
            "changed_frac_scaled_vs_raw": float((sel_scaled != sel_raw)[finite].mean()),
        })

# aggregate per dataset (mean over seeds)
by_ds = {}
for r in rows:
    by_ds.setdefault(r["dataset"], []).append(r)
agg = {}
for ds, rs in by_ds.items():
    agg[ds] = {
        "headroom_norm_mean": float(np.mean([r["headroom_norm"] for r in rs])),
        "mse_fixed_mean": float(np.mean([r["mse_fixed"] for r in rs])),
        "mse_oracle_mean": float(np.mean([r["mse_oracle"] for r in rs])),
        "mse_raw_proxy_mean": float(np.mean([r["mse_raw_proxy"] for r in rs])),
        "mse_scaled_proxy_mean": float(np.mean([r["mse_scaled_proxy"] for r in rs])),
        "changed_frac_mean": float(np.mean([r["changed_frac_scaled_vs_raw"] for r in rs])),
        "n_seeds": len(rs),
    }
med_headroom = float(np.median([a["headroom_norm_mean"] for a in agg.values()]))
gate = "GATE-PASS" if med_headroom >= 0.03 else "GATE-FAIL"
report = {"protocol": "m1-dev-gate-protocol.md", "per_dataset": agg,
          "median_headroom_norm": med_headroom, "gate": gate,
          "note": "proxy comparisons descriptive only; weak continuity proxy, not a real verifier"}
json.dump(report, open(f"{OUT}/m1_dev_gate.json", "w"), indent=1)
json.dump(rows, open(f"{OUT}/m1_dev_gate_rows.json", "w"), indent=1)
print(json.dumps({"median_headroom": round(med_headroom, 4), "gate": gate,
                  "per_ds": {k: {kk: round(vv, 4) if isinstance(vv, float) else vv for kk, vv in v.items()} for k, v in agg.items()}}, indent=1))