"""G0v3 pre-registered verdict analyzer. Reads results/g0v3.json, applies the
pre-registered criteria (G0v3-protocol.md) per modality per split, aggregates robustly.
GO (modality): fewshot MASE<0.8 OR joint_eq<=1.2*specialist (majority of splits/seeds).
NO-GO: joint_eq>1.5*specialist AND fewshot improvement<20%.
"""
import json, os, numpy as np, sys
from collections import defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "results", "gates", "g0v3.json")))
mods = ["timeseries", "tabular", "irregular"]
# collect per (split, modality): list over seeds of (joint_eq, fewshot, specialist_eq)
data = defaultdict(lambda: defaultdict(list))
for k, v in d["results"].items():
    if "error" in v: continue
    split = k.split("_")[0]
    for m in mods:
        data[split][m].append((v[m]["joint_eq"], v[m]["joint_eq_fewshot"], v[m]["specialist_C"]))

print("=== per-split per-modality (mean over seeds) ===")
verdicts = defaultdict(list)
for split in sorted(data):
    for m in mods:
        rows = np.array(data[split][m])
        eq, fs, sp = rows.mean(0)
        ratio = eq / sp if sp > 1e-9 else float("inf")
        fs_imp = (eq - fs) / eq if eq > 1e-9 else 0.0  # fewshot improvement over zero-shot joint
        go = (fs < 0.8) or (eq <= 1.2 * sp)
        nogo = (eq > 1.5 * sp) and (fs_imp < 0.20)
        verdict = "GO" if go else ("NO-GO" if nogo else "INCONCLUSIVE")
        verdicts[m].append(verdict)
        print(f"{split} {m:11s} eq={eq:.3f} fs={fs:.3f} sp={sp:.3f} ratio={ratio:.2f} fs_imp={fs_imp:+.2f} -> {verdict}")

print("\n=== robust verdict (majority of 3 splits) ===")
final = {}
for m in mods:
    vs = verdicts[m]
    ngo = vs.count("GO"); nno = vs.count("NO-GO")
    v = "GO" if ngo >= 2 else ("NO-GO" if nno >= 2 else "INCONCLUSIVE")
    final[m] = v
    print(f"{m:11s}: {vs} -> {v}")

# comparison vs G0v2 (artifact-fixed effect)
print("\n=== G0v2 -> G0v3 timeseries joint_eq/specialist ratio (artifact-fix effect) ===")
print("G0v2 (mean splits): ratio ~1.1-1.2 (NO-GO per modality criteria were different)")
for split in sorted(data):
    rows = np.array(data[split]["timeseries"])
    eq, fs, sp = rows.mean(0)
    print(f"G0v3 {split}: eq={eq:.3f} sp={sp:.3f} ratio={eq/sp:.2f}")

json.dump({"per_split_verdicts": {m: verdicts[m] for m in mods},
           "final": final,
           "criteria": "GO: fs<0.8 OR eq<=1.2*sp; NO-GO: eq>1.5*sp AND fs_imp<0.20"},
          open(os.path.join(REPO, "results", "gates", "g0v3_verdict.json"), "w"), indent=2)
print("\nSaved results/g0v3_verdict.json")