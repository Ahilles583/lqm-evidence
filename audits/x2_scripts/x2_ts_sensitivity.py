#!/usr/bin/env python3
"""X2 ts-sensitivity completion (X9 §7 tail 6): RevIN seeds 0-3 + lr-sweep ts.
DIAGNOSTIC ONLY — does NOT re-adjudicate G0v3 verdicts (frozen protocol).
Tests whether NL-ts collapse is confounded by scale/location (RevIN) or
undertraining (lr). split1 (A=AR,B=SW,C=NL), CPU, $0.
"""
import sys, time, json
import numpy as np
import torch
import torch.nn as nn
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

BASE=_LQM_ROOT
sys.path.insert(0,f"{BASE}/src")
from data_v2 import make_family_data
from model_v3 import ToyLQMv3
from model_v2 import capacity_variants
DEV="cpu"; FAM_DROPOUT=0.25

def norm_series(X,Y):
    m=X.mean(axis=1,keepdims=True); s=X.std(axis=1,keepdims=True)+1e-6
    return ((X-m)/s).astype(np.float32),((Y-m[:,0])/s[:,0]).astype(np.float32)

def train_ts(dims,A,B,data,epochs=40,lr=3e-4,seed=0,normalize=False):
    torch.manual_seed(seed); np.random.seed(seed)
    model=ToyLQMv3(d_model=dims,conditioned=True).to(DEV)
    opt=torch.optim.AdamW(model.parameters(),lr=lr,weight_decay=0.01)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,epochs)
    lossf=nn.MSELoss(); loaders={}
    for fam in (A,B):
        X,Y=data[fam]["timeseries"]["x"],data[fam]["timeseries"]["y"]
        if normalize: X,Y=norm_series(X,Y)
        loaders[fam]=torch.utils.data.DataLoader(torch.utils.data.TensorDataset(torch.from_numpy(X),torch.from_numpy(Y)),batch_size=64,shuffle=True)
    keys=list(loaders); steps=max(len(loaders[k]) for k in keys)
    rng=np.random.default_rng(seed+999); model.train()
    for ep in range(epochs):
        iters={k:iter(loaders[k]) for k in keys}
        for _ in range(steps):
            opt.zero_grad(); total=0.0; use_unk=rng.random()<FAM_DROPOUT
            for fam in keys:
                try: b=next(iters[fam])
                except StopIteration:
                    iters[fam]=iter(loaders[fam]); b=next(iters[fam])
                xb,yb=[t.to(DEV) for t in b]
                total=total+lossf(model(xb,"timeseries","UNK" if use_unk else fam,None),yb)
            (total/len(keys)).backward(); nn.utils.clip_grad_norm_(model.parameters(),1.0); opt.step()
        sched.step()
    return model

def eval_mase(model,X,Y,normalize=False):
    model.eval()
    if normalize:
        Xn,Yn=norm_series(X,Y)
        with torch.no_grad():
            pr=torch.cat([model(torch.from_numpy(Xn[i:i+256]).to(DEV),"timeseries","UNK",None) for i in range(0,len(Xn),256)]).cpu().numpy()
        m=X.mean(axis=1); s=X.std(axis=1)+1e-6; yhat=pr*s+m
        mse=float(np.mean((yhat-Y)**2))
    else:
        with torch.no_grad():
            pr=torch.cat([model(torch.from_numpy(X[i:i+256]).to(DEV),"timeseries","UNK",None) for i in range(0,len(X),256)]).cpu().numpy()
        mse=float(np.mean((pr-Y)**2))
    naive=float(np.mean((X[:,-1]-Y)**2))
    return mse/(naive+1e-8)

def main():
    dims=capacity_variants(); t0=time.time(); gi=1; A,B,C="AR","SW","NL"
    out={"revin":{},"lr_ts":{}}
    for s in (0,1,2,3):
        ds=s*100+gi
        data={A:make_family_data(A,ds,n=400),B:make_family_data(B,ds,n=400)}
        dC=make_family_data(C,ds,n=400); X,Y=dC["timeseries"]["x"],dC["timeseries"]["y"]
        mr=train_ts(dims["joint_eq"],A,B,data,epochs=40,seed=s,normalize=False)
        raw=eval_mase(mr,X,Y,False)
        mn=train_ts(dims["joint_eq"],A,B,data,epochs=40,seed=s,normalize=True)
        rev=eval_mase(mn,X,Y,True)
        out["revin"][str(s)]={"raw":raw,"revin":rev}
        print(f"seed{s}: raw={raw:.2f} revin={rev:.2f}",flush=True)
    # lr-sweep ts on seed1 (diagnostic)
    ds=1*100+gi
    data={A:make_family_data(A,ds,n=400),B:make_family_data(B,ds,n=400)}
    dC=make_family_data(C,ds,n=400); X,Y=dC["timeseries"]["x"],dC["timeseries"]["y"]
    for lr in (3e-4,1e-3,3e-3):
        m=train_ts(dims["joint_eq"],A,B,data,epochs=40,lr=lr,seed=1,normalize=False)
        v=eval_mase(m,X,Y,False); out["lr_ts"][str(lr)]=v
        print(f"lr={lr}: ts raw={v:.2f}",flush=True)
    m=train_ts(dims["joint_eq"],A,B,data,epochs=120,lr=3e-4,seed=1,normalize=False)
    v=eval_mase(m,X,Y,False); out["lr_ts"]["epochs120"]=v
    print(f"epochs120: ts raw={v:.2f}",flush=True)
    json.dump(out,open(f"{BASE}/audits/x2_scripts/x2_ts_sensitivity.json","w"),indent=1)
    print(f"done {time.time()-t0:.0f}s",flush=True)

if __name__=="__main__":
    main()
