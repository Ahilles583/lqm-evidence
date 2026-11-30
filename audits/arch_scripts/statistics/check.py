"""Run from any directory. Only shipped JSON is read; no producer imports."""
import json
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.stats import t,norm
root=Path(__file__).resolve().parents[3]
def L(p): return json.loads((root/(p+'.json')).read_text())
def idx(n,seed): return np.random.default_rng(seed).integers(n,size=(2000,n))
def bounds(x): return np.sort(x)[[50,1949]]
def ti(x): return np.mean(x)+np.array([-1,1])*t.ppf(.975,len(x)-1)*np.std(x,ddof=1)/np.sqrt(len(x))
def scores(ctx,preds):
 c=np.ravel(ctx); p=np.array([np.ravel(v) for v in preds.values()],float);ok=((p>=min(c)-3*c.std())&(p<=max(c)+3*c.std())&(abs(p)<1000)).all(1); agree=(abs(p[:,None]-p).mean(2)<.5).sum(1)-1
 return .5*(ok+agree/(len(p)-1))
D=L('results/p1/preds_real')['seeds'];ref=L('audits/w3_scripts/stat/d3_p1_ci_out')
for dom in ['D1','D2']:
 g=defaultdict(list); rs=[]
 for k,s in D.items():
  pairs=[]
  for i,r in enumerate(v for v in s['eval'] if v['domain']==dom):
   a=list(zip(scores(r['sy'],r['preds']),[r['corr'][j] for j in r['preds']]));pairs+=a;g[r['asset'] if dom=='D1' else f"{k}:{r.get('task_id',i)}"].extend(a)
  rs.append(np.corrcoef(np.array(pairs).T)[0,1])
 def mom(a):
  x,y=np.array(a).T;return [len(x),sum(x),sum(y),x@x,y@y,x@y]
 def corr(m):
  n,x,y,xx,yy,xy=m.T;return (xy-x*y/n)/np.sqrt((xx-x*x/n)*(yy-y*y/n))
 m=np.array([mom(g[k]) for k in sorted(g)]);ci=bounds(corr(m[idx(len(m),20261117)].sum(1)));print(dom,len(m),np.mean(rs),np.std(rs),corr(m.sum(0)),ci,'frozen',ref[dom]['pooled_cluster_ci'],'Fisher z',np.arctanh(rs))
ds=L('results/x7/preds')['datasets']['tourism_monthly']; out=[]
for s in ds['seeds'].values():
 rows=[]
 for w in s['windows']:
  c=np.array(w['ctx']);den=np.abs(c[12:]-c[:-12]).mean();p=np.array(list(w['preds'].values()),float);y=w['y'];
  if den>0:rows.extend(zip(scores(c,w['preds']),1-abs(p-y).mean(1)/den,[w['series_idx']]*len(p)))
 a=np.array(rows);x,y,ids=a[np.isfinite(a).all(1)].T;out.append([np.corrcoef(x,y.clip(0,1))[0,1],np.corrcoef(x,y)[0,1],(y<=0).mean()]);
 if len(out)==1:
  groups=[np.where(ids==j)[0] for j in sorted(set(ids))]; print('tourism CI',bounds([np.corrcoef(x[ii],y[ii].clip(0,1))[0,1] for sample in idx(len(groups),20261118) for ii in [np.concatenate([groups[j] for j in sample])]]))
print('tourism',np.mean(out,0));d=L('audits/parent_x4_d1_overlap_impact')['per_seed'].values();print('overlap counts', [sum(r[k] for r in d) for k in ['overlapping','matched','unmatched','n_eval_tasks']],np.mean([[r['r_all'],r['r_nonoverlap']] for r in d],0))
g=L('results/gates/g0v3')['results'];means=[]
for dom in ['timeseries','irregular']:
 for split in range(3):
  ratios=[r[dom]['joint_eq']/r[dom]['specialist_C'] for k,r in g.items() if k.startswith('split'+str(split))];means.append(np.mean(ratios));print('D5',dom,split,means[-1],ti(ratios))
print('GO',[(v,sum(np.array(means)<=v)) for v in [1.15,1.20]])
for r in L('audits/x2_scripts/x2_ar_baselines')['ts_ar_baselines']:
 print('eq/AR(2)',r['key'],g[r['key']]['timeseries']['joint_eq']/r['AR(2)'])
d=L('results/p2/p2_tabular')['per_config'];print('honest ratios',[d[r['key']]['arms']['joint_eq']['mase_evalmean']/r['ridge_cross_mase'] for r in L('audits/x2_scripts/x2_baselines')['tabular_baselines']]);d=L('results/p2a/preds');rs=[d['tecator_s'+str(i)] for i in range(3)];x=sum(np.subtract(r['specialist_C']['se'],r['joint_eq']['se']) for r in rs);y=sum(np.array(r['specialist_C']['ny']) for r in rs);ii=idx(len(x),20261118);print('tecator',sum(x)/sum(y),np.quantile(x[ii].sum(1)/y[ii].sum(1),[.025,.975]),bounds(x[ii].sum(1)/y[ii].sum(1)))
p=L('results/p3/p3_results');base=np.array([v['pooled']['arms']['0.0']['corr'] for v in p['per_seed'].values()]);x=list(L('audits/x3_scripts/x3_probes')['per_seed'].values());fp=list(L('audits/x3_scripts/x3_family_prior')['per_seed'].values());prior=np.mean([r['greedy_Vprior'] for r in fp]);print('P3 baseline',base.mean(),'prior',prior,'delta',prior-base.mean(),'share',np.mean([r['r_within_Vprior'] for r in fp])/np.mean([r['r_within_V'] for r in fp]));print('MDE',np.mean([r['bootstrap']['MDE_80pct'] for r in x]));
for k in x[0]['v_router']['costcorrected_freeverif']:
 a=np.array([[r['v_router']['costcorrected_freeverif'][k][j] for j in ['corr','cost_chosen_only']] for r in x]);print(k,a.mean(0),a[:,0].mean()-base.mean())
greedy=np.array([r['v_router']['corr'] for r in x]);print('greedy-baseline',np.mean(greedy-base),ti(greedy-base));pol=np.array([r['v_trained_policy']['corr'] for r in x]);print('greedy-policy',np.mean(greedy-pol),ti(greedy-pol));print('wv sweep',[(k,np.mean([r['pooled']['arms'][k]['corr'] for r in p['per_seed'].values()])) for k in p['aggregate']['pooled']['arms']]);
d=L('results/expansion/m4_results');
for b in ['vf','probe']:
 x=np.array([np.subtract(r['_test_corr_v'],r['_test_corr_'+b]) for r in d.values()]);print('M4',b,x.mean(),bounds(x.ravel()[idx(x.size,20261120)].mean(1)),ti(x.mean(1)))
d=L('results/expansion/m1v2_results');print('M1',[(k,len(r['seeds']),max(abs(s['changed_frac_verifier_vs_fixed']) for s in r['seeds'].values()),np.mean([[s['logratio_vs_fixed']['verifier'][j] for j in ['mean','ci_lo','ci_hi']] for s in r['seeds'].values()],0)) for k,r in d.items()]);d=L('results/expansion/q2_dev_predictions');
for k in d['scratch']:
 lr=np.log(np.array(d['scratch'][k])/d['pretrained'][k]);print('Q2',k,len(lr),lr.mean(),lr.std(ddof=1),norm.cdf(-np.log(.9)*np.sqrt([11,88,44])/lr.std(ddof=1)-1.96))
