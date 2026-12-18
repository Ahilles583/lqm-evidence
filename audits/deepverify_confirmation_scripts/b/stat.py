"""Independent R1 audit. Input: published paired differences and aggregate JSON only."""
from pathlib import Path
import json
import re
import numpy as np
from statistics import NormalDist

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NEW, REF, N, CUT = 20261218, 7103, 10_000, .010
C = ['X', 'placebo']
Z = NormalDist().inv_cdf


def read(path):
    return json.loads((ROOT / path).read_text())


def check(x, y):
    e = float(np.max(np.abs(np.subtract(x, y))))
    assert e < 1e-12, (x, y, e)
    return e


def q(x, m=2):
    return np.quantile(x, [.05/m, 1-.05/m], axis=0, method='linear')


def resample(means, seed, length=1):
    # Rows: sorted time clusters; columns: arbitrary statistics, paired.
    k = len(means)
    g = np.random.Generator(np.random.PCG64(seed))
    sample = np.empty((N, means.shape[1]))
    for start in range(0, N, 200):
        ix = g.integers(k, size=(200, (k+length-1)//length))
        if length > 1:  # sensitivity only: consecutive observed blocks, circular
            ix = ((ix[..., None]+np.arange(length)) % k).reshape(200, -1)[:, :k]
        sample[start:start+200] = means[ix].mean(axis=1)
    return sample


def group(s):
    def load(seed):
        with np.load(ROOT / f'data/r1/cache_{s}_seed{seed}_d.npz', allow_pickle=False) as a:
            return a['clusters'], a['d_X'], a['d_placebo']
    data = [load(seed) for seed in range(3)]
    baseline = data[0][0]
    names, inv, counts = np.unique(baseline, return_inverse=True, return_counts=True)
    form = r'\d{4}-W\d\d' if s in ('S1', 'S3') else r'\d{4}-\d\d'
    assert all(re.fullmatch(form, key) for key in names)
    sets = []
    for ids, dx, dp in data:
        assert dx.shape == dp.shape == ids.shape and ids.ndim == 1
        assert np.all(np.abs([dx, dp, dx-dp]) <= 1)
        assert np.array_equal(ids, baseline)
        sets.append(np.column_stack([np.bincount(inv, weights=d)/counts for d in (dx, dp, dx-dp)]))
    meta: dict = dict(k=len(names), first=str(names[0]), last=str(names[-1]), tasks=len(baseline),
                      sizes=[int(counts.min()), int(counts.max())], aligned_ids=True)
    return np.stack(sets, axis=1), meta  # cluster x seed x contrast


def decision(point, bounds):
    return 'PASS' if np.all((point >= CUT) & (bounds[0] > 0)) else 'INCONCLUSIVE'


def toy():
    # Constant X, variable V, unpenalized intercept. Other tool fixed at .65.
    y = np.array([.7]*4 + [.3]*4)
    scores = []
    for v in (np.array([.6,.6,.6,.4,.4,.4,.4,.6]), np.array([.6]*4+[.4]*4)):
        z = (v-v.mean())/v.std()
        coef = z @ (y-y.mean())/(z@z+1)
        scores.append([np.corrcoef(y,v)[0,1], y.mean()+coef*(.6-v.mean())/v.std()])
    choices = np.array(scores)[:,1] > .65
    shifts = [float(np.diff(np.where(choices, a, .65))[0]) for a in (.8, .4)]
    return dict(correlation_score=scores, stronger_minus_weaker_reward=shifts)


def main():
    R = read('results/r1/r1_result.json')
    H = read('audits/parent_r1_placebo_minus_x.json')['strata']
    Q = read('results/r1/q2_power.json')
    assert R['n_boot'] == N and R['delta_min'] == CUT
    out = dict(seed=NEW, check_seed=REF, n=N, strata={}, toy=toy(), numpy=np.__version__)
    rows, errors, mc, points = [], [], [], []
    print('control  delta     published [L,U]      independent seed', NEW, ' [L,U]     new minus published')
    for s, m in zip(['S1','S2','S3','S4'], [2,8,8,8]):
        a, item = group(s)
        k = item['k']
        means = a.mean(axis=1)
        pt = means.mean(axis=0)[:2]
        points.append(pt)
        alt = q(resample(means[:,:2], NEW), m)
        # Second pass only for exact replication and estimator comparisons
        draws = resample(a.reshape(k,-1), REF).reshape(N,3,3)
        pooled = draws.mean(axis=1)
        ref = q(pooled[:,:2], m)
        block = q(resample(means[:,:2], NEW, 4), m)
        target = R['strata'][s]
        assert target['m_bonferroni'] == m and target['n_clusters'] == k == Q[s]['n_eval_clusters']
        pub = np.array([[target[key][c] for c in C] for key in ['L','U']])
        per_seed = a.mean(axis=0)
        err = check(ref, pub)
        errors.append(err)
        mc.append(np.max(np.abs(alt-pub)))
        item.update(m=m, ref_max_abs=err, contrasts={}, per_seed=per_seed.tolist(),
                    decision_new=decision(pt,alt), decision_ref=decision(pt,ref))
        assert item['decision_new'] == item['decision_ref'] == target['verdict']
        for j,c in enumerate(C):
            ip = Q[s][c]
            se = ip['sd_cluster']/np.sqrt(k)
            mde = 2.8016*se
            check(mde,ip['MDE_80'])
            check(pt[j],target['delta'][c])
            check(per_seed[:,j],[target['per_seed'][str(h)][c] for h in range(3)])
            change = alt[:,j]-pub[:,j]
            assert (alt[0,j]>0) == (pub[0,j]>0) and (alt[1,j]>CUT) == (pub[1,j]>CUT)
            item['contrasts'][c] = dict(delta=pt[j], published=pub[:,j].tolist(), replay=ref[:,j].tolist(),
                new=alt[:,j].tolist(), diff=change.tolist(), block4=block[:,j].tolist(),
                m8_ref=q(pooled[:,j],8).tolist(), mean_endpoints=q(draws[:,:,j],m).mean(axis=1).tolist(),
                gap=CUT-pt[j], ratio=CUT/pt[j] if pt[j]>0 else None,
                dev_k=ip['n_dev_clusters'], mde2=mde, mde_design=(Z(1-.05/m)+Z(.8))*se,
                eval_sd_over_sqrt_k=means[:,j].std(ddof=1)/np.sqrt(k))
            row = f'{s} {c} | {pt[j]:+.8f} | '+ ' | '.join(f'[{l:+.8f}, {u:+.8f}]' for l,u in [pub[:,j],alt[:,j],change])
            print(row)
            rows.append(row)
        post = q(draws[:,:,2]).mean(axis=1)
        def from_json(t):
            return [t['delta'], t['ci_lo'], t['ci_hi']]
        h_errors = [check([per_seed[h,2], *q(draws[:,h,2])],from_json(H[s]['per_seed'][str(h)])) for h in range(3)]
        h_errors.append(check([per_seed[:,2].mean(), *post],from_json(H[s]['seed_mean'])))
        item['post'] = dict(delta=per_seed[:,2].mean(), avg_bounds=post.tolist(), half_width=np.ptp(post)/2,
                            pooled=q(pooled[:,2]).tolist(), max_error=max(h_errors))
        out['strata'][s] = item
    avg = np.mean(points,axis=0)
    check(avg, [R['pooled_delta_descriptive'][c] for c in C])
    assert len(rows)==8
    out.update(max_abs_ref=max(errors), max_abs_new=max(mc), pooled=avg.tolist(),
               z8=Z(1-.05/8)+Z(.8), z_ratio=(Z(1-.05/8)+Z(.8))/2.8016,
               count=len(rows), max_seed_delta=max(max(x[:2]) for t in out['strata'].values() for x in t['per_seed']))
    for key,t in out.items():
        if key != 'strata': print(key,t)
    for s,v in out['strata'].items():
        print(s,{k:t for k,t in v.items() if k not in ('per_seed','contrasts')})
        for c,d in v['contrasts'].items():
            print(c,{k:t for k,t in d.items() if k not in ('published','replay','new','diff')})
    (HERE/'checks.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')


if __name__ == '__main__':
    main()
