"""Read-only recheck from shipped observations. Run from any directory."""
import json
from pathlib import Path
from statistics import mean, pstdev, correlation
root = Path(__file__).resolve().parents[3]
def load(p): return json.loads((root / p).read_text())
def close(x,y): assert abs(x-y)<1e-10,(x,y)
a=load('results/p3/p3_results.json')['aggregate']['pooled']['arms']; g=load('audits/parent_g534_check.json'); c=g['baseline_correction']; b=a['0.0']['mean_corr']; w=a['0.2']['mean_corr']; close(b,g['family_prior']['trained_wv0_corr']); close(w,c['wrong_baseline']); close(b,c['correct_baseline'])
f=load('audits/parent_x3_family_prior_check.json'); f=f.get('aggregate',f); f=f.get('agg',f)['greedy_prior']; v=load('audits/x3_scripts/x3_probes.json')['aggregate']['v_router']['costcorrected_freeverif']['lam=0.05']['corr']; close(f-b,load('audits/glm53_4_scripts/s4_gates.json')['weak_verifier_delta']);
for x,k,y in [(f,'null_verifier_delta',g['family_prior']['null_verifier_delta']),(v,'v_router_delta',g['v_router']['delta_vs_wv0'])]:
 close(x-b,y); close(x-w,c[k+'_old']); close(x-b,c[k+'_new']); print(k,x-w,x-b,w-b)
m=load('results/expansion/m4_results.json'); s=load('results/expansion/m4_summary.json');
for k in ['vf','probe']:
 dif=[x-y for r in m.values() for x,y in zip(r['_test_corr_v'],r['_test_corr_'+k],strict=True)]; close(mean(dif),s['pooled_delta_v_vs_'+k]); print('M4',k,len(dif),mean(dif))
p=load('results/p1/preds_real.json')['seeds']; r=load('results/p1/replication.json')['results'];
for dom in ['D1','D2']:
 rs=[]; ps=[]
 for seed,d in p.items():
  if dom=='D2': assert not ({z['task_id'] for z in d['train'] if z['domain']==dom}&{z['task_id'] for z in d['eval'] if z['domain']==dom})
  V=[]; C=[]
  for z in d['eval']:
   if z['domain']!=dom: continue
   sy=z['sy']; q=z['qy']; sd=pstdev(sy); preds=z['preds']; den=mean(abs(y-mean(sy)) for y in q)+1e-6
   for t,h in preds.items():
    cc=max(0,1-mean(abs(x-y) for x,y in zip(h,q,strict=True))/den); close(cc,z['corr'][t]); C.append(cc); ok=all(min(sy)-3*sd<=x<=max(sy)+3*sd and abs(x)<1000 for x in h); agree=mean(mean(abs(x-y) for x,y in zip(h,o,strict=True))<.5 for u,o in preds.items() if u!=t); V.append((ok+agree)/2)
  rr=correlation(V,C); z=r[dom]['per_seed'][seed]['V_old_real']; close(rr,z['r']); rs.append(rr); ps.append(z['p'])
 print(dom,mean(rs),'max row p',max(ps))
