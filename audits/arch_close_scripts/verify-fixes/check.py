"""Run from repository root with numpy installed; source artifacts are read-only."""
import hashlib, json, subprocess, sys, tempfile, zipfile
from pathlib import Path
import numpy as np


def load(path):
    return json.loads(Path(path).read_text())


def series(r):
    return np.array(r['sy'] + r['qy']) * r['ys'] + r['ym']


def aligned(a, b):
    for n in range(8, min(len(a), len(b)) + 1):
        u, v = a[-n:], b[:n]
        x = v - v.mean()
        slope = x @ (u-u.mean()) / (x@x) if x@x else 0
        if np.abs(u-u.mean()-slope*x).max() < 1e-6 * max(1, np.abs(u).max()):
            return True
    return False


flags = []
for s in load('results/p1/preds_real.json')['seeds'].values():
    for e in s['eval']:
        if e['domain'] != 'D1': continue
        v = series(e)
        pool = [series(t) for t in s['train'] if t['domain']=='D1' and t['asset']==e['asset']]
        flags.append((any(aligned(u,v) for u in pool), any(aligned(v,u) for u in pool)))
n, f, b = len(flags), sum(x for x,y in flags), sum(x or y for x,y in flags)
p = load('audits/parent_arch_overlap_check.json')
assert (n,f,b)==tuple(p[k] for k in ('total_eval_D1','forward_direction_matches','both_directions_matches'))
print('overlap', n,f,b,100*f/n,100*b/n)
g = load('audits/parent_g534_check.json'); arms = load('results/p3/p3_results.json')['aggregate']['pooled']['arms']; base=arms['0.0']['mean_corr']; delta=[v-base for v in (g['family_prior']['parent_r_prior'],g['v_router']['lam0.05_corr'])]; print('baseline, deltas',base,delta)
assert delta==[g['family_prior']['null_verifier_delta'],g['v_router']['delta_vs_wv0']]
ledger=load('results/p1/claim_ledger.json'); c=next(c for c in ledger['claims'] if c['id']=='C7')
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp); (root/'p1').mkdir(); print('C7',c['independent_recheck'])
    for expected, label in [(0,'WEAKENED'),(1,'UNCHECKED')]:
        (root/'p1/claim_ledger.json').write_text(json.dumps(ledger)); r=subprocess.run(['make','-s','verify',f'RES={root}',f'PY={sys.executable}'],capture_output=True,text=True); print('make',r.returncode,r.stdout.strip(),r.stderr.strip()); assert (r.returncode!=0)==bool(expected) and label in r.stdout and 'C7' in r.stdout; c['independent_recheck'].pop('status',None)
archives=sorted(Path('release').glob('*-supplementary.zip')); assert archives
for path in archives:
    with zipfile.ZipFile(path) as z:
        names=z.namelist(); rows=[l.split('  ',1) for l in z.read('MANIFEST').decode().splitlines()]; assert len(names)==len(set(names))==len(rows)+1 and {n for h,n in rows}==set(names)-{'MANIFEST'}; assert all(hashlib.sha256(z.read(n)).hexdigest()==h for h,n in rows); print(path.name,len(names),len(rows))
