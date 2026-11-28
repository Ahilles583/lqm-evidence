#!/usr/bin/env python3
# Parent independent check of X8 scale-sweep. Re-derives g8 V_old_real (per-tool)
# and seasonal-naive MASE from source definitions; NO import of x8/x7/g8 code.
import json, numpy as np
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
TOOLS=['arima','ridge','knn','gp','ode_solver','core_icl']
SEEDS=['20261118','20261119','20261120','20261121','20261122']
FREQ_M={'tourism_monthly':12,'hospital':12,'fred_md':12,'nn5_daily':7,'cif_2016':12,'m3_monthly':12}
SCALES=['0.01','1.0','100.0']
NB,BS=2000,20261118

def pearson(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    xm,ym=x-x.mean(),y-y.mean()
    den=np.sqrt((xm*xm).sum()*(ym*ym).sum())
    return float((xm*ym).sum()/den) if den>0 else float('nan')

def v_old(ctx,pp,tool):
    pred=pp[tool]
    if not np.isfinite(pred).all(): return float('nan')
    lo,hi=ctx.min()-3*ctx.std(),ctx.max()+3*ctx.std()
    v1=float(np.all((pred>=lo)&(pred<=hi)) and np.all(np.abs(pred)<1e3))
    agree=0
    for o in TOOLS:
        if o==tool: continue
        q=pp[o]
        if not np.isfinite(q).all(): continue
        agree+=int(np.abs(pred-q).mean()<0.5)
    return 0.5*v1+0.5*agree/(len(TOOLS)-1)

def mase_den(ctx,m):
    n=len(ctx); me=min(m,n-1) if n>1 else 1
    if n<=me: return float('nan')
    d=float(np.abs(ctx[me:]-ctx[:-me]).mean())
    return d if np.isfinite(d) and d>0 else float('nan')

def collect(ds_block,m):
    V=[];Cc=[];Cu=[];S=[]
    for seed in SEEDS:
        for w in ds_block['seeds'][seed]['windows']:
            ctx=np.array(w['ctx'],float); y=np.array(w['y'],float)
            pp={t:np.array([np.nan if x is None else x for x in w['preds'][t]],float) for t in TOOLS}
            den=mase_den(ctx,m)
            for t in TOOLS:
                V.append(v_old(ctx,pp,t)); S.append(w['series_idx'])
                if not np.isfinite(den):
                    Cc.append(float('nan')); Cu.append(float('nan')); continue
                mae=np.abs(pp[t]-y).mean(); mase=mae/den
                Cc.append(float(np.clip(1-mase,0,1))); Cu.append(float(1-mase))
    return np.array(V),np.array(Cc),np.array(Cu),np.array(S)

def boot(v,c,s,nb=NB,seed=BS):
    ok=np.isfinite(v)&np.isfinite(c); v,c,s=v[ok],c[ok],s[ok]
    if len(v)<3 or np.std(v)<1e-12 or np.std(c)<1e-12:
        return float('nan'),[float('nan')]*2,float('nan'),float('nan')
    r=pearson(v,c); rng=np.random.default_rng(seed); us=np.unique(s)
    gm={x:np.where(s==x)[0] for x in us}; bs=[]
    for _ in range(nb):
        pick=rng.choice(us,size=len(us),replace=True)
        idx=np.concatenate([gm[x] for x in pick]); vv,cc=v[idx],c[idx]
        if np.std(vv)>1e-12 and np.std(cc)>1e-12: bs.append(pearson(vv,cc))
    bs=np.sort(np.array(bs))
    if len(bs)<100: return r,[float('nan')]*2,float('nan'),float('nan')
    lo=float(bs[int(0.025*len(bs))]); hi=float(bs[min(int(0.975*len(bs)),len(bs)-1)])
    return r,[lo,hi],float((bs>=0).mean()),float((bs<=0).mean())

def holm(pv):
    items=sorted(pv.items(),key=lambda kv:(kv[1] if np.isfinite(kv[1]) else 2.0))
    m=len(items); out={}; prev=0.0
    for i,(n,p) in enumerate(items):
        if not np.isfinite(p): out[n]=float('nan'); continue
        adj=max(prev,min(1.0,(m-i)*p)); out[n]=adj; prev=adj
    return out

def main():
    raw=json.load(open(EV/'results/x8/preds.json'))
    rep=json.load(open(EV/'results/x8/x8_results.json'))
    names=list(rep['datasets'].keys()); mine={}; diffs=[]; cache={}
    for n in names:
        m=FREQ_M[n]; mine[n]={}
        for s in SCALES:
            V,Cc,Cu,S=collect(raw['datasets'][n][s],m); cache[(n,s)]=(V,Cc,Cu,S)
            rc,ci,pneg,ppos=boot(V,Cc,S)
            ru=pearson(V[np.isfinite(V)&np.isfinite(Cu)],Cu[np.isfinite(V)&np.isfinite(Cu)])
            nf=np.isfinite(Cc)&(Cc>0)&np.isfinite(V)
            rnf=pearson(V[nf],Cc[nf])
            r=rep['datasets'][n][s]
            for k,mv in [('r_clip',rc),('r_unclip',ru),('r_nonfloored',rnf)]:
                rv=r[k]
                if np.isfinite(rv) and np.isfinite(mv): diffs.append(abs(mv-rv))
            mine[n][s]={'r_clip':rc,'ci':ci,'p_neg':pneg,'p_pos':ppos,'r_unclip':ru,'r_nf':rnf,'n':int(np.isfinite(Cc).sum()),'fz':float(np.mean(Cc[np.isfinite(Cc)]==0))}
    holm_scale={s:holm({n:mine[n][s]['p_neg'] for n in names}) for s in SCALES}
    # H_scale: tourism & m3 r>0 at 0.01, Holm on r>0 (p_pos) within the 2
    hs=holm({n:mine[n]['0.01']['p_pos'] for n in ['tourism_monthly','m3_monthly']})
    H_scale=all(mine[n]['0.01']['r_clip']>0 and hs[n]<0.05 for n in ['tourism_monthly','m3_monthly'])
    # H_scale_rev: hospital & nn5 paired drop s1->s100
    def bdrop(n):
        Va,Ca,_,Sa=cache[(n,'1.0')]; Vb,Cb,_,Sb=cache[(n,'100.0')]
        ua=np.unique(Sa); rng=np.random.default_rng(BS); ds=[]
        ia={x:np.where(Sa==x)[0] for x in ua}; ib={x:np.where(Sb==x)[0] for x in ua}
        for _ in range(NB):
            pick=rng.choice(ua,size=len(ua),replace=True)
            ii=np.concatenate([ia[x] for x in pick]); jj=np.concatenate([ib[x] for x in pick])
            ra=pearson(Va[ii],Ca[ii]); rb=pearson(Vb[jj],Cb[jj])
            if np.isfinite(ra) and np.isfinite(rb): ds.append(ra-rb)
        ds=np.array(ds); pv=float((ds<=0).mean()) if len(ds) else float('nan')
        return mine[n]['1.0']['r_clip']-mine[n]['100.0']['r_clip'],pv
    drops={};dp={}
    for n in ['hospital','nn5_daily']: drops[n],dp[n]=bdrop(n)
    rh=holm(dp); H_rev=any(drops[n]>0 and rh[n]<0.05 for n in drops)
    H_unclip=all(mine[n][s]['r_unclip']>0 for n in names for s in SCALES)
    verdict='SCALE-CAUSAL-CONFIRMED' if (H_scale and H_rev and H_unclip) else ('SCALE-CAUSAL-PARTIAL' if (H_scale or H_rev) else 'SCALE-CAUSAL-REFUTED')
    maxd=max(diffs) if diffs else float('nan')
    out={'max_abs_diff':maxd,'verdict_parent':verdict,'verdict_child':rep['verdict'],
         'H_scale':H_scale,'H_scale_rev':H_rev,'H_unclip':H_unclip,'hs_holm':hs,
         'rev_holm':rh,'drops':drops,'mine':mine,'holm_scale':holm_scale}
    json.dump(out,open(EV/'audits/parent_x8_check.json','w'),indent=1,default=float)
    print('max_abs_diff',maxd)
    print('verdict parent',verdict,'child',rep['verdict'])
    print('H_scale',H_scale,'H_rev',H_rev,'H_unclip',H_unclip)
    print('hs_holm',hs,'drops',drops,'rev_holm',rh)
    for n in ['tourism_monthly','m3_monthly','hospital','nn5_daily','fred_md','cif_2016']:
        print(n,{s:round(mine[n][s]['r_clip'],4) for s in SCALES})

if __name__=='__main__': main()
