#!/usr/bin/env python3
"""Parent audit: two-term covariance decomposition of pooled clipped-metric sign.
Cov(V, c_clip) = w_f*w_n*(meanV_n - meanV_f)*(meanC_n - meanC_f)
               + w_f*Cov(V,c|floored) + w_n*Cov(V,c|nonfloored)
Deterministic recomputation from shipped preds; own implementation (no child imports).
Confirms/corrects the §3.5 claim that the between-regime V gap alone sets the sign.
"""
import json, os
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def v_old(preds, tool, sy):
    pred = np.asarray(preds[tool], dtype=np.float64)
    sy = np.asarray(sy, dtype=np.float64)
    lo, hi = sy.min() - 3 * sy.std(), sy.max() + 3 * sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in preds if t != tool]
    agree = sum(int(np.abs(pred - np.asarray(preds[o], dtype=np.float64)).mean() < 0.5)
                for o in others)
    return 0.5 * v1 + 0.5 * agree / len(others)


def decompose(S, C):
    S, C = np.asarray(S), np.asarray(C)
    fl = C <= 0.0  # clipped floor
    nf = ~fl
    wf, wn = fl.mean(), nf.mean()
    if wf == 0 or wn == 0:
        return None
    mVf, mVn = S[fl].mean(), S[nf].mean()
    mCf, mCn = C[fl].mean(), C[nf].mean()
    between = wf * wn * (mVn - mVf) * (mCn - mCf)
    cov_f = np.cov(S[fl], C[fl], ddof=0)[0, 1] if fl.sum() > 1 else 0.0
    cov_n = np.cov(S[nf], C[nf], ddof=0)[0, 1] if nf.sum() > 1 else 0.0
    within = wf * cov_f + wn * cov_n
    total = np.cov(S, C, ddof=0)[0, 1]
    return {"between": float(between), "within_floored_w": float(wf * cov_f),
            "within_nonfloored_w": float(wn * cov_n), "within_total": float(within),
            "total_cov": float(total), "additivity_err": float(abs(between + within - total)),
            "w_floored": float(wf), "gap_V_n_minus_f": float(mVn - mVf),
            "gap_C_n_minus_f": float(mCn - mCf)}


def main():
    res = {}
    data = json.load(open(os.path.join(REPO, "results/p1/preds_real.json")))
    for dom in ["D1", "D2"]:
        per_seed = {}
        for skey, sdata in data["seeds"].items():
            S, C = [], []
            for rec in sdata["eval"]:
                if rec.get("domain") != dom:
                    continue
                for tool in rec["preds"]:
                    S.append(v_old(rec["preds"], tool, rec["sy"]))
                    pred = np.asarray([np.nan if x is None else x for x in rec["preds"][tool]], dtype=np.float64)
                    qy = np.asarray(rec["qy"], dtype=np.float64)
                    sy = np.asarray(rec["sy"], dtype=np.float64)
                    base = np.abs(qy - sy.mean()).mean() + 1e-6
                    mase = np.abs(pred - qy).mean() / base
                    C.append(float(np.clip(1 - mase, 0, 1)))
            per_seed[skey] = decompose(S, C)
        res[dom] = per_seed
    out = {"note": "two-term covariance decomposition of clipped pooled sign; parent own impl",
           "formula": "Cov = wf*wn*(mVn-mVf)*(mCn-mCf) + wf*Cov_f + wn*Cov_n",
           "results": res}
    path = os.path.join(REPO, "audits/parent_p1_cov_decomposition.json")
    json.dump(out, open(path, "w"), indent=1)
    for dom, ps in res.items():
        k0 = list(ps.keys())[0]
        print(dom, k0, json.dumps(ps[k0], indent=None))
    print("saved:", path)


if __name__ == "__main__":
    main()