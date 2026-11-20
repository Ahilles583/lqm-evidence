"""Read-only P1 numerical review; run from any directory."""
import json, re
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[3]
def load(p): return json.loads((R/p).read_text())
p=load('results/p1/preds_real.json')['seeds']; rep=load('results/p1/replication.json')['results']; draft=(R/'paper/P1-draft.md').read_text().splitlines()
rows={}; pool={}; diffs=[]
for d in rep:
    pool[d]=[]
    for s,rec in p.items():
        pairs=[]
        for t in rec['eval']:
            if t['domain']!=d: continue
            sy=np.array(t['sy']); names=list(t['preds']); a=np.array([t['preds'][n] for n in names]); agree=((abs(a[:,None]-a).mean(axis=2)<.5).sum(axis=1)-1)/(len(a)-1); bound=((a>=sy.min()-3*sy.std())&(a<=sy.max()+3*sy.std())&(abs(a)<1000)).all(axis=1)
            pairs.extend(zip((agree+bound)/2,[t['corr'][n] for n in names]))
        pool[d].extend(pairs); r=np.corrcoef(np.array(pairs).T)[0,1]; diffs.append(abs(r-rep[d]['per_seed'][s]['V_old_real']['r']))
    print(d,'pooled',np.corrcoef(np.array(pool[d]).T)[0,1]);print(d,'Spearman per seed',[round(x['V_old_real']['rho'],3) for x in rep[d]['per_seed'].values()])
print('max raw-score Pearson discrepancy',max(diffs))
s=load('audits/parent_sensitivity.json')['results']; configs=[s['G8_pooled'],*s['P1'].values(),*s['X7'].values()]; print('negative nonfloored',sum(x['r_nonfloored_mean']<0 for x in configs),len(configs));print('vf vs probe',np.mean([v['delta_vf_vs_probe']['mean'] for v in load('results/expansion/m4_results.json').values()]))
# Enumerate all numeric prose for a release editor; no equivalence inferred from mere string matches.
for i,line in enumerate(draft,1):
    if re.search(r'\d',line): rows[i]=re.findall(r'[+−-]?\d+(?:[.,]\d+)?(?:e[+-]?\d+)?',line)
print('draft lines containing digits',len(rows))
