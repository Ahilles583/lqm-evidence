"""Read-only check from published R1 records, never from task or eval caches."""
from pathlib import Path
from datetime import date, datetime, timezone, timedelta
import calendar
import hashlib
import json
import subprocess
import zipfile
import numpy as np

ROOT = Path(__file__).resolve().parents[3]

def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)

def artifact(name):
    return json.loads((ROOT / name).read_bytes())

def target(s, start):
    if s in ('S1', 'S3'):
        return (datetime.fromtimestamp(start / 1000, timezone.utc) + timedelta(hours=48)).date()
    d = date.fromisoformat(start)
    if s == 'S4':
        return d + timedelta(days=60)
    holidays = set()
    for year in (d.year, d.year + 1):
        for m, day in [(1, 1), (6, 19), (7, 4), (11, 11), (12, 25)]:
            dt = date(year, m, day)
            holidays.add(dt + timedelta(days={5: -1, 6: 1}.get(dt.weekday(), 0)))
        for m, weekday, pos in [(1,0,2), (2,0,2), (5,0,-1), (9,0,0), (10,0,1), (11,3,3)]:
            days = [w[weekday] for w in calendar.monthcalendar(year, m) if w[weekday]]
            holidays.add(date(year, m, days[pos]))
    left = 60
    while left:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in holidays:
            left -= 1
    return d

protocol = 'protocols/R1-protocol.md'
raw = (ROOT / protocol).read_bytes()
sha = hashlib.sha256(raw).hexdigest()
result = artifact('results/r1/r1_result.json')
assert raw == git('show', '48a7d9b:' + protocol)
assert sha == result['protocol_sha256'] == artifact('data/r1/provenance.json')['protocol_sha256']
assert sha + '  ' + protocol in (ROOT / 'MANIFEST').read_text().splitlines()
print('protocol:', sha)
print(git('diff', '--numstat', 'cc7f585..HEAD', '--', 'audits/r1_scripts/').decode())
assert not git('diff', 'cc7f585..HEAD', '--', 'audits/r1_scripts/*.py')
log = (ROOT / 'audits/r1_scripts/recheck.log').read_text().splitlines()
expected = {'protocol-sha'}
for s in ('S1','S2','S3','S4'):
    expected.update(f'{s}:s{i}:{k}' for i in range(3) for k in ('spend','n-choices','delta-X','delta-placebo'))
    expected.update(f'{s}:{k}-{c}' for c in ('X','placebo') for k in ('agg-delta','L','U'))
    expected.add(s + ':verdict')
assert sorted(l.split()[1] for l in log if l.startswith('OK ')) == sorted(expected)
assert log[len(expected):] == ['ALL OK','RECHECK_EXIT=0']
print('exact checks:', len(expected))
for p in sorted((ROOT / 'release').glob('p?-supplementary.zip')):
    with zipfile.ZipFile(p) as z:
        names = set(z.namelist())
        assert (ROOT / 'LICENSE-DATA').read_text().splitlines()[40] == z.read('LICENSE-DATA').decode().splitlines()[40]
        for i in range(3):
            for path in [f'data/r1/cache_S2_seed{i}_d.npz', f'results/r1/r1_choices_S2_seed{i}.json']:
                assert path in names and z.read(path) == (ROOT / path).read_bytes()
        assert not any(k.startswith(('data/r1/raw/', 'data/r1/cache_S2_train_', 'data/r1/cache_S2_eval_', 'data/r1/cache_S2_dev_', 'data/r1/tasks_S2')) for k in names)
        print(p.name, len(names), 'S2 6/6; excluded 0; LICENSE-DATA:41 OK')
assert result['n_boot'] == 10000 and result['delta_min'] == .010
for s, m in [('S1',2), ('S2',8), ('S3',8), ('S4',8)]:
    records = [artifact(f'results/r1/r1_choices_{s}_seed{i}.json') for i in range(3)]
    ids = records[0]['eval_task_ids']
    assert all(r['eval_task_ids'] == ids and r['rewards_joined'] and r['protocol_sha256'] == sha for r in records)
    starts = [row['start'] for row in ids]
    days = [target(s, t) for t in (min(starts), max(starts))]
    clusters = sorted({row['cluster'] for row in ids})
    controls = ['X','placebo']
    ref = result['strata'][s]
    assert ref['m_bonferroni'] == m and ref['n_clusters'] == len(clusters)
    # Reduce each cluster before bootstrap, without ragged padding or repeated task arrays.
    by_seed = np.array([[[np.mean(r['d_by_cluster'][c][cl]) for c in controls] for cl in clusters] for r in records])
    for i, pair in enumerate(by_seed.mean(axis=1)):
        np.testing.assert_allclose(pair, [ref['per_seed'][str(i)][c] for c in controls], atol=1e-13, rtol=0)
    means = by_seed.mean(axis=0)
    delta = means.mean(axis=0)
    n = len(clusters)
    gen = np.random.Generator(np.random.PCG64(7103))
    samples = np.concatenate([means[gen.integers(n, size=(250,n))].mean(axis=1) for _ in range(40)])
    lo, hi = np.quantile(samples, [.05/m, 1-.05/m], axis=0)
    err = np.max(np.abs(np.array([delta,lo,hi]) - [[ref[k][c] for c in controls] for k in ('delta','L','U')]))
    verdict = 'PASS' if np.all((delta >= .010) & (lo > 0)) else 'INCONCLUSIVE'
    print(s, len(ids), n, *days, delta, lo, hi, verdict, 'max error', err)
    assert err < 1e-13 and verdict == ref['verdict']
