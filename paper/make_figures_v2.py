#!/usr/bin/env python3
"""P1 figures 1-3 (D1/D2) — matplotlib rebuild per W2 visual-design spec.
All numbers from results/p1/replication.json. No clamping (assert via check_range).
Fig1: per-seed forest + mean row (mean of per-seed bootstrap bounds, labeled as such).
Fig2: per-tool mean r bars WITH numeric axis.
Fig3: verifier arms, withdrawn arm hatched+gray, estimand labeled.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figstyle import style, OI, check_range, zero_line, ci_barh, save
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
R = json.load(open(os.path.join(REPO, "results", "p1", "replication.json")))
style()

def forest(dom, dd, fname):
    seeds = sorted(dd["per_seed"])
    rows = [(sk, dd["per_seed"][sk]["V_old_real"]["r"],
             dd["per_seed"][sk]["V_old_real"]["ci95_task_bootstrap"]) for sk in seeds]
    agg = dd["aggregate"]["V_old_real"]
    rows.append(("mean", agg["mean_r"], [agg["ci_lo_mean"], agg["ci_hi_mean"]]))
    vals = [v for _, m, ci in rows for v in [m] + list(ci)]
    lo, hi = -0.65, 0.35
    check_range(vals, lo, hi, fname)
    fig, ax = plt.subplots(figsize=(6.5, 0.42 * len(rows) + 0.9))
    zero_line(ax, vertical=True)
    for i, (name, m, (cl, ch)) in enumerate(rows):
        y = len(rows) - 1 - i
        sig = not (cl <= 0 <= ch)
        bold = name == "mean"
        ci_barh(ax, y, m, cl, ch, OI["blue"], sig=sig, lw=2.2 if bold else 1.5)
        ax.text(hi + 0.02, y, f"{m:+.3f}", va="center", fontsize=8.5,
                fontweight="bold" if bold else "normal")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([n for n, _, _ in rows][::-1])
    for lbl, (_, m, _) in zip(ax.get_yticklabels(), rows[::-1]):
        if lbl.get_text() == "mean":
            lbl.set_fontweight("bold")
    ax.set_xlim(lo, hi + 0.12)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("Pearson r (V_old_real vs clipped correctness)")
    ax.set_title(f"{dom}: per-seed correlation; 'mean' row = mean of per-seed 95% task-bootstrap bounds", loc="left")
    ax.grid(axis="y", visible=False)
    save(fig, os.path.join(FIG, fname))

def per_tool(dom, dd, fname):
    tools = {}
    for sk in dd["per_seed"]:
        for t, v in dd["per_seed"][sk]["V_old_real"]["per_tool"].items():
            tools.setdefault(t, []).append(v["r"])
    means = sorted(((t, sum(v) / len(v)) for t, v in tools.items()), key=lambda x: x[1])
    vals = [m for _, m in means]
    lo = min(-0.55, min(vals) - 0.08); hi = max(0.18, max(vals) + 0.10)
    check_range(vals, lo, hi, fname)
    fig, ax = plt.subplots(figsize=(6.5, 0.34 * len(means) + 0.9))
    zero_line(ax, vertical=True)
    ys = range(len(means))
    ax.barh(list(ys), vals, height=0.6, color=OI["blue"], zorder=3)
    for y, (t, m) in zip(ys, means):
        ax.text(m + (0.012 if m >= 0 else -0.012), y, f"{m:+.3f}",
                va="center", ha="left" if m >= 0 else "right", fontsize=8.5)
    ax.set_yticks(list(ys)); ax.set_yticklabels([t for t, _ in means])
    ax.set_xlim(lo, hi)
    ax.set_xlabel("mean Pearson r across 5 seeds")
    ax.set_title(f"{dom}: per-tool mean V_old_real r (sign read from position vs zero line)", loc="left")
    ax.grid(axis="y", visible=False)
    save(fig, os.path.join(FIG, fname))

def arms(dom, dd, fname):
    arms_d = dd["aggregate"]
    names = list(arms_d.keys())
    # W3 D3: V_old_real primary interval = pooled asset-cluster CI (X1 recompute5);
    # other arms keep mean-of-bounds ranges, labeled as such in the title.
    x1 = json.load(open(os.path.join(REPO, "audits/x1_scripts/x1_recompute5_out.json")))
    pooled_key = "D1_pooled_asset_cluster" if dom == "D1" else "D2_pooled_task_cluster"
    pooled_ci = x1[pooled_key]["ci95"]
    vals = []
    for a in names:
        v = arms_d[a]
        cl, ch = (pooled_ci if a == "V_old_real" else (v["ci_lo_mean"], v["ci_hi_mean"]))
        vals += [v["mean_r"], cl, ch]
    lo, hi = -0.55, 1.05
    check_range(vals, lo, hi, fname)
    fig, ax = plt.subplots(figsize=(6.5, 0.4 * len(names) + 0.9))
    zero_line(ax, vertical=True)
    for i, a in enumerate(names):
        y = len(names) - 1 - i
        v = arms_d[a]
        m = v["mean_r"]
        cl, ch = (pooled_ci if a == "V_old_real" else (v["ci_lo_mean"], v["ci_hi_mean"]))
        withdrawn = a == "V_phys"
        col = OI["gray"] if withdrawn else OI["blue"]
        sig = not (cl <= 0 <= ch)
        ci_barh(ax, y, m, cl, ch, col, sig=sig)
        label = a + (" [WITHDRAWN]" if withdrawn else " [diagnostic]" if a == "V_phys_I" else "")
        ax.text(lo - 0.02, y, label, va="center", ha="right", fontsize=8.5,
                color=OI["gray"] if withdrawn else "black")
        ax.text(hi + 0.02, y, f"{m:+.3f}", va="center", fontsize=8.5)
    ax.set_yticks([])
    ax.set_xlim(lo - 0.30, hi + 0.12)
    ax.set_ylim(-0.6, len(names) - 0.4)
    ax.set_xlabel("Pearson r")
    ax.set_title(f"{dom}: verifier arms — mean r; V_old_real: pooled cluster 95% CI; other arms: mean of per-seed bounds", loc="left")
    ax.grid(axis="y", visible=False)
    ax.spines["left"].set_visible(False)
    save(fig, os.path.join(FIG, fname))

for dom in ["D1", "D2"]:
    dd = R["results"][dom]
    forest(dom, dd, f"fig1_{dom}_forest.png")
    per_tool(dom, dd, f"fig2_{dom}_pertools.png")
    arms(dom, dd, f"fig3_{dom}_arms.png")
print("P1 figs 1-3 done")