"""Offline evidence inventory. No raw or split files, no historical blob reads.
The public prediction dump is inspected as bytes: count metadata tags only.
Run with -B; emits JSON on stdout, does not edit the release.
"""
import collections as co
import hashlib, json, re, subprocess, zipfile
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[3]
def git(*args):
    return subprocess.check_output(['git', *args], cwd=root).decode().splitlines()
def digest(b):
    return hashlib.sha256(b).hexdigest()
def load(name):
    return json.loads((root / name).read_bytes())

head = git('rev-parse','HEAD')[0]
assert head.startswith('7982c8c')
index = set(git('ls-files'))
tree = set(git('ls-tree','-r','--name-only','HEAD'))
assert index == tree
ids = ['VIXCLS','DGS10','DCOILWTICO','DTWEXBGS']
raw = {f'data/r1/raw/fred/{s}.csv' for s in ids}
def excluded(s):
    return {f'data/r1/cache_{s}_{split}_{k}.npz' for split in ('train','dev','eval') for k in ('preds','feats')} | {f'data/r1/tasks_{s}.json.gz', f'data/r1/cache_{s}_train_labels.npz'}
forbidden = raw | excluded('S2')
pr = 'results/p1/preds_real.json'
report = {'commit':head, 'local':{p:{'present':(root/p).is_file(),'indexed':p in index, 'ignore':git('check-ignore','-v',p)[0]} for p in sorted(forbidden)}, 'other_indexed':{s:sorted(index & excluded(s)) for s in ('S1','S3','S4')}}
assert not index & forbidden
history = co.defaultdict(list)
rev = ''
for l in git('log','--all','--full-history','--no-renames','--name-status','--format=@%h'):
    if l.startswith('@'): rev = l[1:]
    if '\t' not in l: continue
    status,p = l.split('\t',1)
    if p.startswith('data/r1/raw/') or re.search(r'(?i)(?:VIXCLS|DGS10|DCOILWTICO|DTWEXBGS|fred).*\.csv|cache_S2_(train|dev|eval)|tasks_S2|preds_real\.json',p):
        history[p].append([rev,status])
report['history_names'] = history
report['old_new_metadata'] = [git('ls-tree','-l',r,pr)[0] for r in ('4ea3961^','HEAD')]
report['zip_tracked'] = sorted(p for p in index if p.endswith('-supplementary.zip'))
prov = load('data/r1/provenance.json')
report['fred_metadata'] = {i:r for i,r in enumerate(prov['sources']) if r.get('path') in raw}
assert len(report['fred_metadata']) == 4
report['frozen_at'] = prov['frozen_at']
html = {f'planning/license-sources/fred-{i}.html' for i in ids+['terms']}
audit = (root/'planning/LICENSE-audit.md').read_text()
lic = (root/'release/nc-deposit/LICENSE-FRED').read_text()
report['html'] = {}
for p in sorted(html):
    b = (root/p).read_bytes()
    count = [n for n,x in enumerate(b.splitlines(),1) if re.search(rb'series-meta-observation-value">[0-9.]+</span>',x)]
    report['html'][p] = {'bytes':len(b),'sha256':digest(b),'in_audit':digest(b) in audit,'in_license_fred':digest(b) in lic,'observation_value_lines':count}
report['raw_sha_in_license'] = sum(r['sha256'] in lic for r in report['fred_metadata'].values())
# Count only serialized metadata, not observation or prediction values. Check
# every record header against producer layout. Never deserialize any split.
b = (root/pr).read_bytes()
headers = list(re.finditer(rb'"domain": "(D[12])", [^{}]{0,90}?"split": "(train|eval)", "seed": ([0-9]+)',b))
assert len(headers) == b.count(b'"domain"')
train = co.Counter(); fields = co.Counter()
for i,h in enumerate(headers):
    if h[1] != b'D1': continue
    assert h[2] == b'train'
    train[h[3].decode()] += 1
    end = headers[i+1].start() if i+1 < len(headers) else len(b)
    keys = re.compile(rb'"(sy|qy|ym|ys|sx)":').findall(b,h.end(),end)
    fields.update(k.decode() for k in set(keys))
assert sum(train.values()) == b.count(b'"D1"')
report['public_header_counts'] = dict(co.Counter((h[1]+b':'+h[2]).decode() for h in headers))
report['D1_train_per_seed'] = train
report['D1_train_field_coverage'] = fields
report['D1_sha256'] = digest(b)
ledger = 'results/p1/claim_ledger.json'
c2 = next(c for c in load(ledger)['claims'] if c['id']=='C2')
report['C2'] = c2['independent_recheck']
report['C2_pred_hash16_matches'] = c2['artifacts']['preds_real.json'] == digest(b)[:16]
report['D1_slots_if_producer_shapes'] = {'query':16*sum(train.values()),'support':32*sum(train.values())}
# Public derived statistics only. Independently check arrays against clustered JSON.
report['S2'] = {}
reference = None
for seed in range(3):
    rec = load(f'results/r1/r1_choices_S2_seed{seed}.json')
    assert rec['seed']==seed and rec['stratum']=='S2' and rec['rewards_joined']
    assert rec['script_sha256'] == digest((root/'audits/r1_scripts/run_r1.py').read_bytes())
    report['common_hash']={'in_choices':rec['common_sha256'],'current':digest((root/'audits/r1_scripts/common.py').read_bytes()),'c9674d2':digest(subprocess.check_output(['git','show','c9674d2:audits/r1_scripts/common.py'],cwd=root))}
    assert rec['common_sha256'] == report['common_hash']['c9674d2']
    assert rec['protocol_sha256'] == digest((root/'protocols/R1-protocol.md').read_bytes())
    tasks = rec['eval_task_ids']; clusters = np.array([r['cluster'] for r in tasks]); n=len(tasks)
    if seed==0: reference=tasks
    assert tasks == reference and all(set(t)=={'series','start','cluster'} for t in tasks)
    for arm in ['XV','X','placebo']:
        scores=np.array(rec['tool_scores'][arm]); assert scores.shape==(n,6)
        assert np.array_equal(scores.argmax(axis=1),rec['choices'][arm])
    summary = {'fields':sorted(rec),'tasks':n,'by_series':co.Counter(t['series'] for t in tasks),'clusters':len(set(clusters)),'scores_shape_each':list(scores.shape),'checks':{}}
    with np.load(root/f'data/r1/cache_S2_seed{seed}_d.npz',allow_pickle=False) as z:
        assert sorted(z.files)==['clusters','d_X','d_placebo'] and np.array_equal(z['clusters'],clusters)
        for ctrl in ['X','placebo']:
            d=z['d_'+ctrl]; groups=rec['d_by_cluster'][ctrl]
            assert set(groups)==set(clusters) and d.shape==(n,)
            assert all(np.array_equal(d[clusters==k],v) for k,v in groups.items())
            delta=float(np.mean([d[clusters==k].mean() for k in sorted(groups)]))
            assert abs(delta-rec['delta'][ctrl]) < 1e-14
            summary['checks'][ctrl]={'matched_rows':len(d),'zeroes':int(np.sum(d==0)),'delta':delta}
    report['S2'][seed]=summary
report['S2_totals'] = {'task_seed':sum(v['tasks'] for v in report['S2'].values()),
                       'diffs':sum(c['matched_rows'] for v in report['S2'].values() for c in v['checks'].values()),
                       'mean_delta':{a:float(np.mean([v['checks'][a]['delta'] for v in report['S2'].values()])) for a in ['X','placebo']}}
# Check claims for S1 and S4 in parallel with S2. Compare scoped ZIP files
# against the working tree, the git tree and the archive's own manifest.
paired = {f'data/r1/cache_S{s}_seed{k}_d.npz' for s in range(1,5) for k in range(3)}
choices = {f'results/r1/r1_choices_S{s}_seed{k}.json' for s in range(1,5) for k in range(3)}
r1data = paired | {'data/r1/provenance.json','data/r1/registry.json'}
mixed = ['results/r1/q2_power.json','audits/parent_r1_absolute_levels.json','audits/parent_r1_placebo_minus_x.json']
report['other_blocks'] = {}
for p in mixed:
    v=load(p);v=v.get('strata',v)
    report['other_blocks'][p] = {s:list(v[s]) for s in ('S1','S2','S4')}
report['n_nc_files'] = len([p for p in index if p.startswith('release/nc-deposit/')])
selected = r1data | choices | html | set(mixed) | {pr,ledger,'results/p1/replication.json','DATA-SOURCES.md','planning/LICENSE-audit.md','planning/tecator-permission-note.txt','results/r1/r1_result.json','results/r1/q1_inventory.json','planning/license-sources/binance-TERMS_AND_CONDITIONS.md','planning/license-sources/coinmetrics-LICENSE.txt','.gitignore'}
assert selected <= index
assert not git('diff','--name-only','HEAD','--',*sorted(selected))
hashes = {p:digest((root/p).read_bytes()) for p in selected}
report['zip'] = {}
for i in range(1,4):
    p = f'release/p{i}-supplementary.zip'
    with zipfile.ZipFile(root/p) as z:
        names=set(z.namelist());assert len(names)==len(z.namelist())
        manifest = {k:h for h,k in (line.split('  ',1) for line in z.read('MANIFEST').decode().splitlines())}
        missing = sorted(selected-names)
        drift = sorted(k for k in selected & names if digest(z.read(k)) != hashes[k] or manifest.get(k)!=hashes[k])
        lic_anon = (root/'LICENSE-DATA').read_text().replace('Copyright 2026 The Authors (identity withheld for review)','Copyright 2026 The Authors (identity withheld for review)').replace('The Authors (2026).','The Authors (2026).')
        report['zip'][p] = {'sha256':digest((root/p).read_bytes()),'count':len(names),'tested':len(selected),'missing':missing,'drift':drift,'r1data_extra':sorted(k for k in names-r1data if k.startswith('data/r1/')),'forbidden_basename_hits':sorted(k for k in names if Path(k).name in {Path(q).name for q in forbidden}),'release_subtree':sorted(k for k in names if k.startswith('release/')),'anon_data_license_matches':z.read('LICENSE-DATA')==lic_anon.encode(),'readme_matches':z.read('SUPPLEMENTARY-README.md')==(root/'release/SUPPLEMENTARY-README.md').read_bytes()}
print(json.dumps(report,indent=2,ensure_ascii=False))
