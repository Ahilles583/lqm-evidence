"""Read-only R1 registration audit: aggregate JSON, metadata, logs, code, paper; never eval."""
import ast
from collections import Counter
from datetime import datetime,timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
A = 'audits/r1_scripts/'
R = 'results/r1/'
P = 'protocols/R1-protocol.md'
D = A+'deviations.log'

def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT)

def get(p):
    return json.loads((ROOT/p).read_text())

def lines(p):
    return (ROOT/p).read_text().splitlines()

def digest(b):
    return sha256(b).hexdigest()

h = digest((ROOT/P).read_bytes())
print('Q0 hash', h)
assert h == digest(git('show','48a7d9b:'+P)) == '5718ffd3b431bccff8cac2776aad01bd50d50c03e74103bbbb56e7ce176bde5c'
res, inv, prov, power = map(get, (R+'r1_result.json',R+'q1_inventory.json','data/r1/provenance.json',R+'q2_power.json'))
assert all(x['protocol_sha256']==h for x in (res,inv,prov))
assert h in lines(D)[0] and h in lines('paper/P1-draft.md')[381]
manifest = {l.split(None,1)[1]:l.split()[0] for l in lines('MANIFEST') if l.strip()}
files=[P,D,R+'r1_result.json',R+'q1_inventory.json',R+'q2_power.json','data/r1/provenance.json']+[A+k for k in ('common.py','tasks.py','recheck.py','run_r1.py','run_main_all.sh','main_open.log','main_choices.log','main_progress.log','recheck.log')]
for f in files:
    assert digest((ROOT/f).read_bytes()) == manifest[f],f
print('manifest matched',len(files),files)
for k,m in prov['scripts'].items():
    print('provenance script',k,m['sha256']==digest((ROOT/m['path']).read_bytes()))
freeze = datetime.fromisoformat(git('show','-s','--format=%cI','48a7d9b').decode().strip()).astimezone(timezone.utc)
fetch=min(datetime.fromisoformat(x['fetched_at'].replace('Z','+00:00')) for x in prov['sources'])
print('freeze/earliest fetch',freeze,fetch,'gap',fetch-freeze)
assert freeze < fetch
hist=git('log','--reverse','--format=%H','--',D).decode().splitlines()
previous=b''
for rev in hist:
    cur=git('show',rev+':'+D)
    assert cur.startswith(previous),rev
    previous=cur
assert previous == (ROOT/D).read_bytes()
print('prefix history OK',len(hist))
for f in ('common.py','tasks.py','run_r1.py','recheck.py'):
    assert git('show','cc7f585:'+A+f)==(ROOT/A/f).read_bytes()
print('post-main changes',git('diff','--stat','cc7f585..db49c87','--',A).decode())
assert (res['n_boot'],res['delta_min'])==(10000,.010)
ss=['S1','S2','S3','S4']; cc=['X','placebo']; seeds=['0','1','2']
expected={(s,k) for s in ss for k in seeds}
assert set(ss)==set(res['strata'])==set(power)
open_log=lines(A+'main_open.log'); choices=lines(A+'main_choices.log'); progress=lines(A+'main_progress.log')
for log in (open_log,choices):
    assert Counter(tuple(l.split()[:2]) for l in log)==Counter(expected)
for l in open_log:
    s,k,_,_,d=l.split(maxsplit=4)
    assert 'OPEN-EVAL done' in l and ast.literal_eval(d)==res['strata'][s]['per_seed'][k]
assert Counter(l.split()[0] for l in progress if 'open rc=0' in l)==Counter(':'.join(t) for t in expected)
print('unique done matched',len(open_log),'existing',Counter(l for l in progress if 'exists' in l),'times',[sum(int(l.split()[-2]) for l in choices if l.split()[1]==k) for k in seeds])
recheck=lines(A+'recheck.log'); print('OK by stratum',Counter(l.split()[1].split(':')[0] for l in recheck if l.startswith('OK ')),recheck[-2:])
reg=get('data/r1/registry.json')
assert reg['protocol_sha256']==h
assert reg['top40']==[r['symbol'] for r in reg['ranked'][:40]]
assert set(reg['top40'])==set(inv['S1'])
print('registry upper median even cases',sum(r['n_hours']%2==0 for r in reg['ranked']),len(reg['ranked']))
print('ranks',[(i,r['symbol'],r['n_hours']) for i,r in enumerate(reg['ranked'],1) if i in (39,40,41) or r['symbol']=='TFUELUSDT'])
for k,revision in [('fetch','7ae664e'),('inventory','1a5322c')]:
    m=prov['scripts'][k]
    assert digest(git('show',revision+':'+m['path']))==m['sha256']
    assert digest((ROOT/m['path']).read_bytes())==manifest[m['path']]
    print('provenance hash matched',k,revision,'current',manifest[m['path']])
for f in ('run_r1.py','common.py'):
    print('pre-main hash',f,digest(git('show','db0fd8c:'+A+f)))
print('Q1 November all offsets', {s:sum(r['eval']['clusters'].get('2026-11',0) for r in recs) for s,recs in [('S2',inv['S2'].values()),('S4',[v for a in inv['S4'].values() for v in a.values() if isinstance(v,dict) and v.get('eligible')])]})
means={}
for s in ss:
    row=res['strata'][s]; m=2 if s=='S1' else 8
    assert set(row['per_seed'])==set(seeds)
    assert row['m_bonferroni']==m and row['role']==('primary' if m==2 else 'replication-descriptor')
    means[s]=[math.fsum(row['per_seed'][k][c] for k in seeds)/len(seeds) for c in cc]
    lo=[row['L'][c] for c in cc]; hi=[row['U'][c] for c in cc]
    verdict='PASS' if min(means[s])>=.01 and min(lo)>0 else 'INCONCLUSIVE'
    assert verdict==row['verdict']
    q=power[s]; mdes=[2.8016*q[c]['sd_cluster']/math.sqrt(q['n_eval_clusters']) for c in cc]
    for c,mu,md in zip(cc,means[s],mdes):
        assert abs(mu-row['delta'][c])<1e-16 and abs(md-q[c]['MDE_80'])<1e-16
    recs=(list(inv[s]['clients'].values()) if s=='S3' else [v for x in inv[s].values() for v in x.values() if isinstance(v,dict) and v.get('eligible')] if s=='S4' else [v for v in inv[s].values() if isinstance(v,dict) and 'eval' in v])
    clusters=set().union(*(v['eval']['clusters'] for v in recs))
    print(s,'Q1 units/cluster range/count',len(recs),min(clusters),max(clusters),len(clusters),'last',max(v.get('last','-') for v in recs),'Q2 n',q['n_eval_clusters'],'main n',row['n_clusters'],'Q2 MDE',mdes, 'Q2 passes',max(mdes)<=.01)
    print('main',s,m,5/m,100-5/m,means[s],lo,hi,verdict,'both U > .01',min(hi)>.01)
    for paper,n in [('paper/P1-draft.md',5),('paper/P3-icbinb-en.md',4)]:
        line=next(l for l in lines(paper) if l.startswith('| '+s+' |') and verdict in l)
        nums=re.findall(r'[+−-]?0\.\d+',line)
        expected_nums=[f'{v:.{n}f}' for j in range(2) for v in (means[s][j],lo[j],hi[j])]
        print(paper,s,'table match',[v.replace('−','-').lstrip('+') for v in nums]==expected_nums,nums)
for j,c in enumerate(cc):
    v=math.fsum(means[s][j] for s in ss)/len(ss)
    assert abs(v-res['pooled_delta_descriptive'][c])<1e-16
    print('pooled',c,v)
