#!/usr/bin/env python3
"""X3 audit: is the within-task signal just the family tool-ranking prior?

If V's within-task r ~ 0.93 is reproduced by a CONSTANT per-(fam,tool) predictor
(train-mean C), then the 'strong within-task signal' is the family tool profile,
which the trained policy already extracts from 9 task features (corr 0.445 =
family_prior 0.447). The verifier's marginal, instance-level content is what
matters for routing, and r_resid (linear OLS control) may overstate it because
family identity is nonlinearly encoded in feats.

Probes:
 1. V_prior(fam,tool) = train-mean C per (fam,tool): within-task centered r,
    greedy argmax corr, frac best — compare to V_learn.
 2. r_resid recomputed controlling for family one-hot (instead of / in addition
    to linear 9 task feats): does residual predictiveness survive?
 3. Instance-level signal: within-task centered r of V AFTER removing the
    per-(fam,tool) mean from both V and C (i.e., correlation of deviations).
 4. Same for the residual-participant r_resid with fam+feats control.
"""
import json, os, sys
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
sys.path.insert(0, os.path.join(REPO, "src"))
from g8_verifiers import build_verifier_dataset, train_learned_verifier, TOOLS

d8 = json.load(open(os.path.join(REPO, "results", "gates", "g8_preds.json")))
NT = len(TOOLS)

out = {}
for skey in ["seed0", "seed1", "seed2"]:
    seed = int(skey[-1])
    tr, ev = d8["seeds"][skey]["train"], d8["seeds"][skey]["eval"]
    Xtr, *_ , Ctr, ftr, _ = build_verifier_dataset(tr)
    Xev, *_ , Cev, fev, _ = build_verifier_dataset(ev)
    Ctrm = np.asarray(Ctr).reshape(len(tr), NT)
    Cevm = np.asarray(Cev).reshape(len(ev), NT)
    vev = train_learned_verifier(Xtr, np.asarray(Ctr).ravel(), Xev, seed=seed).reshape(len(ev), NT)
    V = vev.astype(np.float64)
    C = Cevm.astype(np.float64)
    n = len(ev)
    fam_ev = np.array([r["fam"] for r in ev])
    fam_tr = np.array([r["fam"] for r in tr])
    fams = sorted(set(fam_tr))

    # ---- 1. family-prior predictor ----
    Vp = np.zeros((n, NT))
    for f in fams:
        mtr = fam_tr == f
        prof = Ctrm[mtr].mean(0)  # (6,)
        Vp[fam_ev == f] = prof[None, :]

    def within_r(P):
        Pc = P - P.mean(1, keepdims=True)
        Cc = C - C.mean(1, keepdims=True)
        return float(np.corrcoef(Pc.ravel(), Cc.ravel())[0, 1])

    def greedy(P):
        ch = P.argmax(1)
        return float(C[np.arange(n), ch].mean()), float(np.mean(ch == C.argmax(1)))

    r_within_V = within_r(V)
    r_within_Vp = within_r(Vp)
    gV, fV = greedy(V)
    gVp, fVp = greedy(Vp)

    # ---- 2. r_resid variants (pooled rows) ----
    def resid_corr(Vflat, Cflat, Xctrl):
        Xd = np.column_stack([np.ones(len(Xctrl)), Xctrl])
        def resid(y):
            beta = np.linalg.lstsq(Xd, y, rcond=None)[0]
            return y - Xd @ beta
        rv, rc = resid(Vflat), resid(Cflat)
        return float(stats.pearsonr(rv, rc)[0])

    Xev_rows = np.repeat(np.array([r["feats"] for r in ev], dtype=np.float64), NT, axis=0)
    fam_oh = np.zeros((n, len(fams)))
    for i, f in enumerate(fams):
        fam_oh[fam_ev == f, i] = 1.0
    fam_oh_rows = np.repeat(fam_oh, NT, axis=0)

    r_resid_feats = resid_corr(V.ravel(), C.ravel(), Xev_rows)                    # draft's version
    r_resid_fam = resid_corr(V.ravel(), C.ravel(), fam_oh_rows)                   # family control
    r_resid_famfeats = resid_corr(V.ravel(), C.ravel(), np.hstack([fam_oh_rows, Xev_rows]))  # both

    # ---- 3. instance-level signal: remove per-(fam,tool) mean ----
    Vdev = V.copy(); Cdev = C.copy()
    for f in fams:
        m = fam_ev == f
        mtr = fam_tr == f
        Vdev[m] -= V[m].mean(0)        # V's own fam-profile
        Cdev[m] -= C[m].mean(0)        # C's fam-profile (eval-side)
    r_inst = within_r(Vdev)

    # Also: V's deviation predicts C's deviation? (centered within fam-tool cell)
    mask_ok = np.std(Vdev) > 1e-9
    r_inst_pooled = float(np.corrcoef(Vdev.ravel(), Cdev.ravel())[0, 1])

    out[skey] = {
        "r_within_V": r_within_V, "r_within_Vprior": r_within_Vp,
        "greedy_V": gV, "frac_best_V": fV,
        "greedy_Vprior": gVp, "frac_best_Vprior": fVp,
        "r_resid_feats_only": r_resid_feats,
        "r_resid_fam_only": r_resid_fam,
        "r_resid_fam_plus_feats": r_resid_famfeats,
        "r_instance_deviation": r_inst_pooled,
    }
    print(skey, json.dumps(out[skey]), flush=True)

agg = {k: float(np.mean([out[s][k] for s in out])) for k in out["seed0"]}
print("AGG", json.dumps(agg, indent=1))
json.dump({"per_seed": out, "aggregate": agg},
          open(os.path.join(REPO, "audits", "x3_scripts", "x3_family_prior.json"), "w"), indent=1)
print("saved x3_family_prior.json")
