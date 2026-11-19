#!/usr/bin/env python3
"""G53-2 §6c: recompute D1/D2 V_old_real mean r from raw preds (mirror of
p1_build_claim_ledger.recompute, own implementation) + exact eval row counts."""
import json
import numpy as np
from scipy import stats

R = "/Users/sergeiklishin/lqm-evidence"
rep = json.load(open(R + "/results/p1/replication.json"))
d = json.load(open(R + "/results/p1/preds_real.json"))

def v_old(rec, tool):
    sy = np.array(rec["sy"]); pred = np.array(rec["preds"][tool])
    lo, hi = sy.min() - 3*sy.std(), sy.max() + 3*sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in sorted(rec["preds"]) if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others)
    return 0.5*v1 + 0.5*agree/len(others)

for dom in ("D1", "D2"):
    rs, rf, rp = [], [], []
    for si in range(5):
        ev = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == dom]
        S, C = [], []
        for rec in ev:
            for tool in rec["preds"]:
                S.append(v_old(rec, tool)); C.append(rec["corr"][tool])
        S, C = np.array(S), np.array(C)
        rs.append(stats.pearsonr(S, C)[0])
        f = C < 0.5
        rf.append(stats.pearsonr(S[f], C[f])[0]); rp.append(stats.pearsonr(S[~f], C[~f])[0])
    shipped = rep["results"][dom]["aggregate"]["V_old_real"]
    print(f"{dom}: my mean_r={np.mean(rs):+.6f} (shipped {shipped['mean_r']:+.6f}, |d|={abs(np.mean(rs)-shipped['mean_r']):.1e}); "
          f"mean_r_fail={np.mean(rf):+.4f} (shipped {shipped['mean_r_fail']:+.4f}); mean_r_pass={np.mean(rp):+.4f} (shipped {shipped['mean_r_pass']:+.4f})")
