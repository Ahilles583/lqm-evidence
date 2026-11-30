#!/usr/bin/env python3
"""ARCH wave, parent-verified finding (statistics critic F1):
D1 train/eval window overlap share is direction-dependent.

The shipped check (audits/glm53_2_scripts/verify_overlap_shipped2.py) matches a
train-suffix to an eval-prefix only (forward direction): 54/265 = 20.4%.
Applying the IDENTICAL value-match criterion in BOTH temporal directions gives
97/265 = 36.6%. Matches are by series values up to affine fit (>=8 aligned
points, residual < 1e-6 * max(1, |u|)), NOT timestamps. Short overlaps <8
points are undetected in either direction.

Verdict impact: none. The impact estimate (-0.017 r on V_learn) and the X10
non-overlapping asset-disjoint rebuild (INVERSION-ROBUST-TO-OVERLAP) stand —
X10 is non-overlapping by construction in every direction. Paper text updated
to qualify the direction (P1 v0.4.9, §3.1 / §5 / Appendix B).

Run: python3 audits/parent_arch_overlap_check.py  (venv with numpy)
"""
import json
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def raw(r):
    return np.r_[r["sy"], r["qy"]] * r["ys"] + r["ym"]


def match(a, b):
    """a's suffix of length n equals b's prefix of length n (up to affine)."""
    for n in range(8, min(len(a), len(b)) + 1):
        u, v = a[-n:], b[:n]
        design = np.column_stack((v, np.ones(n)))
        fit = design @ np.linalg.lstsq(design, u, rcond=None)[0]
        if max(abs(fit - u)) < 1e-6 * max(1, max(abs(u))):
            return True
    return False


def main():
    d = json.load(open(os.path.join(ROOT, "results/p1/preds_real.json")))
    one = both = tot = 0
    for s in d["seeds"].values():
        for e in s["eval"]:
            if e["domain"] != "D1":
                continue
            tot += 1
            pairs = [(raw(tr), raw(e)) for tr in s["train"]
                     if tr.get("asset") == e["asset"] and tr["domain"] == "D1"]
            f = any(match(a, b) for a, b in pairs)   # train suffix -> eval prefix
            r = any(match(b, a) for a, b in pairs)   # eval suffix -> train prefix
            one += f
            both += (f or r)
    out = {
        "total_eval_D1": tot,
        "forward_direction_matches": one,
        "forward_share_pct": round(100 * one / tot, 3),
        "both_directions_matches": both,
        "both_share_pct": round(100 * both / tot, 3),
        "criterion": "affine value match, >=8 aligned points, resid < 1e-6*max(1,|u|)",
        "verdict_impact": "none (X10 non-overlapping by construction)",
    }
    print(json.dumps(out, indent=1))
    with open(os.path.join(ROOT, "audits/parent_arch_overlap_check.json"), "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()