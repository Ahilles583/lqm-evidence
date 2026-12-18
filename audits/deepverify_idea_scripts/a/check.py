"""Aggregate-only R1 framing checks. No evaluation splits or producer imports."""
import json, re, hashlib
from pathlib import Path
from statistics import fmean, NormalDist

root=Path(__file__).resolve().parents[3]
def get(name):
    return json.loads((root/name).read_text())
r=get('results/r1/r1_result.json')
j=get('audits/parent_r1_placebo_minus_x.json')['strata']
a=get('audits/parent_r1_absolute_levels.json')['strata']
l=get('results/p1/claim_ledger.json')
claims={c['id']:c for c in l['claims']}
assert hashlib.sha256((root/'protocols/R1-protocol.md').read_bytes()).hexdigest()==r['protocol_sha256']
print(l['draft_version'],len(claims),'claims')
assert r['delta_min']==.01 and r['n_boot']==10000
arms=['X','placebo']; seeds=['0','1','2']; pooled={c:[] for c in arms}
lines={fn:(root/fn).read_text().splitlines() for fn in ['paper/P1-draft.md','paper/P2-draft-en.md','paper/P3-icbinb-en.md','review/R1-main-results.md']}
for fn,ver in zip(lines,re.findall(r'v[.\d]+',l['draft_version'])): assert ver in lines[fn][2]
checks=0; err=[]; contrast_err=[]; total=[0]*3
for s,b in r['strata'].items():
    m=2 if s=='S1' else 8
    assert m==b['m_bonferroni'] and set(seeds)==set(b['per_seed'])
    vals=[]; passes=[]
    print(s,m,'tail',.05/m)
    for c in arms:
        d=fmean(b['per_seed'][i][c] for i in seeds)
        err.append(abs(d-b['delta'][c]));lo=b['L'][c];hi=b['U'][c]
        assert lo<=d<=hi
        vals.extend([d,lo,hi]);pooled[c].append(d)
        tests=[lo>0,d>=.010,lo<=.010<=hi]
        total=[p+q for p,q in zip(total,tests)]
        passes.append(all(tests[:2]))
        print(c, *(f'{v:+.8f}' for v in [d,lo,hi,d-.01,hi-.01]), tests, 'ratio', round(.01/d,4) if d>0 else 'NA')
    verdict='PASS' if all(passes) else 'INCONCLUSIVE'
    assert b['verdict']==verdict and f"'{s}': '{verdict}'" in claims['C14']['value']
    assert f'{s} {vals[0]:+.5f}' in claims['C14']['value']
    for fn,n in zip(lines,[5,None,4,5]):
        if not n: continue
        row,=[z for z in lines[fn] if z.startswith('| '+s+' |') and 'INCONCLUSIVE' in z]
        assert str(b['n_clusters']) in row and verdict in row
        assert [float(x) for x in re.findall(r'[-+]?\d+\.\d+',row)]==[round(v,n) for v in vals],row
        checks+=len(vals)
    q=j[s]['per_seed']; pm=vals[0]-vals[3]
    for i in seeds:
        diff=b['per_seed'][i]['X']-b['per_seed'][i]['placebo']
        contrast_err.append(abs(diff-q[i]['delta']))
    assert abs(pm-j[s]['seed_mean']['delta'])<1e-15
    L,U,ovx,ovv=[fmean(q[i][k] for i in seeds) for k in ('ci_lo','ci_hi','share_X_eq_placebo','share_XV_eq_placebo')]
    assert L<=0<=U
    print('placebo-X, endpoints, half-width, overlap X/XV:',*(f'{x:+.8f}' for x in [pm,L,U,(U-L)/2,ovx,ovv]))
    heads=a[s]['cluster_balanced_arms']; best=max(a[s]['cluster_balanced_fixed'].values())
    print('XV - best fixed', heads['XV']-best, 'XV above best?', heads['XV']>best)
    for k,c in enumerate(arms):assert abs(heads['XV']-heads[c]-vals[3*k])<1e-14
for c in arms:
    print('pooled',c,fmean(pooled[c]));assert abs(fmean(pooled[c])-r['pooled_delta_descriptive'][c])<1e-15
print('cells',checks, 'max abs delta error',max(err),'max abs placebo-X error',len(contrast_err),max(contrast_err),'counts',total)
assert max(err+contrast_err)<1e-15
z=NormalDist().inv_cdf
print('normal approx m=2,8 MDE multiplier',*[z(1-.05/m)+z(.80) for m in (2,8)])
print('month-fold example: Jan21, Feb21, Jan22: implemented vs planned, contiguous')
print([(i%12+1,(i%12+1)%5,i%5) for i in [0,1,12]])

# Context: previously used G8 panel, not a fresh replication.
p=get('results/p3/p3_results.json')['per_seed']
for name in p['seed0']:
    rows=[v[name] for v in p.values()]
    rr=fmean(v['r_pooled_verifier'] for v in rows)
    d,oracle=[fmean(v['arms'][arm]['corr']-v['arms']['0.0']['corr'] for v in rows) for arm in ['0.1','oracle']]
    print(name,'r,delta,oracle',rr,d,oracle)
    if name=='pooled': print('threshold over delta',.02/d)
    assert d<.02 and oracle>.02
print('P3-INCONCLUSIVE')
syn=get('audits/arch_close_scripts/ab_run/a_result.json')
for c in arms:
    d=fmean(x['deltas'][c] for x in syn['per_seed'].values())
    print('A',c,d,syn['L'][c],syn['U'][c]); assert d>=.010 and syn['L'][c]>0
for row in (153,154):
    nums=[float(x) for x in re.findall(r'1\.\d+',lines['paper/P2-draft-en.md'][row-1])]
    assert len(nums)==6
    print('G0v2 printed means ts,irr',row,fmean(nums[:3]),fmean(nums[3:]))
print('P2',get('results/gates/g0v3_verdict.json')['final'])
print('Q2: MDE at m=8 for the two marginal tests vs zero, not gate power')
for s,b in get('results/r1/q2_power.json').items():
    if s!='S1':print(s,[(z(1-.05/8)+z(.80))*b[c]['sd_cluster']/b['n_eval_clusters']**.5 for c in arms])
print('R1 tensor demo')
import numpy as np
v=np.empty((2*6,6)).reshape(2,6,-1)
print('V, V[:,0], XV design',v.shape,v[:,0].shape,np.column_stack([np.empty((2,23)),v[:,0]]).shape)

