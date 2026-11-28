#!/usr/bin/env python3
"""P1 wave-X figures 4-7 — matplotlib rebuild per W2 spec. No clamping.
Fig4: X7 forest (pooled clip CI + unclip + V_learn), honest axis to 0.85.
Fig5: metric sensitivity bars, axis to 0.85.
Fig6: X8 scale sweep slope chart (log10 scale x-axis), Holm markers from x7.
Fig7: X2 ts RevIN + lr sweep, log y-axis, full values (no 70/140 caps).
"""
import json, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figstyle import style, OI, check_range, zero_line, ci_barh, save
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figures")
X7 = json.load(open(os.path.join(REPO, "results", "x7", "x7_results.json")))
X8 = json.load(open(os.path.join(REPO, "results", "x8", "x8_results.json")))
X2 = json.load(open(os.path.join(REPO, "results", "x2_ts", "x2_ts_sensitivity.json")))
DS = list(X7["datasets"].keys())
style()

# ---- Fig4: X7 forest ----
vals = []
for ds in DS:
    d = X7["datasets"][ds]
    vals += [d["r_clip_pooled_across_seeds"], *d["ci_clip_pooled_across_seeds"],
             d["r_unclip_mean"], d["r_V_learn_mean"]]
lo, hi = -0.35, 0.90
check_range(vals, lo, hi, "fig4")
fig, ax = plt.subplots(figsize=(6.5, 0.62 * len(DS) + 1.0))
zero_line(ax, vertical=True)
for i, ds in enumerate(DS):
    d = X7["datasets"][ds]
    y = len(DS) - 1 - i
    r = d["r_clip_pooled_across_seeds"]; cl, ch = d["ci_clip_pooled_across_seeds"]
    sig = d["holm_significant_inversion"]
    ci_barh(ax, y + 0.14, r, cl, ch, OI["blue"], sig=(cl > 0 or ch < 0))
    ax.plot(d["r_unclip_mean"], y - 0.06, "s", ms=5, color=OI["orange"], zorder=4)
    ax.plot(d["r_V_learn_mean"], y - 0.26, "^", ms=5.5, color=OI["pink"], zorder=4)
    star = " *" if sig else ""
    ax.text(hi + 0.015, y + 0.14, f"{r:+.3f}{star}", va="center", fontsize=8.5)
    ax.text(d["r_unclip_mean"] + 0.015, y - 0.06, f"{d['r_unclip_mean']:+.3f}", va="center", fontsize=7.5, color=OI["orange"])
    ax.text(d["r_V_learn_mean"] + 0.015, y - 0.26, f"{d['r_V_learn_mean']:+.3f}", va="center", fontsize=7.5, color=OI["pink"])
ax.set_yticks(range(len(DS))); ax.set_yticklabels(DS[::-1])
ax.set_xlim(lo, hi + 0.13); ax.set_ylim(-1.05, len(DS) - 0.3)
ax.set_xlabel("Pearson r (pooled across 5 seeds)")
ax.set_title("X7 external replication: clipped (CI), unclipped (square), V_learn (triangle)", loc="left")
ax.grid(axis="y", visible=False)
from matplotlib.lines import Line2D
ax.legend(handles=[
    Line2D([], [], color=OI["blue"], marker="o", ls="-", label="r_clip + 95% CI"),
    Line2D([], [], color=OI["orange"], marker="s", ls="", label="r_unclip (mean)"),
    Line2D([], [], color=OI["pink"], marker="^", ls="", label="V_learn (mean)"),
], loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False)
ax.text(lo, -0.85, "* Holm-significant inversion (one-sided r<0); open marker = CI includes 0", fontsize=7.5, color="#555555")
save(fig, os.path.join(FIG, "fig4_X7_forest.png"))

# ---- Fig5: metric sensitivity ----
vals = [X8["datasets"][ds]["1.0"][k] for ds in DS for k in ("r_clip", "r_unclip", "r_nonfloored")
        if X8["datasets"][ds]["1.0"][k] is not None]
lo, hi = -0.65, 0.90
check_range(vals, lo, hi, "fig5")
fig, ax = plt.subplots(figsize=(6.5, 0.62 * len(DS) + 0.9))
zero_line(ax, vertical=True)
series = [("clip", "r_clip", OI["blue"], "o"), ("unclip", "r_unclip", OI["orange"], "s"),
          ("nonfloored", "r_nonfloored", OI["green"], "^")]
for i, ds in enumerate(DS):
    y = len(DS) - 1 - i
    for j, (name, key, col, mk) in enumerate(series):
        v = X8["datasets"][ds]["1.0"][key]
        yy = y + 0.2 - j * 0.2
        if v is None or v != v:
            ax.text(lo + 0.02, yy, f"{name}: NaN (structural)", fontsize=7.5, color="#999999", va="center")
            continue
        ax.plot([0, v], [yy, yy], color=col, lw=2.4, solid_capstyle="butt", zorder=3)
        ax.plot(v, yy, mk, ms=4.5, color=col, zorder=4)
        ax.text(v + (0.015 if v >= 0 else -0.015), yy, f"{v:+.3f}", va="center",
                ha="left" if v >= 0 else "right", fontsize=7.5, color=col)
ax.set_yticks(range(len(DS))); ax.set_yticklabels(DS[::-1])
ax.set_xlim(lo, hi); ax.set_ylim(-0.5, len(DS) - 0.3)
ax.set_xlabel("Pearson r at target scale s = 1.0")
ax.set_title("Metric sensitivity on Monash: clip / unclip / nonfloored (X8 s=1.0)", loc="left")
ax.grid(axis="y", visible=False)
save(fig, os.path.join(FIG, "fig5_metric_sensitivity.png"))

# ---- Fig6: X8 scale sweep, slope chart on log10(s) ----
scales = ["0.01", "1.0", "100.0"]
xs = [math.log10(float(s)) for s in scales]
vals = [X8["datasets"][ds][sc]["r_clip"] for ds in DS for sc in scales]
lo, hi = -0.30, 0.65
check_range(vals, lo, hi, "fig6")
fig, ax = plt.subplots(figsize=(6.5, 3.6))
zero_line(ax)
cols = [OI["blue"], OI["orange"], OI["green"], OI["pink"], OI["vermillion"], OI["sky"]]
marks = ["o", "s", "^", "D", "v", "P"]
for i, ds in enumerate(DS):
    ys = [X8["datasets"][ds][sc]["r_clip"] for sc in scales]
    ax.plot(xs, ys, color=cols[i % 6], marker=marks[i % 6], ms=5, lw=1.4, label=ds, zorder=3)
# W3 visual: de-overlap end labels (tourism/nn5 and hospital/m3 pairs collided)
ends = sorted([(X8["datasets"][ds][scales[-1]]["r_clip"], i) for i, ds in enumerate(DS)])
placed = []
for y, i in ends:
    yy = y
    for py in placed:
        if abs(yy - py) < 0.055:
            yy = py + 0.055
    placed.append(yy)
    ax.text(xs[-1] + 0.06, yy, f"{y:+.3f}", fontsize=7.5, va="center", color=cols[i % 6])
    if abs(yy - y) > 0.01:
        ax.plot([xs[-1] + 0.02, xs[-1] + 0.05], [y, yy], color=cols[i % 6], lw=0.5, zorder=2)
ax.axvline(0, color="#BBBBBB", lw=0.7, zorder=1)
ax.set_xticks(xs); ax.set_xticklabels(["s=0.01", "s=1.0", "s=100.0"])
ax.set_xlim(-2.35, 2.6); ax.set_ylim(lo, hi)
ax.set_ylabel("r_clip")
ax.set_title("X8 scale sweep: sign/size of r depends on target scale (log-spaced scales)", loc="left")
# legend below axes: upper-left placement overlapped the fred_md line
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), frameon=False, ncol=3, fontsize=7.5)
ax.grid(axis="x", visible=False)
fig.tight_layout()
save(fig, os.path.join(FIG, "fig6_X8_scale_sweep.png"))

# ---- Fig7: X2 ts RevIN + lr sweep, log y, full values ----
seeds = sorted(X2["revin"].keys(), key=int)
raws = [X2["revin"][s]["raw"] for s in seeds]
revs = [X2["revin"][s]["revin"] for s in seeds]
lrs = list(X2["lr_ts"].items())
allv = raws + revs + [v for _, v in lrs]
assert max(allv) < 200, f"fig7 axis too small: {max(allv)}"
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.5, 3.0))
x = np.arange(len(seeds)); bw = 0.36
a1.bar(x - bw / 2, raws, bw, color=OI["gray"], label="raw", zorder=3)
a1.bar(x + bw / 2, revs, bw, color=OI["blue"], label="RevIN", zorder=3)
for i, s in enumerate(seeds):
    a1.text(i - bw / 2, raws[i] * 1.08, f"{raws[i]:.1f}", ha="center", fontsize=7.5)
    a1.text(i + bw / 2, revs[i] * 1.08, f"{revs[i]:.2f}", ha="center", fontsize=7.5)
    a1.text(i, 0.62, f"{raws[i]/revs[i]:.1f}x", ha="center", fontsize=7.5, color="#555555")
a1.axhline(1, color=OI["vermillion"], lw=0.9, ls=(0, (4, 3)), zorder=2)
a1.text(len(seeds) - 0.4, 1.15, "MASE=1", fontsize=7.5, color=OI["vermillion"])
a1.set_yscale("log"); a1.set_ylim(0.5, 120)
a1.set_xticks(x); a1.set_xticklabels([f"seed {s}" for s in seeds])
a1.set_ylabel("MASE (log scale)")
a1.set_title("NL-ts: raw vs RevIN (4 seeds)", loc="left")
a1.legend(frameon=False, loc="upper right")
ks = [k if k != "epochs120" else "ep120" for k, _ in lrs]
vs = [v for _, v in lrs]
a2.bar(range(len(vs)), vs, 0.55, color=OI["orange"], zorder=3)
for i, v in enumerate(vs):
    a2.text(i, v * 1.08, f"{v:.1f}", ha="center", fontsize=7.5)
a2.axhline(1, color=OI["vermillion"], lw=0.9, ls=(0, (4, 3)), zorder=2)
a2.set_yscale("log"); a2.set_ylim(0.5, 300)
a2.set_xticks(range(len(ks))); a2.set_xticklabels(ks)
a2.set_ylabel("MASE (log scale)")
a2.set_title("lr sweep (seed 1): higher lr / more epochs = worse", loc="left")
save(fig, os.path.join(FIG, "fig7_X2_ts_sensitivity.png"))
print("P1 figs 4-7 done")