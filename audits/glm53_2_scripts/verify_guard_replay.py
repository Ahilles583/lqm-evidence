#!/usr/bin/env python3
"""G53-2 §3b: verify v2 guard against the git-committed v0.3 replication.json
(the reference the FIRST v2 run actually compared against).
We recompute guard-1 (legacy V_phys seed0 r) from preds_real.json with OUR OWN code
and compare to git-HEAD replication.json values, and verify the v2 numbers were
reproduced vs that same HEAD reference."""
import json
import numpy as np

R = "/Users/sergeiklishin/lqm-evidence"
head = json.load(open(R + "/audits/glm53_2_scripts/replication_git_HEAD_v03.json"))
cur = json.load(open(R + "/results/p1/replication.json"))

def v_phys(rec, tool):
    m = rec["meta"]; a, b = m["a"], m["b"]
    pred_std = np.array(rec["preds"][tool])
    prey_pred = np.maximum(pred_std * rec["ys"] + rec["ym"], 1e-6)
    K = len(rec["sy"])
    pred_true = np.maximum(np.array(m["pred_true"])[K:], 1e-6)
    H = b * prey_pred - np.log(prey_pred) + a * pred_true - np.log(pred_true)
    H0 = m["H_support_mean"]
    prey_s = np.maximum(np.array(m["prey_true"])[:K], 1e-6)
    pred_s = np.maximum(np.array(m["pred_true"])[:K], 1e-6)
    H_s = b * prey_s - np.log(prey_s) + a * pred_s - np.log(pred_s)
    return float(-np.mean(np.abs(H - H0)) / (np.std(H_s) + 1e-6))

d = json.load(open(R + "/results/p1/preds_real.json"))
ev0 = [r for r in d["seeds"]["seed0"]["eval"] if r["domain"] == "D2"]
S, C = [], []
for rec in ev0:
    for tool in sorted(rec["preds"]):
        S.append(v_phys(rec, tool)); C.append(rec["corr"][tool])
r = float(np.corrcoef(np.array(S), np.array(C))[0, 1])
ref = head["results"]["D2"]["per_seed"]["seed0"]["V_phys"]["r"]
print(f"[guard-1 replay] my V_phys seed0 r = {r:+.6f}; git-HEAD shipped = {ref:+.6f}; |delta| = {abs(r-ref):.1e}")

# legacy arms full sweep: compare HEAD vs current replication.json for all legacy arms
max_d = 0.0
for dom in ("D1", "D2"):
    for s in head["results"][dom]["per_seed"]:
        for arm in head["results"][dom]["per_seed"][s]:
            old = head["results"][dom]["per_seed"][s][arm]["r"]
            new = cur["results"][dom]["per_seed"][s][arm]["r"]
            max_d = max(max_d, abs(old - new))
print(f"[guard-2 replay] max|current - gitHEAD| over all legacy arms = {max_d:.1e}")
print(f"[verdict] HEAD final = {head['final']!r}; current final = {cur['final']!r}")
