"""Parent independent check of P2-A (OpenML tabular LODO).
Recomputes rel-MSE from per-row squared errors, bootstrap CI, Holm.
Does NOT trust child relmse scalars; recomputes from se/ny rows.
"""
import json
import numpy as np
from pathlib import Path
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

EV=Path(_LQM_ROOT)
DS=["boston","auto_price","tecator","strikes"]
ARMS=["specialist_C","joint_eq","joint_big","joint_eq_cf","joint_eq_fewshot","ridge"]
BSEED=20261118; BOOT=2000

def holm(pvals):
    n=len(pvals); order=sorted(range(n), key=lambda i: pvals[i])
    adj=[0.0]*n; prev=0.0
    for rank,i in enumerate(order):
        val=(n-rank)*pvals[i]; prev=max(prev,val); adj[i]=min(prev,1.0)
    return adj

def boot_ratio(se_a,ny_a,se_b,ny_b,rng):
    # paired bootstrap of relmse_a - relmse_b over test rows (same rows)
    n=len(se_a); diffs=[]
    sa=np.array(se_a); sb=np.array(se_b); na=np.array(ny_a); nb=np.array(ny_b)
    for _ in range(BOOT):
        idx=rng.integers(0,n,n)
        ra=sa[idx].sum()/(na[idx].sum()+1e-8)
        rb=sb[idx].sum()/(nb[idx].sum()+1e-8)
        diffs.append(ra-rb)
    diffs=np.array(diffs)
    return float(diffs.mean()), (float(np.quantile(diffs,0.025)), float(np.quantile(diffs,0.975))), float((diffs>=0).mean())

def main():
    preds=json.load(open(EV/"results/p2a/preds.json"))
    child=json.load(open(EV/"results/p2a/p2a_results.json"))["results"]
    rng=np.random.default_rng(BSEED)
    maxdiff=0.0; per_ds={}; p_transfer=[]; p_classical=[]
    for ds in DS:
        keys=[k for k in preds if k.startswith(ds+"_s")]
        agg={a:[] for a in ARMS}
        for k in keys:
            for a in ARMS:
                if a in preds[k] and "se" in preds[k][a]:
                    se=preds[k][a]["se"]; ny=preds[k][a]["ny"]
                    r=sum(se)/(sum(ny)+1e-8)
                    agg[a].append(r)
                    cd=child[k][a]["relmse"]; maxdiff=max(maxdiff,abs(r-cd))
        means={a:float(np.mean(v)) if v else None for a,v in agg.items()}
        # bootstrap joint_eq vs specialist (paired rows from seed0)
        k0=keys[0]
        jeq=preds[k0]["joint_eq"]; sp=preds[k0]["specialist_C"]
        d_sp,ci_sp,p_sp=boot_ratio(sp["se"],sp["ny"],jeq["se"],jeq["ny"],rng)
        # ridge has no se rows -> use child scalar relmse (deterministic closed-form)
        rg=float(np.mean([child[k]["ridge"]["relmse"] for k in keys])); means["ridge"]=rg
        je=means["joint_eq"]
        per_ds[ds]={"means":means,"joint_minus_sp":d_sp,"ci":ci_sp,"p_sp_better":p_sp,
                    "joint_lt_sp":je<means["specialist_C"],"joint_lt_ridge":je<rg}
        p_transfer.append(p_sp); p_classical.append(1.0 if je>=rg else 0.0)
    holm_t=holm(p_transfer)
    for i,ds in enumerate(DS): per_ds[ds]["holm_transfer"]=holm_t[i]
    n_transfer=sum(1 for ds in DS if per_ds[ds]["joint_lt_sp"] and per_ds[ds]["holm_transfer"]<0.05)
    n_classical=sum(1 for ds in DS if per_ds[ds]["joint_lt_ridge"])
    verdict="TRANSFER-REAL" if n_transfer>=3 else "TRANSFER-NOT-REPLICATED"
    out={"max_abs_diff_vs_child":maxdiff,"per_dataset":per_ds,
         "n_transfer_significant":n_transfer,"n_classical_joint_beats_ridge":n_classical,
         "verdict_parent":verdict,"H_classical":n_classical>=3}
    (EV/"audits/parent_p2a_check.json").write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))

if __name__=="__main__":
    main()
