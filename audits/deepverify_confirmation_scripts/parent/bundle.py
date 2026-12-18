"""Byte-level gates (no R1 outcome ingestion); checks the local and public scopes separately."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output,run
from zipfile import ZipFile
from collections import Counter
import pymupdf,json,re
out=Path(__file__).resolve().parent
root=out.parents[2]
def path(f):return root/f
def data(f):return json.loads(path(f).read_bytes())
def digest(b):return sha256(b).hexdigest()
def parse(b):
 rows=[s.split(None,1) for s in b.decode().splitlines()];res={f:h for h,f in rows};assert len(res)==len(rows);return res
M=parse(path('MANIFEST').read_bytes());tracked=set(check_output(['git','ls-files'],cwd=root,text=True).splitlines());d={}
local=run(['make','verify_manifest'],cwd=root,text=True,capture_output=True)
d.update(manifest=dict(count=len(M),tracked=len(tracked&set(M)),without_git=len(set(M)-tracked),local_absent=sum(not path(p).is_file() for p in M),local_exit=local.returncode,output=local.stdout[:200],extra=sorted(tracked-set(M))))
assert local.returncode==0
led=data('results/p1/claim_ledger.json'); c=next(x for x in led['claims'] if x['id']=='C14')
spot=set(c['artifacts'])|{'results/p1/claim_ledger.json','review/R1-p1-appD-en.md'}|{f'paper/latex/p{i}/main.pdf' for i in (1,2,3)}
d['spot']={p:digest(path(p).read_bytes()) for p in sorted(spot)};assert all(h==M[p] for p,h in d['spot'].items()) and all(d['spot'][p].startswith(h) for p,h in c['artifacts'].items())
d['appD']=b''.join(path('paper/P1-draft.md').read_bytes().splitlines(True)[379:403])==path('review/R1-p1-appD-en.md').read_bytes()
assert d['appD'];d['logs']={}
for k,t in data('audits/deepverify_confirmation_scripts/c/runs.json')['runs'].items():
 b=(out.parent/'c'/(k+'.log')).read_bytes(); assert digest(b)==t['sha256']; d['logs'][k]=dict(exit=t['exit'],ok=len(re.findall(b'^OK +',b,re.M)),last=b.decode(errors='replace').splitlines()[-3:])
for i,v in enumerate(['v0.4.18','v0.4.14','v0.4.16'],1):
 f=f'release/p{i}-supplementary.zip';z=ZipFile(path(f));m=parse(z.read('MANIFEST'));assert set(m)==set(z.namelist())-{'MANIFEST'} and len(m)+1==len(z.namelist());assert all(digest(z.read(p))==h for p,h in m.items())
 assert all(m[p].startswith(h) for p,h in c['artifacts'].items())
 assert v in c['protocol_ref'] and v in led['draft_version']
 preds=json.loads(z.read('results/p1/preds_real.json')); domains=Counter(row['domain'] for seed in preds['seeds'].values() for row in seed['eval'])
 assert not domains['D1'];assert all(p in m for p in ['data/r1/registry.json','results/r1/q1_inventory.json','results/r1/r1_result.json']);assert z.read('SUPPLEMENTARY-README.md')==path('release/SUPPLEMENTARY-README.md').read_bytes()
 with pymupdf.open(path(f'paper/latex/p{i}/main.pdf')) as pdf:
  pages=[page.get_text() for page in pdf];text=' '.join(pages)
 d[f'p{i}']=dict(sha=digest(path(f).read_bytes()),internal=len(m),listed=f in M,domains=domains,s2=[n for n in m if 'S2_seed' in n],raw_twin=[p for p in m if 'data/r1/raw/' in p or 'parent_r1_xv_placebo_contrast' in p],pages=len(pages),markers=len(re.findall(r'v0\.4\.\d+',text)),banner=bool(re.search(r'v0\.4\.\d+|Version history',pages[0])),cjk_cyr=len(re.findall('[\u0400-\u052f\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]',text)))
print(json.dumps(d,indent=2,ensure_ascii=False));(out/'bundle.json').write_text(json.dumps(d,indent=2,ensure_ascii=False)+'\n')
