import json
from pathlib import Path
s=json.loads((Path(__file__).resolve().parents[3]/'results/r1/r1_result.json').read_text())
assert s['delta_min']==0.010
for k,t in s['strata'].items():
 assert t['m_bonferroni']==(2 if k=='S1' else 8)
 ok=True
 for a in ['X','placebo']:
  d=sum(t['per_seed'][str(i)][a] for i in range(3))/3
  assert abs(d-t['delta'][a])<1e-12
  lo,hi=t['L'][a],t['U'][a]
  ok=ok and d>=0.010 and lo>0
  print(k,a,round(d,5),lo>0,hi>0.010)
 verdict='PASS' if ok else 'INCONCLUSIVE'
 print(k,verdict);assert verdict==t['verdict']
