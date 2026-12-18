"""Locate the one changed JSON in the make run; no eval caches used."""
from pathlib import Path
import hashlib, json, tempfile, shutil, difflib, subprocess, sys
C=Path(__file__).resolve().parent;R=C.parents[2]
run=json.loads((C/'runs.json').read_bytes());ledger='results/p1/claim_ledger.json'
files=subprocess.check_output(['git','--no-optional-locks','ls-tree','-rz','--name-only',run['commit']],cwd=R).decode().split('\0')[:-1]
with tempfile.TemporaryDirectory(dir=C,prefix='ledger-') as tmp:
    d=Path(tmp);root=d/'tree'
    for name in files:
        a=R/name;b=root/name;assert not a.is_symlink()
        b.parent.mkdir(exist_ok=True,parents=True);shutil.copy(a,b);assert b.stat().st_nlink==1 and not a.samefile(b)
    p=root/ledger;before=p.read_bytes()
    env={k:str(d) if k in ('TMPDIR','HOME','MPLCONFIGDIR','XDG_CACHE_HOME','GIT_CEILING_DIRECTORIES') else v for k,v in run['env'].items()}
    r=subprocess.run(['make','p1_ledger','PY='+sys.executable],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=600)
    after=p.read_bytes();h=hashlib.sha256(after).hexdigest()
    diff='\n'.join(difflib.unified_diff(before.decode().splitlines(),after.decode().splitlines(),lineterm='',n=1))
    result=dict(exit=r.returncode,output=r.stdout.decode(),sha256=h,same_as_full_run=h==run['changed'][ledger]['after'],diff=diff)
result['deleted']=not d.exists();(C/'ledger_diff.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result['exit'],result['same_as_full_run'],h,diff[:2800],result['deleted'])
