from pathlib import Path
import json,itertools
from statistics import NormalDist
import numpy as np
from scipy.stats import t,nct
from scipy.optimize import brentq
R=Path(__file__).resolve().parents[3]/'results/expansion'
def load(f):return json.loads((R/(f+'.json')).read_text())
q=load('q2_dev_predictions'); N=NormalDist(); effect=-np.log(.9)
for d in q['scratch']:
 p,s,h=[np.maximum(q[k][d],1e-12) for k in ['pretrained','scratch','shuffled']];z=np.log(s/p);sd=z.std(ddof=1);print('Q',d,len(z),z.mean(),np.log(h/p).mean(),sd,[round(N.cdf(effect/sd*np.sqrt(n)-1.96),4) for n in (11,88,44)],'MDE',1-np.exp(-(1.96+N.inv_cdf(.8))*sd/np.sqrt(88)))
a=load('m1_dev_gate_rows');v=[]
for d in dict.fromkeys(r['dataset'] for r in a):
 rows=[r for r in a if r['dataset']==d];v.append(np.mean([1-r['mse_oracle']/r['mse_fixed'] for r in rows]));print('dev',d,rows[0]['n_eval'],v[-1],np.mean([r['mse_raw_proxy']/r['mse_fixed'] for r in rows]))
print('median',np.median(v))
for full in [True,False]:
 x=load('m1_full_results' if full else 'm1v2_results');v=[];pls=[];plac=[]
 for d,g in x.items():
  rows=list(g['seeds'].values()); arms=list(rows[0]['mse_means'] if full else rows[0]['logratio_vs_fixed']);arms=[k for k in arms if k!='fixed'];a={k:np.mean([1-r['mse_means'][k]/r['mse_means']['fixed'] if full else r['logratio_vs_fixed'][k]['mean'] for r in rows]) for k in arms};v.append(a['verifier']);pls.append(a['placebo_verifier']);print('full' if full else 'v2',d,len(rows),a, 'changed max',max(r['changed_frac_verifier_vs_fixed'] for r in rows));
  if not full:
   pr=[r['winsorized_mse_ratio']['placebo_verifier'] for r in rows];plac+=pr;print(' panel',rows[0]['n_windows'],rows[0]['n_primary_windows'],'placebo',np.mean(pr),min(pr),max(pr))
 b=np.random.default_rng(20261120).choice(v,(2000,6)).mean(1);print('primary',np.mean(v),np.percentile(b,[2.5,97.5]),'placebo',np.mean(pls));
print('MDE multiplier',brentq(lambda u:nct.sf(t.ppf(.975,5),5,u)+nct.cdf(-t.ppf(.975,5),5,u)-.8,0,5)/np.sqrt(6))
m=load('m4_results');g=json.loads((R.parent/'gates/g8_preds.json').read_text());ids=[]
for i,(k,r) in enumerate(m.items()):
 ev=g['seeds'][k]['eval'];rows=[ev[j] for j in sorted(np.random.default_rng(20261120+i).permutation(len(ev))[150:])];assert np.allclose([z['corr']['core_icl'] for z in rows],r['_test_corr_probe']);ids.extend([json.dumps([z['fam'],z['sx'],z['qx'],z['sy'],z['qy']]) for z in rows]);print('cost/rate',k,[(u,r['arms'][u]['cost'],r['arms'][u]['esc_rate']) for u in ('v_cascade','vf_cascade')]);
print('distinct tasks',len(set(ids)),len(ids))
for a,b in [('v','vf'),('v','probe'),('vf','probe')]:
 z=np.array([np.subtract(r['_test_corr_'+a],r['_test_corr_'+b]) for r in m.values()]);s=z.mean(1);n=z.size; boot=np.random.default_rng(20261120).choice(z.ravel(),(2000,n)).mean(1);all_s=[np.mean(c) for c in itertools.product(s,repeat=3)];h=t.ppf(.975,2)*s.std(ddof=1)/np.sqrt(3);print(a,b,'seed',s,'mean',s.mean(),'task',np.sort(boot)[[50,1949]],'seedboot',np.percentile(all_s,[2.5,97.5]),'seed-t',s.mean()+np.array([-h,h]),'bonf-task',np.percentile(boot,[.625,99.375]))
