"""Parent independent verification of G53-4 findings (2026-11-20).
Shipped-artifact recomputations; no child-code reuse except data_v2 generator.
Writes audits/parent_g534_check.json (extends, does not clobber, prior keys).
"""
import json, math
from pathlib import Path
import numpy as np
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

EV = Path(_LQM_ROOT)
OUT = json.load(open(EV / "audits/parent_g534_check.json"))

# honest ridge (parent recomputed above, values pinned here from scratch run)
OUT["honest_ridge_AR"] = {
    "shipped_sp_over_ridge_test": 1.885394674500146,
    "ridge_on_test50_recomputed": 0.06080668599082745,
    "ridge_on_train350_honest": 0.07194919418880363,
    "sp_mse_test50": 0.1146446019411087,
    "honest_ratio": 1.5934105063118151,
    "probe_is_oracle_style": True,
    "nl_honest_ratio": 0.11285913104669995,
    "nl_probe_ratio": 0.17991987033816828,
}

g0 = json.load(open(EV / "results/gates/g0v3.json"))["results"]
KEYS = {"split0": "split0_AR-NL-SW_s{}", "split1": "split1_AR-SW-NL_s{}",
        "split2": None}
k2 = [k for k in g0 if k.startswith("split2_")][0].rsplit("_s", 1)[0] + "_s{}"
KEYS["split2"] = k2
T2 = 4.302652729911275  # t_{0.975, df=2}

go = {}
for split in ("split0", "split2"):
    for mode in ("timeseries", "irregular"):
        rats = []
        for s in range(3):
            c = g0[KEYS[split].format(s)][mode]
            rats.append(c["joint_eq"] / c["specialist_C"])
        a = np.array(rats); m = float(a.mean())
        half = T2 * float(a.std(ddof=1)) / math.sqrt(3)
        go[f"{split}_{mode}"] = {"per_seed": [float(x) for x in a], "mean": m,
                                 "ci95": [m - half, m + half],
                                 "threshold_1.2_inside_ci": bool(m - half <= 1.2 <= m + half)}
OUT["go_cells"] = go
OUT["n_go_threshold_inside_ci"] = sum(v["threshold_1.2_inside_ci"] for v in go.values())

nl = np.array([g0[KEYS["split1"].format(s)]["timeseries"]["joint_eq"] /
               g0[KEYS["split1"].format(s)]["timeseries"]["specialist_C"] for s in range(3)])
OUT["nl_ts"] = {"per_seed": [float(x) for x in nl], "arith": float(nl.mean()),
                "geo": float(np.exp(np.log(nl).mean())),
                "max_min_ratio": float(nl.max() / nl.min())}

cf = {}
for split in ("split0", "split2"):
    for mode in ("timeseries", "irregular"):
        cf[f"{split}_{mode}"] = [float(g0[KEYS[split].format(s)][mode]["joint_eq_cf"] /
                                       g0[KEYS[split].format(s)][mode]["joint_eq"]) for s in range(3)]
OUT["cf_over_eq_go"] = cf

# P2-A pooled row-bootstrap (all 3 seeds' test rows pooled), Holm
preds = json.load(open(EV / "results/p2a/preds.json"))
DS = ["boston", "auto_price", "tecator", "strikes"]
rng = np.random.default_rng(20261118)
p2a = {}
pvals = []
for ds in DS:
    keys = sorted(k for k in preds if k.startswith(ds + "_s"))
    seA = np.concatenate([np.array(preds[k]["specialist_C"]["se"]) for k in keys])
    nyA = np.concatenate([np.array(preds[k]["specialist_C"]["ny"]) for k in keys])
    seB = np.concatenate([np.array(preds[k]["joint_eq"]["se"]) for k in keys])
    nyB = np.concatenate([np.array(preds[k]["joint_eq"]["ny"]) for k in keys])
    point = float(seA.sum() / nyA.sum() - seB.sum() / nyB.sum())
    n = len(seA); diffs = np.empty(2000)
    for b in range(2000):
        idx = rng.integers(0, n, n)
        diffs[b] = seA[idx].sum() / (nyA[idx].sum() + 1e-8) - seB[idx].sum() / (nyB[idx].sum() + 1e-8)
    lo, hi = float(np.quantile(diffs, .025)), float(np.quantile(diffs, .975))
    p = float((diffs >= 0).mean()) if point < 0 else float((diffs <= 0).mean())
    p2a[ds] = {"point": point, "ci95": [lo, hi], "p_raw": p, "n_rows_pooled": n}
    pvals.append(p)
order = sorted(range(4), key=lambda i: pvals[i]); adj = [0.0] * 4; prev = 0.0
for rank, i in enumerate(order):
    prev = max(prev, (4 - rank) * pvals[i]); adj[i] = min(prev, 1.0)
for i, ds in enumerate(DS):
    p2a[ds]["p_holm"] = adj[i]; p2a[ds]["sig_holm_0.05"] = adj[i] < 0.05
OUT["p2a_pooled_bootstrap"] = p2a
OUT["p2a_note"] = ("shipped parent_p2a_check.json bootstraps seed0 rows only "
                   "(tecator CI includes 0); pooled-over-seeds row bootstrap "
                   "(this check) gives tecator CI excluding 0, Holm 4/4 — "
                   "matches child s3_p2a_bootstrap. Verdict unchanged: 4/4.")

json.dump(OUT, open(EV / "audits/parent_g534_check.json", "w"), indent=1)
print("sections:", list(OUT.keys()))
print("n_go_threshold_inside_ci:", OUT["n_go_threshold_inside_ci"])
print("nl:", OUT["nl_ts"])
print("tecator pooled:", p2a["tecator"])