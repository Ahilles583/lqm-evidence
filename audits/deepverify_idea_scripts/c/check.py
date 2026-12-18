"""Independent calculations from DEV and published statistics only. Run from repo root."""
from pathlib import Path
import json, math, hashlib, statistics as st
import pymupdf
from scipy.stats import norm

def load(p):
    return json.loads(Path('results',p+'.json').read_text())

def exp(p):
    return load('expansion/'+p)

avg = st.mean
q = exp('q1_inventory')
blocks = [q['beijing_panel_split']['test_14d_blocks'],q['bike']['split']['test_14d_blocks']]
print('Q1', blocks, q['q1_gates'])
p = exp('q2_dev_predictions')
for t,n in zip(('beijing','bike'),blocks):
    a = p['pretrained'][t]
    for c in ['scratch','shuffled']:
        b = p[c][t]
        r = [math.log(y/x) for x,y in zip(a,b,strict=True)]
        print(t,c,len(a),avg(r),math.log(avg(b)/avg(a)))
        if c=='scratch':
            sd=st.stdev(r)
            for k in sorted({11,n}):
                print('power proxy',k,[float(norm.cdf(-math.log(.9)*math.sqrt(8*k/j)/sd-1.96)) for j in (1,2)])
full = exp('m1_full_results')
by_ds = [avg(1-s['mse_means']['verifier']/s['mse_means']['fixed'] for s in d['seeds'].values()) for d in full.values()]
print('M1',by_ds,avg(by_ds))
v2 = [s for d in exp('m1v2_results').values() for s in d['seeds'].values()]
print('M1v2',len(v2),sum(s['n_primary_windows'] for s in v2),max(s['changed_frac_verifier_vs_fixed'] for s in v2),max(abs(s['logratio_vs_fixed']['verifier']['mean']) for s in v2))
for key in ('raw_pseudo','oracle'):
    print(key,avg(s['logratio_vs_fixed'][key]['mean'] for s in v2))
a=[s['arms'] for s in exp('m4_results').values()]
for k in ('v_cascade','vf_cascade','probe_only'):
    print(k,avg(t[k]['corr'] for t in a),avg(t[k]['cost'] for t in a))
for k in ('vf_cascade','probe_only'):
    gain=[t['v_cascade']['corr']-t[k]['corr'] for t in a]
    print('M4',k,avg(gain),avg(g-.05*(t['v_cascade']['cost']-t[k]['cost']) for g,t in zip(gain,a)))
for s,t in load('r1/r1_result')['strata'].items():
    for c in t['delta']:
        v=[z[c] for z in t['per_seed'].values()]; assert abs(avg(v)-t['delta'][c])<1e-12
        print(s,c,avg(v),t['L'][c],t['U'][c],avg(v)>=.01 and t['L'][c]>0)
for k,d in load('p1/replication')['results'].items():
    print(k,[(a,avg(v[a]['r'] for v in d['per_seed'].values())) for a in ('V_old_real','V_learn')])
for i in (0,2):
    for m in ('timeseries','irregular'):
        for f in ('g0v2/g0v2_split'+str(i),'gates/g0v3'):
            z=[a[m] for k,a in load(f)['results'].items() if k.startswith('split'+str(i)+'_')]
            r=[t['joint_eq']/t['specialist_C'] for t in z]
            print(i,m,f,min(r),max(r),avg(r),sum(x<=1.2 for x in r), 'ratio-of-means',avg(t['joint_eq'] for t in z)/avg(t['specialist_C'] for t in z),'fs',avg(t['joint_eq_fewshot'] for t in z),'seedGO',sum(x<=1.2 or t['joint_eq_fewshot']<.8 for x,t in zip(r,z)))
tab=load('p2a/p2a_results')['results']
for name in sorted({k.rsplit('_s',1)[0] for k in tab}):
    print(name,[avg(t[a]['relmse'] for k,t in tab.items() if k.startswith(name+'_s')) for a in ('joint_eq','specialist_C','ridge')])
for pdf in sorted(Path('paper/latex').glob('p?/main.pdf')):
    with pymupdf.open(pdf) as doc:
        print(pdf,len(doc),[(n,k) for n,p in enumerate(doc,1) for k in ('References','Appendix A. Adversarial','LLM usage.') if k in p.get_text()])
    z=Path('release',pdf.parent.name+'-supplementary.zip');print(z,z.stat().st_size,hashlib.sha256(z.read_bytes()).hexdigest())
print('log counterexample',[(avg(map(math.log,z)),avg(map(math.log1p,z))) for z in ((.01,10),(1,1))])
