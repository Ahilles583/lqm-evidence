"""Post-hoc read-only contrast check from seed-arm summaries, not raw predictions."""
import json
from pathlib import Path
from statistics import mean
from math import isclose

root = Path(__file__).resolve().parents[3]
p = json.loads((root / 'results/p3/p3_results.json').read_text())
for group, agg in p['aggregate'].items():
    seeds = [s[group] for s in p['per_seed'].values()]
    d = mean(s['arms']['0.1']['corr'] - s['arms']['0.0']['corr'] for s in seeds)
    assert isclose(d, agg['deltas']['wv=0.1']['mean_delta'], abs_tol=1e-7)
    print(group, f'{d:+.7f}')
