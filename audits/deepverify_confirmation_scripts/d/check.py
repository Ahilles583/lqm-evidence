"""Read-only R1 D cross-check. No task arrays, splits, or producer imports."""
from pathlib import Path
from statistics import fmean
from zipfile import ZipFile
from subprocess import check_output
import json
import os
import re
import unicodedata
from importlib import import_module
pymupdf = import_module('pymupdf')

out = Path(__file__).resolve().parent
os.chdir(out.parents[2])
files = dict(p1='paper/P1-draft.md', p2='paper/P2-draft-en.md', p3='paper/P3-icbinb-en.md', app='review/R1-p1-appD-en.md', rep='review/R1-replication-section-en.md', ins='review/R1-p3-insert-en.md', ru='review/R1-main-results.md')
text = {k: Path(f).read_text().splitlines() for k,f in files.items()}
def line(k,n): return text[k][n-1]
def load(f): return json.loads(Path(f).read_text())
R = load('results/r1/r1_result.json')
H = load('audits/parent_r1_placebo_minus_x.json')['strata']
M = R['delta_min']
assert M == .010 and set(R['strata']) == set(H) == {'S1','S2','S3','S4'}
A = ['X','placebo']
seeds = ['0','1','2']
summary: dict = dict(commit=check_output(['git','rev-parse','HEAD'],text=True).strip(),files=files)
rows = summary['strata'] = {}
errors=[]
for s,r in sorted(R['strata'].items()):
    q=r['per_seed']; h=H[s]['per_seed']
    assert set(q)==set(h)==set(seeds)
    d={a:fmean(q[i][a] for i in seeds) for a in A}
    assert all(abs(d[a]-r['delta'][a]) < 1e-15 for a in A)
    vals=[q[i]['X']-q[i]['placebo'] for i in seeds]
    errors.extend(abs(z-h[i]['delta']) for z,i in zip(vals,seeds))
    lo,hi=[fmean(h[i][k] for i in seeds) for k in ('ci_lo','ci_hi')]
    ph=dict(delta=fmean(vals),ci_lo=lo,ci_hi=hi)
    assert all(abs(v-H[s]['seed_mean'][k])<1e-15 for k,v in ph.items())
    ph.update(half_width=(hi-lo)/2,contains_zero=lo<=0<=hi)
    verdict='PASS' if all(d[a]>=M and r['L'][a]>0 for a in A) else 'INCONCLUSIVE'
    assert verdict==r['verdict'] and r['m_bonferroni']==(2 if s=='S1' else 8)
    rows[s]=dict(delta=d,L=r['L'],U=r['U'],ratio={a:M/d[a] for a in A if d[a]>0},U_above=[a for a in A if r['U'][a]>M],verdict=verdict,posthoc=ph,overlap={a:fmean(h[i]['share_'+a+'_eq_placebo'] for i in seeds) for a in ['X','XV']})
    print(s,rows[s])
summary['pairs']=len(errors);summary['max_pair_error']=max(errors)
print('pairs/max abs err',len(errors),max(errors))
assert len(errors)==12 and max(errors)<1e-15
for a in A:
    ratios=[r['ratio'][a] for r in rows.values() if a in r['ratio']]
    print(a,'range %.1f–%.1f, pooled %.5f'%(min(ratios),max(ratios),fmean(r['delta'][a] for r in rows.values())))
checks=summary['tables']={}
for k,n,p in [('p1',390,5),('app',11,5),('p3',154,4),('rep',9,5),('ru',12,5)]:
    bad=[]; total=0
    for j,(s,r) in enumerate(rows.items()):
        l=line(k,n+j).replace('−','-')
        nums=re.findall(r'[+-]?\d+\.\d+',l)
        targets=[format(r[b][a],f'.{p}f') for a in A for b in ['delta','L','U']]
        if [v.lstrip('+') for v in nums]!=targets or not l.startswith('| '+s+' |') or r['verdict'] not in l or f"| {R['strata'][s]['n_clusters']} |" not in l:bad.append([n+j,nums,targets])
        total+=len(nums)
    checks[k]=dict(cells=total,bad=bad)
print('tables',checks,'cells',sum(z['cells'] for z in checks.values()))
summary['sync']={'app':text['p1'][379:403]==text['app'],'ins':line('p3',159)==line('ins',1)};print('sync',summary['sync'])
anchor='on real domains the learned verifier'
ref=line('p1',397).split(anchor)[-1]
print('identical ending from',anchor,repr(ref))
labels={'pl':'Δ_placebo 1.2–2.2×','X':r'Δ_X (?:gains )?1.2–2.3×','adds':r'adds nothing over no[ -]verifier','U':r'CI upper endpoints','band':r'0.0005–0.001.{0,30}0.0088','sign':r'no smaller|не ниже','wrong_S3':r'S2/S3/S4 end 2026'}
summary['locations']={}
for k,ls in text.items():
    summary['locations'][k]={tag:[i for i,l in enumerate(ls,1) if re.search(rx,l)] for tag,rx in {**labels,'canonical':re.escape(anchor+ref)}.items()}
    print(k,summary['locations'][k])
for k,n in [('p1',395),('app',16),('p3',159),('rep',14),('ins',1),('ru',27)]:
    l=line(k,n).replace('−','-')
    for s,r in rows.items():
        ph=r['posthoc']; clause=f"{s} {ph['delta']:+.5f}"
        if s=='S1' or k in ('p1','app','ru'):clause+=f" [{ph['ci_lo']:+.5f}, {ph['ci_hi']:+.5f}]"
        assert clause in l,(k,n,clause)
summary['posthoc_verified']=True
q1=load('results/r1/q1_inventory.json')['S3']
weeks=sorted(set().union(*(q1['clients'][c]['eval']['clusters'] for c in q1['top40'])))
print('S3 Q1 ISO',len(weeks),weeks[0],weeks[-1]);summary['S3_Q1']=[len(weeks),weeks[0],weeks[-1]]
print('month fold example 2020-01, 2021-01; indices for complete months from Jan 2020',[(1%5,i%5) for i in (0,12)])
# Only prose, decision records and source code, never split data. Preserve historical quotes as hits.
def eligible(f):
    p=Path(f)
    return (p.suffix in {'.md','.tex','.rst','.txt','.py','.log'} or p.name.startswith('LICENSE') or f=='.zenodo.json' or f.startswith('review/R1-critic') and f.endswith('.json')) and not f.startswith(('data/','results/','planning/license-sources/'))
rx=re.compile(r'\bonly (?:the )?(?:aggregate(?:d)? (?:S2 )?(?:result[s]? )?JSON|(?:S2 |FRED )?aggregate[s]?\b)|\bno FRED[- ]derivative[s]? beyond (?:the )?aggregate|\bno (?:other )?FRED[- ]derivative[s]?\b|\baggregate (?:S2 )?(?:result )?JSON only\b',re.I)
def scan(f,t):
    t=re.sub('[*`_]+','',t)
    pattern=re.compile(rx.pattern.replace(' ',r'\s+').replace(r'[-\s+]','[- ]'),re.I)
    return [f+':'+str(t.count('\n',0,m.start())+1)+' '+m.group() for m in pattern.finditer(t)]
tracked=check_output(['git','ls-files','-z']).decode().split('\0')
corpus=[f for f in tracked if f and eligible(f)]
hits=[hit for f in corpus for hit in scan(f,Path(f).read_text(errors='replace'))]
def exact_phrases(t):
    t=' '.join(re.sub('[*`_]+','',t).lower().split())
    return {s:t.count(s) for s in ('only aggregate s2 result json ships','no fred derivative beyond aggregate')}
summary['git_scan']=dict(n=len(corpus),hits=hits,exact=exact_phrases(' | '.join(Path(f).read_text(errors='replace') for f in corpus)));print('git',summary['git_scan'])
for k in ('p1','p2','p3'):
    with pymupdf.open(f'paper/latex/{k}/main.pdf') as doc:
        pages=[unicodedata.normalize('NFKC',' '.join(p.get_text().split())).replace('∆','Δ') for p in doc]
    info: dict = {tag:[i for i,t in enumerate(pages,1) if re.search(rx,t)] for tag,rx in labels.items()}
    info['stale']=scan(k,' '.join(pages));summary[k+'_pdf']=info; print(k,'pdf',info)
    zpath=f'release/{k}-supplementary.zip'
    with ZipFile(zpath) as z:
        names=z.namelist(); docs=[f for f in names if eligible(f)]
        mismatches=[f for f in [*files.values(),'DATA-SOURCES.md','LICENSE-DATA','review/R1-critic-glm54-engineer2.json'] if f not in names or z.read(f)!=Path(f).read_bytes()]
        required=['data/r1/registry.json','results/r1/q1_inventory.json','results/r1/r1_result.json']+[p for s in ['S1','S2'] for i in seeds for p in (f'data/r1/cache_{s}_seed{i}_d.npz',f'results/r1/r1_choices_{s}_seed{i}.json')]
        info=dict(n=len(docs),hits=[h for f in docs for h in scan(f,z.read(f).decode(errors='replace'))],missing=sorted(set(required)-set(names)),compared_text_diffs=mismatches,readme_same=z.read('SUPPLEMENTARY-README.md')==Path('release/SUPPLEMENTARY-README.md').read_bytes())
        info['exact']=exact_phrases(' | '.join(z.read(f).decode(errors='replace') for f in docs))
        info['license_diff_lines']=[j for j,(a,b) in enumerate(zip(z.read('LICENSE-DATA').decode().splitlines(),Path('LICENSE-DATA').read_text().splitlines(),strict=True),1) if a!=b]
        summary[zpath]=info;print(zpath,info)
(out/'checks.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
assert all(not x['bad'] and x['cells']==24 for x in checks.values())
