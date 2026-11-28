#!/usr/bin/env python3
"""X4 audit: independent recompute of P1 headline numbers + protocol/data mtime order."""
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


EV = _LQM_ROOT
OUT = os.path.join(_LQM_ROOT, "results/p1/preds_real.json")

# ---- 1. mtime order (5 protocols vs their data) ----
import datetime
def ts(p):
    import os
    return os.path.getmtime(os.path.join(EV, p))
pairs = [
    ("p1",  "protocols/p1_replication-protocol.md", "results/p1/preds_real.json"),
    ("g0v3","protocols/G0v3-protocol.md",           "results/gates/g0v3.json"),
    ("g8",  "protocols/G8-protocol.md",             "results/gates/g8_preds.json"),
    ("p2",  "protocols/p2_tabular-protocol.md",     "results/p2/p2_tabular.json"),
    ("p3",  "protocols/p3_routing-protocol.md",     "results/p3/p3_results.json"),
]
print("== protocol-mtime vs data-mtime ==")
for name, prot, dat in pairs:
    tp, td = ts(prot), ts(dat)
    d = td - tp
    print(f"{name:5s} protocol {datetime.datetime.fromtimestamp(tp):%m-%d %H:%M:%S}  "
          f"data {datetime.datetime.fromtimestamp(td):%m-%d %H:%M:%S}  "
          f"data-protocol={d:+.0f}s  {'BEFORE-OK' if d>0 else 'AFTER->VIOLATION'}")

# ---- 2. recompute V_old_real pooled r (per seed) for D1/D2 ----
def v_old(rec, tool):
    sy = np.array(rec["sy"]); pred = np.array(rec["preds"][tool])
    lo, hi = sy.min() - 3*sy.std(), sy.max() + 3*sy.std()
    v1 = float(np.all((pred >= lo) & (pred <= hi)) and np.all(np.abs(pred) < 1e3))
    others = [t for t in rec["preds"] if t != tool]
    agree = sum(int(np.abs(pred - np.array(rec["preds"][o])).mean() < 0.5) for o in others)
    return 0.5*v1 + 0.5*agree/len(others)

d = json.load(open(OUT))
print("\n== V_old_real recompute (independent formula) ==")
for dom in ["D1", "D2"]:
    rs, rf, rp, cis = [], [], [], []
    for sk, sd in d["seeds"].items():
        ev = [r for r in sd["eval"] if r["domain"] == dom]
        S, C = [], []
        for rec in ev:
            for tool in rec["preds"]:
                S.append(v_old(rec, tool)); C.append(rec["corr"][tool])
        S, C = np.array(S), np.array(C)
        r = stats.pearsonr(S, C)[0]
        rs.append(r)
        f = C < 0.5
        rf.append(stats.pearsonr(S[f], C[f])[0]); rp.append(stats.pearsonr(S[~f], C[~f])[0])
        # task-cluster bootstrap CI (seed 20261117, 2000 reps)
        tid = np.repeat(np.arange(len(ev)), len(ev[0]["preds"]))
        rng = np.random.default_rng(20261117)
        ut = np.unique(tid); by = {t: np.where(tid == t)[0] for t in ut}
        boots = []
        for _ in range(2000):
            pick = rng.choice(ut, size=len(ut), replace=True)
            idx = np.concatenate([by[t] for t in pick])
            ss, cc = S[idx], C[idx]
            if np.std(ss) > 1e-9 and np.std(cc) > 1e-9:
                boots.append(stats.pearsonr(ss, cc)[0])
        boots.sort()
        cis.append((boots[50], boots[1949]))
    print(f"{dom}: mean_r={np.mean(rs):+.3f} (per-seed {['%+.3f'%x for x in rs]}) "
          f"meanCI=[{np.mean([c[0] for c in cis]):+.3f},{np.mean([c[1] for c in cis]):+.3f}] "
          f"r_fail={np.mean(rf):+.3f} r_pass={np.mean(rp):+.3f}")