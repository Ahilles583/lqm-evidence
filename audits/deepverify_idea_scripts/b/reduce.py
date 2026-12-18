import json,re
from pathlib import Path
for i,q in enumerate(['RMs with similar accuracy can result in varying policy outcomes', 'limited process verification capability but inflated results on the BoN', 'this advantage erodes as the sample size scales', 'Protocol choices affect both, but their effects do not always align.', 'intervals are substantially narrower at the same nominal coverage', 'we report performance relative to oracle and random baselines', 'assessing whether predicted risk scores rank forecast origins by actual error']):
 k=[0,1,2,3,5,6,7][i]; p=Path(__file__).with_name(str(k)+'.json'); row=json.loads(p.read_text()); ls=row.pop('text',None)
 if ls is None: continue
 assert any(q in s for s in ls)
 row.update(title=ls[0],version=next(s for s in ls if s.startswith('arXiv:')),references='References' in ls,quote=q,quote_index=next(j for j,s in enumerate(ls) if q in s),screen=[j for j,s in enumerate(ls) if re.search(r'pre.?regist|placebo|inconclusive|shuffl|permuted|minimum effect',s,re.I)])
 p.write_text(json.dumps(row,ensure_ascii=False,indent=2));print(k,row['version'],row['references'],row['screen'])
