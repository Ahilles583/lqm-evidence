"""Independent R1 audit. Reads differences and decision logs, never task/label caches."""
from pathlib import Path
import json, math, hashlib, datetime as dt, statistics as st
import numpy as np
from collections import defaultdict
from itertools import combinations
out=Path(__file__).resolve().parent
repo=out.parents[2]
def load(f): return json.loads((repo/f).read_bytes())
def sha(f): return hashlib.sha256((repo/f).read_bytes()).hexdigest()
R=load('results/r1/r1_result.json'); H=load('audits/parent_r1_placebo_minus_x.json'); Q=load('results/r1/q2_power.json')
proto=sha('protocols/R1-protocol.md')
checks={'protocol-sha':proto==R['protocol_sha256']==load('data/r1/provenance.json')['protocol_sha256']}
assert R['delta_min']==.01 and R['n_boot']==10000
controls=('X','placebo'); arms=('X','XV','placebo'); summary={}; errs=defaultdict(list)
# Business calendar via enumeration; fixed dates shifted onto observed weekday.
hols=[]
for yr in range(2021,2028):
 for m,d in [(1,1),(6,19),(7,4),(11,11),(12,25)]:
  day=dt.date(yr,m,d);hols.append(str(day+dt.timedelta(days={5:-1,6:1}.get(day.weekday(),0))))
 for m,w,i in [(1,0,2),(2,0,2),(5,0,-1),(9,0,0),(10,0,1),(11,3,3)]:
  hols.append(str([dt.date(yr,m,d) for d in range(1,32 if m==5 else 29) if dt.date(yr,m,d).weekday()==w][i]))
def target(start,s):
 if isinstance(start,int): return str((dt.datetime.fromtimestamp(start/1000,dt.timezone.utc)+dt.timedelta(hours=48)).date())
 if s=='S2':return str(np.busday_offset(start,60,holidays=hols))
 return str(dt.date.fromisoformat(start)+dt.timedelta(days=60))
def draws(k,seed):return np.random.Generator(np.random.PCG64(seed)).integers(k,size=(10000,k))
def compare(label,a,b):
 diff=abs(a-b);errs[label].append(float(diff));return bool(diff<1e-12)
for s in ('S1','S2','S3','S4'):
 r=R['strata'][s]; h=H['strata'][s]; m=2 if s=='S1' else 8
 assert r['m_bonferroni']==m
 items=[]; scores=[]; decisions=[]; perms=[]; seedrows=[]; k=n=0; dates=[]; month=defaultdict(list); original=[]
 for seed in range(3):
  rec=load(f'results/r1/r1_choices_{s}_seed{seed}.json'); ids=rec['eval_task_ids']; n=len(ids)
  assert rec['protocol_sha256']==proto
  if not seed:
   original=ids; dates=[target(i['start'],s) for i in ids]; month=defaultdict(list)
   for j,d in enumerate(dates):month[d[:7]].append(j)
  assert ids==original
  scores.append(np.array([rec['tool_scores'][a] for a in arms]));decisions.append(np.array([rec['choices'][a] for a in arms]))
  assert np.array_equal(scores[-1].argmax(-1),decisions[-1])
  logs=rec['placebo_perm'];streams=np.random.SeedSequence(7103+seed).spawn(2)
  for idx,t in enumerate(('train','eval')):
   g=np.random.default_rng(streams[idx]); logged=logs[t]
   if t=='eval':assert set(logged)==set(month)
   assert all(g.permutation(sorted(logged[b]) if t=='train' else month[b]).tolist()==logged[b] for b in sorted(logged))
  perms.append(sum(int(i==j) for b in month for i,j in zip(month[b],logs['eval'][b])))
  with np.load(repo/f'data/r1/cache_{s}_seed{seed}_d.npz') as f:
   labels=f['clusters']; x,p=f['d_X'],f['d_placebo']; data=np.stack([x,p,x-p],axis=1)
  assert labels.tolist()==[i['cluster'] for i in ids]
  keys,ix=np.unique(labels,return_inverse=True);k=len(keys);assert k==r['n_clusters']
  count=np.bincount(ix); cm=np.array([np.bincount(ix,weights=a)/count for a in data.T]);items.append(cm)
  key=f'{s}:s{seed}:';checks[key+'spend']=all(rec['spend'][a]==17 for a in arms)
  checks[key+'n-choices']=decisions[-1].shape==(3,len(x)) and n==len(x)
  dx,dp,post=cm.mean(1); rr=r['per_seed'][str(seed)]; hh=h['per_seed'][str(seed)]
  for a,val in zip(controls,(dx,dp)):
   checks[key+'delta-'+a]=compare('per_seed',val,rec['delta'][a]) and compare('per_seed',val,rr[a])
  contrast=rr['X']-rr['placebo'];assert compare('R12-H',contrast,hh['delta']) and compare('npz12-H',post,hh['delta'])
  seedrows.append(dict(X=dx,pl=dp,post=post,err=abs(contrast-hh['delta'])))
 cm=np.mean(items,axis=0);ind=draws(k,7103);alt=draws(k,20261218)
 res: dict =dict(n=n,k=k,m=m,dates=[min(dates),max(dates)],months=len(month),fixed=perms,seeds=seedrows,main={},choices={})
 for j,a in enumerate(controls):
  row=cm[j];point=row.mean();q=[.05/m,1-.05/m];dist=row[ind].mean(1);lo,hi=np.quantile(dist,q);other=np.quantile(row[alt].mean(1),q)
  for label,num in [('agg-delta',point),('L',lo),('U',hi)]:checks[f'{s}:{label}-{a}']=compare(label,num,r['delta' if label=='agg-delta' else label][a])
  analytic=row.std(ddof=1)/math.sqrt(k); v=Q[s][a]['sd_cluster']/math.sqrt(k);z=st.NormalDist().inv_cdf
  assert compare('MDE',2.8016*v,Q[s][a]['MDE_80'])
  res['main'][a]=dict(delta=point,L=lo,U=hi,half=(hi-lo)/2,ratio=.01/point,alt=other.tolist(),shift=max(abs(other-[lo,hi])),seratio=dist.std(ddof=1)/analytic,devMDE=2.8016*v,mde=(z(1-.05/m)+z(.8))*v)
  print(s,a,res['main'][a])
 passed=all(t['delta']>=.01 and t['L']>0 for t in res['main'].values());checks[s+':verdict']=('PASS' if passed else 'INCONCLUSIVE')==r['verdict']
 for i,row in enumerate(items):
  l,u=np.quantile(row[2][ind].mean(1),[.025,.975]);seedrows[i].update(lo=l,hi=u)
  for a,num in [('ci_lo',l),('ci_hi',u)]: assert compare('postSeedCI',num,h['per_seed'][str(i)][a])
 po,lo,hi=[np.mean([rw[a] for rw in seedrows]) for a in ('post','lo','hi')]
 for a,num in [('delta',po),('ci_lo',lo),('ci_hi',hi)]:assert compare('postMean',num,h['seed_mean'][a])
 assert compare('R4-H',np.mean([t['X']-t['placebo'] for t in r['per_seed'].values()]),h['seed_mean']['delta'])
 res['post']=dict(delta=po,L=lo,U=hi,half=(hi-lo)/2,pooled=np.quantile(cm[2][ind].mean(1),[.025,.975]).tolist())
 ch=np.stack(decisions); sc=np.stack(scores); assert all(sc[0,0].tobytes()==x[0].tobytes() for x in scores)
 for j,a in enumerate(arms):
  eq=ch[:,j]==ch[:,2];diff=np.any(ch[:,j]!=ch[0,j],axis=0); margins=np.diff(np.sort(sc[:,j],axis=2)[:,:,-2:],axis=2).squeeze(-1)
  res['choices'][a]=dict(eq_pl=eq.mean(),changed=diff.mean(),pair_disagree=[(ch[b,j]!=ch[c,j]).mean() for b,c in combinations(range(3),2)],margin=np.median(margins[:,diff]) if diff.any() else None,margin0=np.median(margins[0,diff]) if diff.any() else None)
  if j>0:
   pair=ch[0,j]!=ch[1,j];res["choices"][a]["margin01"]=float(np.median(margins[0,pair]))
  if j<2: assert compare('choice',eq.mean(),h['seed_mean']['share_'+a+'_eq_placebo'])
 summary[s]=res;print(s,{a:b for a,b in res.items() if a!='main'})
log=(repo/'audits/r1_scripts/recheck.log').read_text().splitlines();assert sorted(checks)==sorted(x.split()[1] for x in log if x.startswith('OK ')) and len(checks)==77 and all(checks.values())
pooled={a:np.mean([d['main'][a]['delta'] for d in summary.values()]) for a in controls}
for a in controls:assert compare('pooled',pooled[a],R['pooled_delta_descriptive'][a])
maxima={a:max(x) for a,x in errs.items()};print('derived checks',len(checks),'historical',log[-2:],'SHA',proto,'pooled',pooled,'max errors',maxima)
(out/'replay.json').write_text(json.dumps(dict(strata=summary,pooled=pooled,sha=proto,derived_checks=checks,maxerr=maxima),indent=2,allow_nan=False)+'\n')
