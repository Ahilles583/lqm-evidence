"""Independent R1 reconstruction from published contrasts only. Run with -B."""
import json
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
R = json.loads((ROOT / 'results/r1/r1_result.json').read_text())
P = json.loads((ROOT / 'audits/parent_r1_placebo_minus_x.json').read_text())
S = ('S1', 'S2', 'S3', 'S4')
K = ('0', '1', '2')
C = ('X', 'placebo')
F = ('delta', 'ci_lo', 'ci_hi')
T, B, RNG = .010, 10000, 7103
assert R['delta_min'] == T and R['n_boot'] == P['n_boot'] == B and P['rng_seed'] == RNG
assert set(R['strata']) == set(P['strata']) == set(S)
errors = defaultdict(dict)
out: dict = dict(numpy=np.__version__, threshold=T, n_boot=B, rng=RNG, strata={})


def diff(label, key, estimate, reference):
    err = abs(float(estimate) - reference)
    assert np.isfinite(err) and key not in errors[label]
    errors[label][key] = err
    return err


def bounds(samples, tail):
    # Explicit linear interpolation over the ordered B replicates.
    ordered = np.sort(samples, axis=0)
    index = np.array([tail, 1-tail]) * (len(samples)-1)
    i = index.astype(int)
    return ordered[i] + (index-i)[:, None] * (ordered[i+1]-ordered[i])


def read_cache(s, k):
    with np.load(ROOT / f'data/r1/cache_{s}_seed{k}_d.npz', allow_pickle=False) as z:
        return z['d_X'], z['d_placebo'], z['clusters']


def reconstruct(s, m):
    blocks = []
    caches = [read_cache(s, k) for k in K]
    first = caches[0][2]
    names, group, count = np.unique(first, return_inverse=True, return_counts=True)
    for x, p, ids in caches:
        assert ids.ndim == 1 and ids.shape == x.shape == p.shape
        assert np.array_equal(first, ids)
        # Aggregate task contrasts in one pass per column, not by padded resampling.
        block = np.array([np.bincount(group, weights=a)/count for a in (x,p,x-p)])
        assert np.isfinite(block).all()
        blocks.append(block)
    cube = np.stack(blocks)  # seed, contrast, sorted cluster
    n = len(names)
    # Equal counts per cluster across seeds verified above. Bootstrap by multiplicities.
    draw = np.random.Generator(np.random.PCG64(RNG)).integers(n, size=(B,n))
    weights = np.stack([np.bincount(row, minlength=n) for row in draw]) / n
    main = bounds(weights @ cube[:,:2].mean(axis=0).T, .05/m)
    post = bounds(weights @ cube[:,2].T, .025)
    means = cube.mean(axis=2)
    return n, len(first), means[:,:2], main, np.column_stack([means[:,2],post.T])


for s in S:
    r, p = R['strata'][s], P['strata'][s]
    m = 2 if s == 'S1' else 8
    assert r['m_bonferroni'] == m and set(r['per_seed']) == set(p['per_seed']) == set(K)
    n, nt, d, ci, post = reconstruct(s,m)
    assert n == r['n_clusters'] == p['n_clusters']
    a: dict = dict(m=m, clusters=n, tasks_per_seed=nt, main={}, pairs={})
    out['strata'][s] = a
    x = np.array([[r['per_seed'][k][c] for c in C] for k in K])
    y = np.array([[p['per_seed'][k][f] for f in F] for k in K])
    gap = x[:,0] - x[:,1]
    for i,k in enumerate(K):
        key = s+'/'+k
        err = diff('R_pair-P_pair',key,gap[i],y[i,0])
        for j,c in enumerate(C):
            diff('D-R_pair_'+c,key,d[i,j],x[i,j])
        for j,f in enumerate(F):
            diff('D-P_pair_'+f,key,post[i,j],y[i,j])
        a['pairs'][k] = dict(R=x[i].tolist(), R_diff=gap[i], P=y[i].tolist(), abs_diff=err,
                             D_main=d[i].tolist(), D_post=post[i].tolist())
    for j,c in enumerate(C):
        rd = r['delta'][c]
        est = d[:,j].mean()
        diff('mean_R-R_'+c,s,x[:,j].mean(),rd)
        diff('D-R_delta_'+c,s,est,rd)
        diff('D-R_ratio_'+c,s,T/est,T/rd)
        for b,f in enumerate(('L','U')):
            diff('D-R_'+f+'_'+c,s,ci[b,j],r[f][c])
        a['main'][c] = dict(R=[rd,r['L'][c],r['U'][c]], mean_R=x[:,j].mean(),
                            D=[est,*ci[:,j]], ratio=T/rd, ratio_D=T/est, U_minus_T=r['U'][c]-T)
    verdict = 'PASS' if np.all(d.mean(0)>=T) and np.all(ci[0]>0) else 'INCONCLUSIVE'
    assert verdict == r['verdict']
    a['verdict'] = verdict
    v = np.array([p['seed_mean'][f] for f in F])
    for j,f in enumerate(F):
        diff('mean_P-P_'+f,s,y[:,j].mean(),v[j])
        diff('D-P_mean_'+f,s,post[:,j].mean(),v[j])
    half = (v[2]-v[1])/2
    diff('D-P_half',s,(post[:,2].mean()-post[:,1].mean())/2,half)
    direct = r['delta']['X']-r['delta']['placebo']
    a['post'] = dict(P=v.tolist(), mean_P=y.mean(0).tolist(), D=post.mean(0).tolist(), half=half,
                     mean_R_diff=gap.mean(), R_delta_diff=direct,
                     err_mean=diff('mean_R_diff-P_mean',s,gap.mean(),v[0]),
                     err_direct=diff('R_delta_diff-P_mean',s,direct,v[0]),
                     err_commute=diff('mean_R_diff-R_delta_diff',s,gap.mean(),direct))

rows = out['strata']
pos = [s for s in S if all(rows[s]['main'][c]['R'][0]>0 for c in C)]
out['positive'] = pos
out['U_above'] = [s+'/'+c for s in S for c in C if rows[s]['main'][c]['U_minus_T']>0]
out['bands'] = {}
out['pooled'] = {}
for c in C:
    ratios = [rows[s]['main'][c]['ratio'] for s in pos]
    out['bands'][c] = [min(ratios), max(ratios)]
    pooled = np.mean([rows[s]['main'][c]['D'][0] for s in S])
    out['pooled'][c] = pooled
    diff('D-R_pooled',c,pooled,R['pooled_delta_descriptive'][c])
h = [rows[s]['post']['half'] for s in pos]
out['bands']['half'] = [min(h),max(h)]
out['bands']['other_half'] = {s:rows[s]['post']['half'] for s in S if s not in pos}
out['max_abs'] = {name:dict(n=len(e), maximum=max(e.values()), at=max(e,key=e.__getitem__)) for name,e in errors.items()}
out['errors'] = errors
assert len(errors['R_pair-P_pair']) == 12 and len(errors['R_delta_diff-P_mean']) == 4
(HERE / 'numbers.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
for s,a in rows.items():
    print(s, a['m'], a['clusters'], a['tasks_per_seed'], a['verdict'])
    for section in ('main','pairs','post'):
        print(section,json.dumps(a[section],allow_nan=False))
for field in ('positive','U_above','bands','pooled'):
    print(field,out[field])
for name,e in out['max_abs'].items():
    print(name, e['n'], e['maximum'],e['at'])
for s,a in rows.items():
    print(s,'ratios',*[f"{r['ratio']:.3f}" for r in a['main'].values()], 'U',*[f"{r['R'][2]:+.5f}" for r in a['main'].values()],
          'XV-pl',*[f'{v:+.5f}' for v in a['main']['placebo']['R']], 'pl-X',*[f'{v:+.6f}' for v in a['post']['P']], 'h',f"{a['post']['half']:.5f}")
assert all(e['maximum']<1e-14 for e in out['max_abs'].values())
