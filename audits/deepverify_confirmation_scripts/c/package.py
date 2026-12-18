"""Offline check of tracked bytes versus manifest and in-memory supplement contents."""
from pathlib import Path
from collections import Counter
import json, re, hashlib, io, subprocess, zipfile
import numpy as np
C=Path(__file__).resolve().parent
R=C.parents[2]
def git(*args): return subprocess.check_output(['git','--no-optional-locks',*args],cwd=R)
tracked={x.decode() for x in git('ls-tree','-rz','--name-only','HEAD').split(b'\0') if x}
def digest(data):return hashlib.sha256(data).hexdigest()
def filehash(p):
    with p.open('rb') as h: return hashlib.file_digest(h,'sha256').hexdigest()
def parse(data):
    entries={}
    for i,line in enumerate(data.decode().splitlines(),1):
        h,p=line.split('  ',1);assert re.fullmatch('[a-f0-9]{64}',h) and p not in entries
        entries[p]={'line':i,'expected':h}
    return entries
def dump(name,data): (C/name).write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
def compare(m,actual) -> dict:
    bad=[n for n in m if n in actual and m[n]['expected']!=actual[n]]
    return dict(entries=len(m),matched=len(actual.keys() & m.keys())-len(bad),mismatch=bad,missing=len(m.keys()-actual.keys()),unlisted=sorted(actual.keys()-m.keys()))
m=parse((R/'MANIFEST').read_bytes()); actual={n:filehash(R/n) for n in sorted(tracked)}
root=compare(m,actual)
root['missing_groups']=Counter('/'.join(n.split('/')[:4]) if n.startswith('data/r1/raw/') else ('uci321_hourly' if 'uci321_hourly' in n else n) for n in m.keys()-tracked)
root['missing_ignored']=len(subprocess.check_output(['git','--no-optional-locks','check-ignore','-z','--stdin'],cwd=R,input=b''.join(n.encode()+b'\0' for n in m.keys()-tracked)).split(b'\0'))-1
old='parent_r1_xv_placebo_contrast';root['twin']=[n for n in tracked|m.keys() if old in n]
print('ROOT',root)
dump('hashes.json',{n:{**m.get(n,{}),'actual':actual.get(n)} for n in sorted(m.keys()|tracked)})
ledger='results/p1/claim_ledger.json';preds='results/p1/preds_real.json'
raw_hashes={v['expected'] for n,v in m.items() if '/raw/fred/' in n or re.search(r'/cache_S2_(dev|eval|train)|/tasks_S2',n)}
raw_name=re.compile(r'(^|/)(raw/|fred/|fred_md/|tasks_S2|cache_S2_(train|dev|eval)|(?:VIXCLS|DGS10|DTWEXBGS|DCOILWTICO)(?:\.|/))|\.csv(?:\.gz)?$',re.I)
raw_header=re.compile(rb'(?mi)^(?:observation_date|date),"?(?:VIXCLS|DGS10|DTWEXBGS|DCOILWTICO)')
packages={}
for k in ('p1','p2','p3'):
    zp='release/'+k+'-supplementary.zip'; summary:dict=dict(path=zp,bytes=(R/zp).stat().st_size,sha256=filehash(R/zp),tracked=zp in tracked,root_manifest=zp in m)
    with zipfile.ZipFile(R/zp) as z:
        names=z.namelist(); internal=parse(z.read('MANIFEST')); local={}; hits=[]; children=[];twins=[]
        def scan(n,b):
            if raw_name.search(n) or digest(b) in raw_hashes or raw_header.search(b):hits.append(n)
            if old in n:twins.append(n)
            if n.endswith(('.zip','.npz')):
                with zipfile.ZipFile(io.BytesIO(b)) as sub:
                    for f in sub.infolist():
                        label=n+'!'+f.filename;children.append(label);scan(label,sub.read(f))
        for info in z.infolist():
            n=info.filename; b=z.read(info);scan(n,b)
            if n!='MANIFEST':local[n]=digest(b)
        summary.update(files=len(names),duplicates=[n for n,num in Counter(names).items() if num>1],internal=compare(internal,local),nested_scanned=len(children),raw_hits=hits,twin=twins,fred_in_names=[n for n in names if 'fred' in n.lower()],raw_block_hashes=len(raw_hashes),vs_root=[n for n in local if n not in actual or actual[n]!=local[n]])
        summary['R1_data']=[n for n in names if n.startswith('data/r1/')]
        summary['s2']={}
        for seed in range(3):
            fn=f'data/r1/cache_S2_seed{seed}_d.npz'; ch=f'results/r1/r1_choices_S2_seed{seed}.json'
            rec=json.loads(z.read(ch)); sizes={a:len(v) for a,v in rec['choices'].items()}
            with np.load(io.BytesIO(z.read(fn)),allow_pickle=False) as d:
                dims={n:list(d[n].shape) for n in d.files}
                summary['s2'][seed]=dict(choices=sizes,task_ids=len(rec['eval_task_ids']),shapes=dims,cluster_count=len(np.unique(d['clusters'])),finite=bool(np.isfinite(d['d_X']).all() and np.isfinite(d['d_placebo']).all()),aligned=all(v==[len(rec['eval_task_ids'])] for v in dims.values()) and set(sizes.values())=={len(rec['eval_task_ids'])},same_as_tracked=local[fn]==actual[fn] and local[ch]==actual[ch],seed=rec['seed'],stratum=rec['stratum'])
        pp=json.loads(z.read(preds)); domains={s:{split:Counter(x['domain'] for x in rows) for split,rows in blob.items()} for s,blob in pp['seeds'].items()}
        ll=json.loads(z.read(ledger)); c14=next(x for x in ll['claims'] if x['id']=='C14')
        summary.update(domains=domains,D1_eval=sum(o['eval']['D1'] for o in domains.values()),preds_same=actual[preds]==local[preds],ledger_same=actual[ledger]==local[ledger],version=ll['draft_version'],C14_wrong_or_missing=[n for n,h in c14['artifacts'].items() if not local.get(n,'').startswith(h)],license_data='LICENSE-DATA' in names,data_sources='DATA-SOURCES.md' in names)
        summary['readme_statement']={i:line for i,line in enumerate(z.read('SUPPLEMENTARY-README.md').decode().splitlines(),1) if 'every reported' in line}
    packages[k]=summary
    print(k,{n:v for n,v in summary.items() if n not in ['R1_data','domains','fred_in_names','s2','readme_statement','vs_root']},summary['domains']['seed0'],summary['s2'][0],summary['vs_root'][:10])
    dump('package.json',dict(root=root,archives=packages))
