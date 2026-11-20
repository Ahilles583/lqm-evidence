"""Read-only independent checks on saved actions' outcomes and protocol constants."""
import ast
import json
from pathlib import Path
import numpy as np
root = Path(__file__).resolve().parents[3]
r = root / 'results/expansion'
def data(name):
    return json.loads((r / (name+'.json')).read_text())
def const(file, name):
    return next(ast.literal_eval(n.value) for n in ast.parse((root/'src'/file).read_text()).body if isinstance(n, ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
c = const('b2_tools.py','COSTS'); overhead = const('m4_cascade_run.py','SCORING_OVERHEAD')
print('total costs', {t:round(c['core_icl']+v+overhead,2) for t,v in c.items() if t!='core_icl'})
s = data('m4_results'); a,b,p = [np.concatenate([v['_test_corr_'+k] for v in s.values()]) for k in ['v','vf','probe']]; print('V-VF, V-probe, VF-probe',[(x-y).mean() for x,y in [(a,b),(a,p),(b,p)]])
d=data('m1v2_results'); print('panels',[(ds,len(v['seeds']),set((z['n_windows'],z['excluded_w'],z['changed_frac_verifier_vs_fixed']) for z in v['seeds'].values())) for ds,v in d.items()]);print('placebo native winsor ratios', [round(np.mean([z['winsorized_mse_ratio']['placebo_verifier'] for z in v['seeds'].values()]),3) for v in d.values()])
