"""Independent IDEA checks; only published aggregates and expansion dev pilot. Run from root."""
import json, math, statistics as st, re, hashlib
from pathlib import Path

def load(f): return json.loads(Path(f+'.json').read_text())
def exp(f): return load('results/expansion/'+f)
R=load('results/r1/r1_result'); P=load('audits/parent_r1_placebo_minus_x')['strata']
assert hashlib.sha256(Path('protocols/R1-protocol.md').read_bytes()).hexdigest()==R['protocol_sha256']
assert R['delta_min']==.01
avg=st.mean
arms=('X','placebo'); all_d=[]; discrepancies=[]; residual=[]; count=0
for s,row in R['strata'].items():
    assert row['m_bonferroni']==(2 if s=='S1' else 8)
    vals=[]; ds=[]; ok=True
    for c in arms:
        d=avg(seed[c] for seed in row['per_seed'].values()); l,u=row['L'][c],row['U'][c]
        discrepancies.append(abs(d-row['delta'][c])); ds.append(d); vals.extend([d,l,u])
        ok &= d>=.01 and l>0
        print(s,c,*[round(v,7) for v in [d,l,u]],'L>0',l>0,'U>.01',u>.01,'ratio',round(.01/d,3) if d>0 else None)
    assert ('PASS' if ok else 'INCONCLUSIVE')==row['verdict']; all_d.append(ds)
    for f,n in [('paper/P1-draft.md',5),('paper/P3-icbinb-en.md',4),('review/R1-main-results.md',5)]:
        line,=[t for t in Path(f).read_text().splitlines() if t.startswith('| '+s+' |') and 'INCONCLUSIVE' in t]
        assert list(map(float,re.findall(r'[+-]?\d+\.\d+',line)))==[round(x,n) for x in vals],line
        count+=len(vals)
    q=P[s]['per_seed']
    for k,t in row['per_seed'].items(): residual.append(abs(t['X']-t['placebo']-q[k]['delta']))
    lo,hi,a,b=[avg(t[key] for t in q.values()) for key in ['ci_lo','ci_hi','share_X_eq_placebo','share_XV_eq_placebo']]
    print('P-X',ds[0]-ds[1],lo,hi,(hi-lo)/2,'overlaps',a,b)
print('cells',count,'errors',max(discrepancies),len(residual),max(residual),'pooled',list(map(avg,zip(*all_d))))
assert max(discrepancies+residual)<1e-14
A=load('audits/arch_close_scripts/ab_run/a_result');print('A',[(avg(t['deltas'][c] for t in A['per_seed'].values()),A['L'][c]) for c in arms])
B=[t['pooled'] for t in load('results/p3/p3_results')['per_seed'].values()]; print('P3',avg(t['r_pooled_verifier'] for t in B),[avg(t['arms'][a]['corr']-t['arms']['0.0']['corr'] for t in B) for a in ['0.1','oracle']])
q=exp('q1_inventory');d=exp('q2_dev_predictions');print('Q1',q['q1_gates'])
for task,N in [('beijing',q['beijing_panel_split']['test_14d_blocks']),('bike',q['bike']['split']['test_14d_blocks'])]:
    sd=st.stdev(math.log(x)-math.log(y) for x,y in zip(d['scratch'][task],d['pretrained'][task],strict=True))
    print(task,N,[st.NormalDist().cdf(math.log(10/9)*math.sqrt(8*n)/sd-1.96) for n in [11,N]])
print('M1', [avg(1-t['mse_means']['verifier']/t['mse_means']['fixed'] for t in v['seeds'].values()) for v in exp('m1_full_results').values()])
v2=[t for v in exp('m1v2_results').values() for t in v['seeds'].values()];print('M1v2',len(v2),max(abs(t['logratio_vs_fixed']['verifier']['mean']) for t in v2),max(t['changed_frac_verifier_vs_fixed'] for t in v2))
for price in [0,.05]:
    net=lambda m:m['corr']-price*m['cost']
    print('M4',price,avg(net(t['arms']['v_cascade'])-net(t['arms']['vf_cascade']) for t in exp('m4_results').values()))
print('G0',load('results/gates/g0v3_verdict')['final'])
