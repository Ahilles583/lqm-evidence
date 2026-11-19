#!/usr/bin/env python3
"""G53-2 §5b: mechanism probe for V2 agreement: is corr higher for the MEDIAN tool
than for outlying tools? For each D1 task: rank tools by corr; compute mean corr of
the tool whose pred is closest to the pool median vs others."""
import json
import numpy as np

R = "/Users/sergeiklishin/lqm-evidence"
d = json.load(open(R + "/results/p1/preds_real.json"))

for dom in ("D1", "D2"):
    med_c, oth_c = [], []
    for si in range(5):
        recs = [r for r in d["seeds"][f"seed{si}"]["eval"] if r["domain"] == dom]
        for rec in recs:
            tools = sorted(rec["preds"])
            P = np.array([rec["preds"][t] for t in tools])          # (T, M)
            C = np.array([rec["corr"][t] for t in tools])
            med = np.median(P, axis=0)
            dist = np.abs(P - med).mean(axis=1)
            j = int(np.argmin(dist))
            med_c.append(C[j]); oth_c.extend(np.delete(C, j))
    print(f"{dom}: mean corr of median-closest tool = {np.mean(med_c):+.4f} (n={len(med_c)}), others = {np.mean(oth_c):+.4f} (n={len(oth_c)})")
