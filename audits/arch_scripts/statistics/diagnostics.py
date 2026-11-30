from pathlib import Path
import numpy as np,json
from scipy.stats import t
root=Path(__file__).resolve().parents[3]
def load(p):return json.loads((root/(p+'.json')).read_text())
def raw(r):return np.r_[r['sy'],r['qy']]*r['ys']+r['ym']
def match(a,b):
 for n in range(8,min(len(a),len(b))+1):
  u,v=a[-n:],b[:n];design=np.column_stack((v,np.ones(n)));fit=design@np.linalg.lstsq(design,u,rcond=None)[0]
  if max(abs(fit-u))<1e-6*max(1,max(abs(u))):return True
 return False
counts=[]
for s in load('results/p1/preds_real')['seeds'].values():
 rows=[]
 for e in s['eval']:
  if e['domain']!='D1':continue
  pairs=[(raw(tr),raw(e)) for tr in s['train'] if tr.get('asset')==e['asset'] and tr['domain']=='D1'];rows.append([any(match(a,b) for a,b in pairs),any(match(a,b) or match(b,a) for a,b in pairs)])
 counts.append(np.sum(rows,0))
print('overlap one/both directions',counts,np.sum(counts,0))
p=load('results/p3/p3_results');w=load('audits/w3_scripts/stat/p3_prior_share_out');delta=np.array([w[k]['greedy_V']-v['pooled']['arms']['0.0']['corr'] for k,v in p['per_seed'].items()]);print('W3 greedy',delta,delta.mean(),delta.mean()+np.array([-1,1])*t.ppf(.975,2)*delta.std(ddof=1)/np.sqrt(3));print('P3 family pass count',[(f,max(np.mean([v[f]['arms'][a]['corr']-v[f]['arms']['0.0']['corr'] for v in p['per_seed'].values()]) for a in ['0.1'])) for f in p['per_seed']['seed0'] if f!='pooled']);x=load('audits/x3_scripts/x3_probes')['per_seed'];print('MDE family',2.8*np.mean([v['bootstrap']['se'] for v in x.values()]));print('tourism frozen', {k:v for k,v in load('results/x7/x7_results')['datasets']['tourism_monthly'].items() if k.startswith(('ci_clip','boot_p','holm'))});print('D2 other frozen',load('audits/x1_scripts/x1_recompute5_out')['D2_pooled_task_cluster'])
