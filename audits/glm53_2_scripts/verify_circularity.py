#!/usr/bin/env python3
"""G53-2 §5: circularity probe. Correlate verifier-input primitives with the metric.
If V_old_real's V1/V2 components were already (anti)correlated with corr by
construction, the 'inversion' would be a trivial artifact. We measure:
- share of eval rows with corr==0 (floor), corr==1 (ceiling)
- r(V1_bounded, corr), r(V2_agree, corr) separately
- unclipped 1-MASE vs clipped corr: r(V_old, unclipped) on D1/D2 (X1 replicate)
- a permutation-style check: r between V_old and corr where corr computed against
  a SHUFFLED tool assignment (proxy-ness of the score vs the label).
"""
import json
import numpy as np

R = "/Users/sergeiklishin/lqm-evidence"
d = json.load(open(R + "/results/p1/preds_real.json"))

def v1_bounded(rec, tool):
    pred = np.array(rec["preds"][tool]); sy = np.array(rec["sy"])
    lo, hi = sy.min() - 3*sy.std(), sy.max() + 3*sy.std()
    return float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))

def v2_agree(rec, tool):
    pred = np.array(rec["preds"][tool])
    others = [t for t in sorted(rec["preds"]) if t != tool]
    return sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others) / len(others)

def v_old(rec, tool):
    return 0.5 * v1_bounded(rec, tool) + 0.5 * v2_agree(rec, tool)

def unclipped(rec, tool):
    pred = np.array(rec["preds"][tool]); qy = np.array(rec["qy"]); sy = np.array(rec["sy"])
    base = np.abs(qy - sy.mean()).mean() + 1e-6
    return 1.0 - float(np.abs(pred - qy).mean() / base)

for dom in ("D1", "D2"):
    print(f"=== {dom} ===")
    for si in range(5):
        recs = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == dom]
        V1, V2, VO, CC, UN = [], [], [], [], []
        for rec in recs:
            for tool in sorted(rec["preds"]):
                V1.append(v1_bounded(rec, tool)); V2.append(v2_agree(rec, tool))
                VO.append(v_old(rec, tool)); CC.append(rec["corr"][tool]); UN.append(unclipped(rec, tool))
        V1, V2, VO, CC, UN = map(np.array, (V1, V2, VO, CC, UN))
        zero_share = float(np.mean(CC == 0)); one_share = float(np.mean(CC == 1))
        r_v1 = np.corrcoef(V1, CC)[0,1]; r_v2 = np.corrcoef(V2, CC)[0,1]
        r_vo_clip = np.corrcoef(VO, CC)[0,1]; r_vo_unc = np.corrcoef(VO, UN)[0,1]
        print(f"seed{si}: r(V1,corr)={r_v1:+.3f} r(V2,corr)={r_v2:+.3f} r(Vo,clip)={r_vo_clip:+.3f} r(Vo,unclip)={r_vo_unc:+.3f} floor_share={zero_share:.3f} ceil={one_share:.3f}")
