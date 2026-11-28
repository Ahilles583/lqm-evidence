#!/usr/bin/env python3
"""X2 audit: independent recompute of G0v3 / p2_tabular claims from raw JSONs.

Reproduces: mean tables, eq/sp mean-of-ratios and ratio-of-means, fs_imp,
per-seed ratios, verdict logic re-application, and checks p2_tabular
(ridge-oracle vs joint_eq vs specialist_C per config, 9/9 claims).
"""
import json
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


BASE = _LQM_ROOT
SPLITS = [("AR", "NL", "SW"), ("AR", "SW", "NL"), ("NL", "SW", "AR")]
MODS = ["timeseries", "tabular", "irregular"]
ARMS = ["specialist_C", "joint_eq", "joint_big", "joint_eq_cf", "joint_eq_fewshot"]


def load():
    g = json.load(open(f"{BASE}/results/gates/g0v3.json"))["results"]
    p = json.load(open(f"{BASE}/results/p2/p2_tabular.json"))
    return g, p


def mean_tables(g):
    """Per split per modality: mean over seeds of each arm."""
    out = {}
    for gi, sp in enumerate(SPLITS):
        for m in MODS:
            rows = {}
            for arm in ARMS:
                vals = [g[f"split{gi}_{'-'.join(sp)}_s{s}"][m][arm] for s in range(3)]
                rows[arm] = float(np.mean(vals))
            out[(gi, m)] = rows
    return out


def ratios(g):
    """eq/sp mean-of-ratios and ratio-of-means; fs_imp both ways; per-seed ratios."""
    out = {}
    for gi, sp in enumerate(SPLITS):
        for m in MODS:
            eq = np.array([g[f"split{gi}_{'-'.join(sp)}_s{s}"][m]["joint_eq"] for s in range(3)])
            spp = np.array([g[f"split{gi}_{'-'.join(sp)}_s{s}"][m]["specialist_C"] for s in range(3)])
            fs = np.array([g[f"split{gi}_{'-'.join(sp)}_s{s}"][m]["joint_eq_fewshot"] for s in range(3)])
            out[(gi, m)] = {
                "eq/sp mor": float(np.mean(eq / spp)),
                "eq/sp rom": float(eq.mean() / spp.mean()),
                "fs_imp mor": float(np.mean((eq - fs) / eq)),
                "fs_imp rom": float((eq.mean() - fs.mean()) / eq.mean()),
                "per-seed eq/sp": (eq / spp).tolist(),
            }
    return out


def verdict_reapply(g):
    """Re-apply pre-registered thresholds exactly as g0v3_verdict.py does,
    plus a stricter per-seed version (verdict per seed, then majority)."""
    per_split = {}
    per_seed = {}
    for gi, sp in enumerate(SPLITS):
        for m in MODS:
            eq = np.array([g[f"split{gi}_{'-'.join(sp)}_s{s}"][m]["joint_eq"] for s in range(3)])
            spp = np.array([g[f"split{gi}_{'-'.join(sp)}_s{s}"][m]["specialist_C"] for s in range(3)])
            fs = np.array([g[f"split{gi}_{'-'.join(sp)}_s{s}"][m]["joint_eq_fewshot"] for s in range(3)])
            eqm, spm, fsm = eq.mean(), spp.mean(), fs.mean()
            fs_imp = (eqm - fsm) / eqm
            go = (fsm < 0.8) or (eqm <= 1.2 * spm)
            nogo = (eqm > 1.5 * spm) and (fs_imp < 0.20)
            per_split[(gi, m)] = "GO" if go else ("NO-GO" if nogo else "INCONCLUSIVE")
            # per-seed majority
            seed_verdicts = []
            for e, s_, f_ in zip(eq, spp, fs):
                fs_i = (e - f_) / e
                g_ = (f_ < 0.8) or (e <= 1.2 * s_)
                n_ = (e > 1.5 * s_) and (fs_i < 0.20)
                seed_verdicts.append("GO" if g_ else ("NO-GO" if n_ else "INCONCLUSIVE"))
            per_seed[(gi, m)] = seed_verdicts
    return per_split, per_seed


def p2_check(p):
    """Recompute 9/9 claims from p2_tabular.json per_config."""
    rows = []
    for key, cfg in p["per_config"].items():
        eq = cfg["arms"]["joint_eq"]
        sp = cfg["arms"]["specialist_C"]
        fs = cfg["arms"]["joint_eq_fewshot"]
        rows.append({
            "key": key, "held_out": cfg["held_out"],
            "eq/ridge": eq["ratio_to_ridge"], "sp/ridge": sp["ratio_to_ridge"],
            "fs/ridge": fs["ratio_to_ridge"],
            "eq>ridge": eq["ratio_to_ridge"] > 1.0,
            "sp<ridge": sp["ratio_to_ridge"] < 1.0,
            "eq_mase_trainmean": eq["mase_trainmean"],
            "delta_mase_trainmean": abs(eq["mase_trainmean"] - eq["mase_evalmean"]),
        })
    return rows


def main():
    g, p = load()
    print("=== mean tables (my recompute) ===")
    for (gi, m), rows in sorted(mean_tables(g).items()):
        print(f"split{gi} {m:11s}: " + " ".join(f"{a}={v:.3f}" for a, v in rows.items()))
    print("\n=== ratios ===")
    for (gi, m), r in sorted(ratios(g).items()):
        print(f"split{gi} {m:11s}: mor={r['eq/sp mor']:9.2f} rom={r['eq/sp rom']:9.2f} "
              f"fs_imp mor={r['fs_imp mor']:+.3f} rom={r['fs_imp rom']:+.3f}")
    print("\n=== verdict re-application (per-split, mean-based) ===")
    per_split, per_seed = verdict_reapply(g)
    for (gi, m), v in sorted(per_split.items()):
        print(f"split{gi} {m:11s}: {v}  (per-seed: {per_seed[(gi, m)]})")
    print("\n=== p2_tabular recompute ===")
    for r in p2_check(p):
        print(f"{r['key']} C={r['held_out']}: eq/ridge={r['eq/ridge']:.2f} sp/ridge={r['sp/ridge']:.2f} "
              f"fs/ridge={r['fs/ridge']:.2f} eq_mase_trainmean={r['eq_mase_trainmean']:.3f}")
    rows = p2_check(p)
    n_eq_worse = sum(1 for r in rows if r["eq>ridge"])
    n_sp_better = sum(1 for r in rows if r["sp<ridge"])
    print(f"\njoint_eq worse than ridge-oracle: {n_eq_worse}/9; specialist_C better than ridge: {n_sp_better}/9")
    rr = [r["eq/ridge"] for r in rows]
    print(f"eq/ridge range: {min(rr):.2f} .. {max(rr):.2f}")
    sr = [r["sp/ridge"] for r in rows]
    print(f"sp/ridge range: {min(sr):.2f} .. {max(sr):.2f}")


if __name__ == "__main__":
    main()
