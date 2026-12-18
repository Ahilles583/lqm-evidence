"""Version, text-layer, historical log and C14 cross-check; no producer imports."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json,re,zipfile,unicodedata as ud,statistics
import pymupdf
C=Path(__file__).resolve().parent; R=C.parents[2]
def get(p):return json.loads((R/p).read_bytes())
def hashbytes(b):return sha256(b).hexdigest()
def scripts(t):
    counts=Counter()
    for ch,n in Counter(t).items():
        name=ud.name(ch,'')
        if 'CYRILLIC' in name:counts['Cyr']+=n
        if any(w in name for w in ('CJK','IDEOGRAPH','KATAKANA','HIRAGANA','HANGUL','BOPOMOFO')) or 0x3000<=ord(ch)<=0x303f:counts['CJK']+=n
    return {k:counts[k] for k in ('Cyr','CJK')}
banner=re.compile(r'v\s*0\s*\.\s*4\s*\.\s*\d+|version\s*history|source of record|target:\s*TMLR|draft\s+v|English condensed version|ICBINB-format English|deleg[_ ]|critic-review wave|2026-12-18',re.I)
ledger=get('results/p1/claim_ledger.json'); [c14]=[x for x in ledger['claims'] if x['id']=='C14']
report={'papers':{}}; versions=[]
for i,fn in enumerate(['P1-draft.md','P2-draft-en.md','P3-icbinb-en.md'],1):
    key='p'+str(i); draft=R/'paper'/fn; header=draft.read_text().splitlines()[2];v=max(re.findall(r'v0\.4\.\d+',header),key=lambda v:int(v.split('.')[-1]));versions.append(f'P{i} {v}')
    d=R/'paper/latex'/key; tex=(d/'main.tex').read_text()
    with pymupdf.open(d/'main.pdf') as pdf:
        pages=[ud.normalize('NFKC',p.get_text()) for p in pdf];text='\n'.join(pages)
        rec=dict(version=v,header_context=header[max(0,header.index(v)-22):header.index(v)+70],ledger_version=f'P{i} {v}' in ledger['draft_version'],publication=f'{fn} {v}' in ledger['publication_formats'],protocol_ref=f'P{i} {v}' in c14['protocol_ref'],pages=len(pages),min_chars=min(len(t.strip()) for t in pages),first_page=pages[0][:135],pdf_scripts=scripts(text),md_scripts=scripts(draft.read_text()),tex_scripts=scripts(tex),banner_pdf={n:banner.findall(' '.join(t.split())) for n,t in enumerate(pages,1) if banner.search(' '.join(t.split()))},banner_tex=banner.findall(tex),R1_pages=[n for n,t in enumerate(pages,1) if re.search(r'\bR1\b',t)])
        print(key,rec);report['papers'][key]=rec
    with zipfile.ZipFile(R/f'release/{key}-supplementary.zip') as z:
        checks={}
        for n in z.namelist():
            if not n.endswith('.pdf'):continue
            with pymupdf.open(stream=z.read(n),filetype='pdf') as a,pymupdf.open(R/n) as b:
                checks[n]=len(a)==len(b) and all(pa.get_pixmap(dpi=144).samples==pb.get_pixmap(dpi=144).samples for pa,pb in zip(a,b))
        print('archive PDF pixels',len(checks),all(checks.values()));rec['archive_pixels_vs_repo']=checks
p1=(R/'paper/P1-draft.md').read_bytes().splitlines(keepends=True);section=b''.join(p1[379:403]);app=(R/'review/R1-p1-appD-en.md').read_bytes()
report['appD']=dict(equal=app==section,bytes=len(app),section_bytes=len(section),sha256=hashbytes(app),p1sha=hashbytes(section),lines=len(app.splitlines()),scripts=scripts(app.decode()))
log=(R/'audits/r1_scripts/recheck.log').read_text().splitlines();ok=[l.split()[1] for l in log if l.startswith('OK ')]
want=['protocol-sha'];strata=[f'S{i}' for i in range(1,5)]
for s in strata:
    want.extend(f'{s}:s{i}:{k}' for i in range(3) for k in ['spend','n-choices','delta-X','delta-placebo'])
    want.extend(f'{s}:{k}' for k in ['agg-delta-X','agg-delta-placebo','L-X','U-X','L-placebo','U-placebo','verdict'])
report['historical']=dict(ok=len(ok),unique=len(set(ok)),counts=Counter(x.split(':')[0] for x in ok),exact=Counter(ok)==Counter(want),rest=[x for x in log if not x.startswith('OK ')])
res=get('results/r1/r1_result.json');ph=get('audits/parent_r1_placebo_minus_x.json');src=hashbytes((R/'protocols/R1-protocol.md').read_bytes())
report['protocol']={'computed':src,'result':res['protocol_sha256'],'provenance':get('data/r1/provenance.json')['protocol_sha256'],'manifest':get('audits/deepverify_confirmation_scripts/c/hashes.json')['protocols/R1-protocol.md']['expected']}
report['C14']=dict(artifacts={n:hashbytes((R/n).read_bytes()).startswith(h) for n,h in c14['artifacts'].items()},same_as_rebuilt=get('audits/deepverify_confirmation_scripts/c/runs.json')['ledger']['C14']==[c14],version_exact=' / '.join(versions)==ledger['draft_version'],strata={})
for s in strata:
    t=res['strata'][s];deltas=[get(f'results/r1/r1_choices_{s}_seed{seed}.json')['delta'] for seed in range(3)]
    delta={a:statistics.mean(d[a] for d in deltas) for a in ('X','placebo')};ci=ph['strata'][s]['seed_mean']
    verdict='PASS' if all(v>=.010 and t['L'][a]>0 for a,v in delta.items()) else 'INCONCLUSIVE'
    report['C14']['strata'][s]=dict(delta=delta,max_err=max(abs(delta[a]-t['delta'][a]) for a in delta),value_match=f"{s} {delta['X']:+.5f}" in c14['value'],ratio=.010/delta['X'] if delta['X']>0 else None,Lpl=t['L']['placebo'],posthoc_contains_zero=ci['ci_lo']<0<ci['ci_hi'],verdict=verdict,match=t['verdict']==verdict)
print({k:v for k,v in report.items() if k!='papers'});(C/'papers.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
