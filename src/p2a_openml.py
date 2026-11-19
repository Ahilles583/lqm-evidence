"""P2-A: real tabular cross-dataset transfer (OpenML LODO).
Frozen protocol: protocols/p2a_openml_tabular_protocol.md (commit 19facf1, before run).
"""
from __future__ import annotations
import json, time, argparse
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import pyarrow.parquet as pq
import pyarrow as pa
from model_v3 import ToyLQMv3
from model_v2 import count_params, capacity_variants

EV=Path(__file__).resolve().parent.parent
DEV="mps" if torch.backends.mps.is_available() else "cpu"
DATASETS={531:"MEDV",195:"price",505:"fat",549:"strike_volume"}
NAMES={531:"boston",195:"auto_price",505:"tecator",549:"strikes"}
NF=16; FAM_DROPOUT=0.25; BOOT=2000; BSEED=20261118

def load_dataset(id, tgt, seed):
    t=pq.read_table(EV/f"data/p2a/dataset_{id}.pq")
    sch=t.schema
    feats=[f.name for f in sch if f.name!=tgt and (pa.types.is_integer(f.type) or pa.types.is_floating(f.type))][:NF]
    df=t.to_pandas()
    cols=feats+[tgt]
    df=df[cols].dropna()
    X=df[feats].to_numpy(np.float64); y=df[tgt].to_numpy(np.float64)
    if X.shape[1]<NF:
        X=np.hstack([X, np.zeros((len(X), NF-X.shape[1]))])
    rng=np.random.default_rng(seed)
    idx=rng.permutation(len(X))
    n=len(X); ntr=int(0.70*n); nva=int(0.15*n)
    tr,va,te=idx[:ntr],idx[ntr:ntr+nva],idx[ntr+nva:]
    mu=X[tr].mean(0); sd=X[tr].std(0)+1e-8
    ym=y[tr].mean(); ys=y[tr].std()+1e-8
    X=(X-mu)/sd; y=(y-ym)/ys
    return {"x":X.astype(np.float32),"y":y.astype(np.float32),"tr":tr,"va":va,"te":te,"ym":ym,"ys":ys,"n_feat":len(feats)}

def train_arm(train_sets, dims, epochs, seed, conditioned=True):
    torch.manual_seed(seed); np.random.seed(seed)
    model=ToyLQMv3(d_model=dims, conditioned=conditioned).to(DEV)
    opt=torch.optim.AdamW(model.parameters(), lr=3e-4, weight_decay=0.01)
    sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    lossf=nn.MSELoss()
    loaders=[]
    for d in train_sets:
        x=torch.from_numpy(d["x"][d["tr"]]); y=torch.from_numpy(d["y"][d["tr"]])
        loaders.append(DataLoader(TensorDataset(x,y), batch_size=64, shuffle=True))
    steps=max(len(l) for l in loaders)
    rng=np.random.default_rng(seed+999)
    model.train()
    for ep in range(epochs):
        iters=[iter(l) for l in loaders]
        for _ in range(steps):
            opt.zero_grad(); total=0.0
            use_unk=conditioned and (rng.random()<FAM_DROPOUT)
            for j,it in enumerate(iters):
                try: xb,yb=next(it)
                except StopIteration:
                    iters[j]=iter(loaders[j]); xb,yb=next(iters[j])
                xb,yb=xb.to(DEV),yb.to(DEV)
                fam="UNK" if use_unk else "AR"
                total=total+lossf(model(xb,"tabular",fam), yb)
            (total/len(loaders)).backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.0)
            opt.step()
        sched.step()
    return model

def eval_relmse(model, d, support=None):
    model.eval()
    x=torch.from_numpy(d["x"][d["te"]]).to(DEV); y=torch.from_numpy(d["y"][d["te"]]).to(DEV)
    sup=None
    if support is not None:
        sx,sy=support; sup=(sx.to(DEV),sy.to(DEV),None)
    with torch.no_grad():
        preds=[]
        for i in range(0,len(x),256):
            preds.append(model(x[i:i+256],"tabular","UNK",support=sup))
        pred=torch.cat(preds)
        mse=nn.functional.mse_loss(pred,y).item()
        naive_mse=nn.functional.mse_loss(torch.zeros_like(y),y).item()  # y standardized by train mean -> naive=0
    return mse/(naive_mse+1e-8)

def ridge_relmse(d, alpha=1.0):
    Xtr=d["x"][d["tr"]]; ytr=d["y"][d["tr"]]
    Xte=d["x"][d["te"]]; yte=d["y"][d["te"]]
    Xtr1=np.hstack([Xtr,np.ones((len(Xtr),1))]); Xte1=np.hstack([Xte,np.ones((len(Xte),1))])
    A=Xtr1.T@Xtr1+alpha*np.eye(Xtr1.shape[1]); A[-1,-1]-=alpha
    w=np.linalg.solve(A, Xtr1.T@ytr)
    pred=Xte1@w
    mse=np.mean((pred-yte)**2); naive=np.mean(yte**2)
    return float(mse/(naive+1e-8))

def make_support(d,k=16,seed=0):
    rng=np.random.default_rng(seed)
    idx=rng.choice(d["tr"],size=min(k,len(d["tr"])),replace=False)
    return (torch.from_numpy(d["x"][idx]), torch.from_numpy(d["y"][idx]))

def eval_rows(model, d, support=None):
    model.eval()
    x=torch.from_numpy(d["x"][d["te"]]).to(DEV); y=torch.from_numpy(d["y"][d["te"]]).to(DEV)
    sup=None
    if support is not None:
        sx,sy=support; sup=(sx.to(DEV),sy.to(DEV),None)
    with torch.no_grad():
        preds=[]
        for i in range(0,len(x),256):
            preds.append(model(x[i:i+256],"tabular","UNK",support=sup))
        pred=torch.cat(preds)
    se=((pred-y)**2).cpu().numpy().tolist()
    ny=(y**2).cpu().numpy().tolist()
    return se, ny

def run_lodo(held_id, seed, data, epochs, dims):
    others=[data[i] for i in DATASETS if i!=held_id]
    C=data[held_id]
    sp=train_arm([C], dims["specialist"], epochs, seed)
    jeq=train_arm(others, dims["joint_eq"], epochs, seed, conditioned=True)
    jbig=train_arm(others, dims["joint_big"], epochs, seed, conditioned=True)
    jcf=train_arm(others, dims["joint_eq"], epochs, seed, conditioned=False)
    sup=make_support(C,k=16,seed=seed)
    arms={"specialist_C":(sp,None),"joint_eq":(jeq,None),"joint_big":(jbig,None),
          "joint_eq_cf":(jcf,None),"joint_eq_fewshot":(jeq,sup)}
    out={}
    for name,(m,s) in arms.items():
        se,ny=eval_rows(m,C,s)
        out[name]={"relmse":float(sum(se)/(sum(ny)+1e-8)),"se":se,"ny":ny}
    out["naive"]={"relmse":1.0}
    out["ridge"]={"relmse":ridge_relmse(C,alpha=1.0)}
    return out

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--seeds",type=int,default=3)
    ap.add_argument("--epochs",type=int,default=40)
    ap.add_argument("--out",default=str(EV/"results/p2a/p2a_results.json"))
    args=ap.parse_args()
    dims=capacity_variants()
    outp=Path(args.out); outp.parent.mkdir(parents=True,exist_ok=True)
    preds={}; results={}; t0=time.time()
    for held_id in DATASETS:
        data={i:load_dataset(i,tgt,seed=1000+i) for i,tgt in DATASETS.items()}
        for seed in range(args.seeds):
            res=run_lodo(held_id,seed,data,args.epochs,dims)
            key=f"{NAMES[held_id]}_s{seed}"
            preds[key]=res
            results[key]={a:{"relmse":v["relmse"]} for a,v in res.items()}
            line=" ".join(f"{a}={v['relmse']:.3f}" for a,v in results[key].items())
            print(f"[{time.time()-t0:6.1f}s] {key:20s} {line}",flush=True)
            with open(outp,"w") as f:
                json.dump({"results":results,"dims":dims,"config":vars(args),"device":DEV,
                           "params_M":{k:count_params(ToyLQMv3(d_model=v))/1e6 for k,v in dims.items()}},f,indent=2)
            with open(outp.parent/"preds.json","w") as f:
                json.dump(preds,f)
    print(f"Saved {outp}; total {time.time()-t0:.1f}s",flush=True)

if __name__=="__main__":
    main()
