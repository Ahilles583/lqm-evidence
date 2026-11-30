"""Read-only inventory; no model fit, no new evaluation."""
import json
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[3]
def load(name):
    return json.loads((root / name).read_bytes())

g = load('results/gates/g8_preds.json')
c = g['costs']
for s, splits in g['seeds'].items():
    for k, rows in splits.items():
        assert all(set(r['corr']) == set(c) == set(r['preds']) for r in rows)
        print(s, k, dict(Counter(r['fam'] for r in rows)))
print('buy-all', sum(c.values()), 'screen+ridge', c['core_icl']+c['ridge'])
p = load('audits/w3_scripts/method/w3_d4_costmatched.json')['aggregate']
print('lambda 0.05:', next(r for r in p if r['lam']==0.05))
