"""Verify selected manuscript headline values and rendered rollback landmarks."""
from pathlib import Path
from statistics import mean,pstdev
import json,re,pymupdf
R=Path(__file__).resolve().parents[3]
def load(p): return json.loads((R/p).read_text())
def check(label,x,y,n):
    print(label, x)
    if round(x,n)!=y: raise ValueError((label,x,y))
a=load('results/p1/replication.json')['results']; s=load('audits/parent_sensitivity.json')['results']
for d,m,sd,u in [('D1',-.306,.067,.262),('D2',-.362,.054,.003)]:
    v=[seed['V_old_real']['r'] for seed in a[d]['per_seed'].values()];check(d,mean(v),m,3);check(d+' SD',pstdev(v),sd,3);check(d+' unclipped',s['P1'][d]['r_unclip_mean'],u,3)
g=load('audits/parent_g534_check.json'); v=[mean(c['per_seed']) for c in g['go_cells'].values()];assert [sum(x<=h for x in v) for h in [1.15,1.2]]==[2,4]
t=load('audits/astra_tecator_rowclustered.json')['tecator'];check('Tecator',t['delta'],-.4163,4);assert [round(x,3) for x in t['ci']]==[-.765,.232]
b=load('results/p3/p3_results.json')['per_seed'];base=mean(x['pooled']['arms']['0.0']['corr'] for x in b.values());check('base',base,.445216079553,12);check('policy',mean(x['pooled']['arms']['0.1']['corr'] for x in b.values())-base,.0004,4);check('null',g['family_prior']['parent_r_prior']-base,.0019,4);check('direct',g['v_router']['lam0.05_corr']-base,.0145,4)
m=load('results/expansion/m4_summary.json');check('M4 vs VF',m['pooled_delta_v_vs_vf'],.0014,4);check('M4 vs probe',m['pooled_delta_v_vs_probe'],.0494,4)
pdf=pymupdf.open(R/'paper/latex/p3/main.pdf'); pages=[p.get_text() for p in pdf]; ref=next(i for i,p in enumerate(pages,1) if re.search('(?m)^References$',p));assert ref<=8
for marker in ['Table 2.', 'Table 4.', 'Table 5.', 'm4-cascade','LLM usage','Ethics statement']: assert marker in ''.join(pages[:ref])
print('PDF pages / References page:',len(pdf),ref)
