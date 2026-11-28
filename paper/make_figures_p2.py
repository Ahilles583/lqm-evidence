#!/usr/bin/env python3
"""P2 figures F1-F3 — new, per W2 visual-design plan. Numbers only from shipped JSON.
F1: g0v3 held-out arm rel-MSE by split x modality (naive=1 reference).
F2: p2_tabular joint_eq ratio_to_ridge (diagnostic oracle denominator), log2 diverging.
F3: p2a LODO per-dataset rel-MSE (joint_eq vs specialist vs ridge), per-seed dots + mean.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figstyle import style, OI, check_range, zero_line, save
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figures")
G = json.load(open(os.path.join(REPO, "results", "gates", "g0v3.json")))
T = json.load(open(os.path.join(REPO, "results", "p2", "p2_tabular.json")))
A = json.load(open(os.path.join(REPO, "results", "p2a", "p2a_results.json")))
style()

# ---- F1: g0v3 arms by split/modality ----
splits = ["split0", "split1", "split2"]
mods = ["timeseries", "irregular", "tabular"]
arms = ["specialist_C", "joint_eq", "joint_big", "joint_eq_fewshot"]
arm_col = {"specialist_C": OI["gray"], "joint_eq": OI["blue"],
           "joint_big": OI["sky"], "joint_eq_fewshot": OI["orange"]}
arm_mk = {"specialist_C": "o", "joint_eq": "s", "joint_big": "^", "joint_eq_fewshot": "D"}
fig, axes = plt.subplots(1, 3, figsize=(6.5, 3.1), sharey=True)
for ax, mod in zip(axes, mods):
    for j, arm in enumerate(arms):
        ys = []
        for sp in splits:
            keys = [k for k in G["results"] if k.startswith(sp)]
            vals = [G["results"][k][mod][arm] for k in keys]
            ys.append(float(np.mean(vals)))
        ax.plot(range(3), ys, color=arm_col[arm], marker=arm_mk[arm], ms=5, lw=1.3,
                label=arm if mod == "timeseries" else None, zorder=3)
    ax.axhline(1.0, color=OI["vermillion"], lw=0.9, ls=(0, (4, 3)), zorder=2)
    ax.set_xticks(range(3)); ax.set_xticklabels(["split0\n(SW out)", "split1\n(NL out)", "split2\n(AR out)"], fontsize=7.5)
    ax.set_title(mod, loc="left")
    ax.set_yscale("log")
axes[0].set_ylabel("rel-MSE (log; naive = 1)")
axes[0].text(-0.42, 1.7, "naive=1", fontsize=7, color=OI["vermillion"], ha="left", va="bottom")
# W3 visual: legend BELOW panels — inside-panel legend overlapped split1 peak lines
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, frameon=False, fontsize=7.5, loc="lower center",
           ncol=4, bbox_to_anchor=(0.5, -0.02))
fig.suptitle("G0v3: held-out family rel-MSE, mean over 3 seeds (in-sample specialist ceiling shown)", fontsize=9, x=0.02, ha="left")
fig.tight_layout(rect=[0, 0.08, 1, 0.94])
save(fig, os.path.join(FIG, "p2_f1_g0v3_arms.png"))

# ---- F2: ratio_to_ridge log2 diverging bars ----
cfgs = list(T["per_config"].keys())
ratios = [T["per_config"][c]["arms"]["joint_eq"]["ratio_to_ridge"] for c in cfgs]
check_range(ratios, 0.01, 1000, "p2_f2")
labels = [c.replace("_AR-NL-SW", "").replace("_AR-SW-NL", "").replace("_NL-SW-AR", "") for c in cfgs]
fig, ax = plt.subplots(figsize=(6.5, 3.0))
ys = np.arange(len(cfgs))[::-1]
l2 = np.log2(ratios)
ax.barh(ys, l2, height=0.6, color=OI["blue"], zorder=3)
ax.axvline(0, color="#444444", lw=0.9, ls=(0, (4, 3)), zorder=2)
for y, r, c in zip(ys, ratios, cfgs):
    ho = T["per_config"][c]["held_out"]
    ax.text(l2[list(ys).index(y)] + 0.08, y, f"{r:.1f}x ({ho})", va="center", fontsize=7.5)
ax.set_yticks(ys); ax.set_yticklabels(labels, fontsize=7.5)
ax.set_xlabel("log2(joint_eq / ridge-oracle MSE)  —  0 = parity")
ax.set_title("Tabular: joint_eq vs diagnostic ridge-oracle (denominator fitted on eval targets; NOT an honest baseline)", loc="left", fontsize=8.5)
ax.grid(axis="y", visible=False)
save(fig, os.path.join(FIG, "p2_f2_ratio_to_ridge.png"))

# ---- F3: P2-A LODO per-dataset ----
dss = ["boston", "auto_price", "strikes", "tecator"]
arms3 = [("specialist_C", OI["gray"], "o"), ("ridge", OI["green"], "^"), ("joint_eq", OI["blue"], "s")]
fig, ax = plt.subplots(figsize=(6.5, 2.8))
for i, ds in enumerate(dss):
    for j, (arm, col, mk) in enumerate(arms3):
        keys = [k for k in A["results"] if k.startswith(ds + "_s")]
        vals = [A["results"][k][arm]["relmse"] for k in keys]
        xx = i + (j - 1) * 0.22
        ax.plot([xx] * len(vals), vals, "o", ms=3, color=col, alpha=0.45, zorder=3)
        ax.plot(xx, float(np.mean(vals)), mk, ms=7, color=col, zorder=4,
                label=arm if i == 0 else None)
ax.axhline(1.0, color=OI["vermillion"], lw=0.9, ls=(0, (4, 3)), zorder=2)
ax.text(3.42, 1.05, "naive=1", fontsize=7, color=OI["vermillion"])
ax.set_yscale("log")
ax.set_xticks(range(4)); ax.set_xticklabels(dss)
ax.set_ylabel("rel-MSE (log)")
ax.set_title("P2-A OpenML LODO: per-seed dots + mean over 3 seeds; joint_eq loses 4/4 to specialist and ridge", loc="left", fontsize=8.5)
ax.legend(frameon=False, fontsize=7.5, loc="upper right")
ax.grid(axis="x", visible=False)
save(fig, os.path.join(FIG, "p2_f3_lodo.png"))
print("P2 figs done")