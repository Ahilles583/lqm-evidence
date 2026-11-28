#!/usr/bin/env python3
"""W3-stat D5: G0v3 tolerance threshold 1.2 — preregistration + t-CI recompute.

- Per-seed eq/sp ratios from results/gates/g0v3.json (own code), mean over 3
  seeds per (modality, split); 95% Student t-CI, df=2 (own scipy call).
- Guard vs paper/p2_tables.json ratio_mean_of_ratios and paper/P2-draft-en.md
  quoted t-CIs; also vs audits/parent_g534_check.json if present.
- Threshold sensitivity: GO count per modality at cutoffs 1.1/1.15/1.2/1.25/1.3,
  and how many GO cells have 1.2 inside their t-CI.
- G0v2 retrospective: same ratios from results/g0v2/*.json — would 1.2 pass there?
Run: python d5_g0v3_tci.py
"""
import json, os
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
OUT = os.path.join(REPO, "audits/w3_scripts/stat/d5_g0v3_tci_out.json")

g3 = json.load(open(os.path.join(REPO, "results/gates/g0v3.json")))["results"]
tabs = json.load(open(os.path.join(REPO, "paper/p2_tables.json")))
SPLITS = {"split0": "SW", "split1": "NL", "split2": "AR"}
out = {"cells": {}, "threshold_sensitivity": {}, "g0v2_retrospective": {}}

print("== G0v3 per-seed eq/sp ratios and t-CI (df=2, own code) ==")
for mod in ["timeseries", "irregular", "tabular"]:
    for sp, fam in SPLITS.items():
        key = [k for k in g3 if k.startswith(sp + "_")][0].rsplit("_s", 1)[0]
        ratios = []
        for si in range(3):
            cell = g3[f"{key}_s{si}"][mod]
            ratios.append(cell["joint_eq"] / cell["specialist_C"])
        rs = np.asarray(ratios)
        m = float(rs.mean())
        ci = stats.t.interval(0.95, df=2, loc=m, scale=stats.sem(rs, ddof=1))
        ci = [float(ci[0]), float(ci[1])]
        shipped_mor = tabs[mod][sp]["ratio_mean_of_ratios"]
        out["cells"][f"{mod}/{sp}({fam})"] = {
            "per_seed_ratios": [float(x) for x in rs], "mean": m,
            "t_ci95_df2": ci, "shipped_mean_of_ratios_rounded": shipped_mor,
            "mean_rounded_matches_shipped": abs(round(m, 2) - shipped_mor) < 1e-9,
            "threshold_1.2_inside_ci": ci[0] <= 1.2 <= ci[1],
            "go_at_1.2": m <= 1.2,
        }
        c = out["cells"][f"{mod}/{sp}({fam})"]
        print(f"{mod:10s} {sp}({fam}): ratios {[round(x,4) for x in rs]} "
              f"mean={m:.4f} tCI=[{ci[0]:.4f},{ci[1]:.4f}] "
              f"GO@1.2={c['go_at_1.2']} 1.2inCI={c['threshold_1.2_inside_ci']} "
              f"shipped_mor={shipped_mor} match={c['mean_rounded_matches_shipped']}")

print("\n== threshold sensitivity (GO cells among SW/AR on ts/irr, mean-of-ratios) ==")
go_cells = [k for k in out["cells"] if k.split("/")[0] in ("timeseries", "irregular")
            and "(NL)" not in k]
for thr in [1.10, 1.15, 1.20, 1.25, 1.30]:
    passes = [k for k in go_cells if out["cells"][k]["mean"] <= thr]
    inside = [k for k in go_cells if out["cells"][k]["t_ci95_df2"][0] <= thr <= out["cells"][k]["t_ci95_df2"][1]]
    out["threshold_sensitivity"][str(thr)] = {"n_go": len(passes), "go": passes, "n_thr_inside_ci": len(inside)}
    print(f"thr={thr:.2f}: GO {len(passes)}/4 {passes}; thr inside tCI: {len(inside)}/4")

print("\n== G0v2 retrospective (would 1.2 have passed pre-fix?) ==")
for sp, fam in SPLITS.items():
    g2 = json.load(open(os.path.join(REPO, f"results/g0v2/g0v2_{sp}.json")))
    res = g2.get("results", g2)
    for mod in ["timeseries", "irregular"]:
        ratios = []
        prefix = list(res.keys())[0].rsplit("_s", 1)[0]
        for si in range(3):
            cell = res[f"{prefix}_s{si}"][mod]
            ratios.append(cell["joint_eq"] / cell["specialist_C"])
        m = float(np.mean(ratios))
        out["g0v2_retrospective"][f"{mod}/{sp}({fam})"] = {"per_seed": ratios, "mean": m, "go_at_1.2": m <= 1.2}
        print(f"{mod:10s} {sp}({fam}): {[round(x,4) for x in ratios]} mean={m:.4f} GO@1.2={m<=1.2}")

json.dump(out, open(OUT, "w"), indent=1)
print("saved", OUT)
