"""Run with the specified prototype venv, -B. Only the temporary tracked copy is writable by make."""
import hashlib, json, os, re, shutil, subprocess as sp, sys, tempfile, time, signal
from pathlib import Path
from datetime import datetime
from collections import Counter
import pymupdf
C=Path(__file__).resolve().parent
R=C.parents[2]
commit='7982c8c9afafc8a11c0de08ebead1c9cf6f33d97'
def git(*args): return sp.check_output(['git','--no-optional-locks',*args],cwd=R)
assert git('rev-parse','HEAD').decode().strip()==commit and not git('diff','--name-only','HEAD')
files=[p.decode() for p in git('ls-tree','-rz','--name-only',commit).split(b'\0') if p]
assert not any((R/f).is_symlink() for f in files)
def sha(p):
    with p.open('rb') as h: return hashlib.file_digest(h,'sha256').hexdigest()
def render(p):
    with pymupdf.open(p) as pdf: return [hashlib.sha256(pg.get_pixmap(dpi=144).samples).hexdigest() for pg in pdf]
summary=dict(commit=commit,version=sys.version,started=datetime.now().astimezone().isoformat(),tracked=len(files),runs={})
def save(): (C/'runs.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
def invoke(target,tag=None):
    key=tag or target
    argv=['make',target,'PY='+sys.executable]
    start=time.monotonic()
    with (C/(key+'.log')).open('wb') as log:
        proc=sp.Popen(argv,cwd=root,env=env,stdout=log,stderr=sp.STDOUT,start_new_session=True)
        try: rc=proc.wait(timeout=3600)
        except sp.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL); proc.wait(); rc='timeout'
    text=(C/(key+'.log')).read_text(errors='replace')
    record=dict(argv=argv,exit=rc,seconds=round(time.monotonic()-start,3),lines=len(text.splitlines()),ok_lines=len(re.findall('^OK\\s+',text,re.M)),failed_lines=len(re.findall(': FAILED',text)),sha256=sha(C/(key+'.log')))
    summary['runs'][key]=record; save(); print(key,record,flush=True)
with tempfile.TemporaryDirectory(dir=C,prefix='tracked-') as tmp:
    base=Path(tmp); root=base/'tree'; home=base/'home'; home.mkdir()
    env=dict(PATH=str(Path(sys.executable).parent)+':/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin',HOME=str(home),TMPDIR=str(home),XDG_CACHE_HOME=str(home),MPLCONFIGDIR=str(home/'mpl'),MPLBACKEND='Agg',PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',LANG='en_US.UTF-8',GIT_CEILING_DIRECTORIES=str(base))
    summary.update(temp=base.name,env=env)
    before={}
    for f in files:
        a,b=R/f,root/f
        b.parent.mkdir(exist_ok=True,parents=True); shutil.copyfile(a,b); shutil.copymode(a,b)
        assert b.stat().st_nlink==1 and not a.samefile(b) and sha(a)==sha(b)
        before[f]=sha(b)
    summary.update(single_link_equal_bytes=len(before),raw_dir=(root/'data/r1/raw').exists());save()
    assert not summary['raw_dir']
    invoke('verify_manifest','verify_before')
    invoke('reproduce')
    # Keep exact tracked bytes. Deny reading any R1 task bundle or eval input for the full gate.
    protected={p:p.stat().st_mode & 0o777 for pat in ('tasks_*.json.gz','*_eval_*') for p in (root/'data/r1').glob(pat)}
    summary['r1_recheck_mode000']=[str(p.relative_to(root)) for p in sorted(protected)]
    try:
        for p in protected: p.chmod(0); assert not os.access(p,os.R_OK)
        invoke('r1_recheck')
    finally:
        for p,mode in protected.items(): p.chmod(mode)
    invoke('r1_posthoc_check');invoke('verify_manifest')
    after={str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file()}
    changed={f:dict(before=before.get(f),after=after.get(f)) for f in sorted(before.keys()|after.keys()) if before.get(f)!=after.get(f)}
    for f,rec in changed.items():
        if f.endswith('.pdf') and rec['before'] and rec['after']:rec['pixels_equal_144dpi']=render(R/f)==render(root/f)
        if f.endswith('.json') and rec['before'] and rec['after']:rec['json_equal']=json.loads((R/f).read_bytes())==json.loads((root/f).read_bytes())
    led='results/p1/claim_ledger.json'; ledger=json.loads((root/led).read_bytes())
    summary.update(changed=changed,changed_types=Counter(Path(f).suffix for f in changed),ledger=dict(sha256=after[led],unchanged=before[led]==after[led],claims=len(ledger['claims']),all_artifacts_present=ledger['all_artifacts_present'],C14=[x for x in ledger['claims'] if x['id']=='C14']))
    save()
summary.update(temp_deleted=not base.exists(),tracked_diff=git('diff','--name-only','HEAD').decode());save();print(summary['changed_types'],summary['temp_deleted'])
