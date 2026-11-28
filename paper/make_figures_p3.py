#!/usr/bin/env python3
"""P3 figures F1-F2 — new, per W2 visual-design plan. Numbers only from shipped JSON.
F1: per-family oracle headroom (Δcorr CI) vs wv=0.1 policy delta; delta=0.02 threshold line;
    inset scatter r_resid vs r_pooled (predictiveness strong, conversion absent).
F2: quality-cost frontier: baselines, cost-only policy, cost-corrected free-verif (lambda sweep),
    scoring-all-6 cost=24, oracle; arrow 2.09 -> 24 annotation.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figstyle import style, OI, check_range, zero_line, ci_barh, save
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figures")
P3 = json.load(open(os.path.join(REPO, "results", "p3", "p3_results.json")))
X3 = json.load(open(os.path.join(REPO, "audits", "x3_scripts", "x3_probes.json")))
style()
FAMS = ["AR", "GP", "NL", "ODE", "SCM", "SW"]
AG = P3["aggregate"]

# ---- F1: headroom vs conversion ----
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.5, 2.9),
                             gridspec_kw={"width_ratios": [1.5, 1]})
ys = np.arange(len(FAMS))[::-1]
for y, f in zip(ys, FAMS):
    d = AG[f]["deltas"]
    o = d["oracle"]; w = d["wv=0.1"]
    ci_barh(a1, y + 0.16, o["mean_delta"], o["ci_lo_mean"], o["ci_hi_mean"], OI["blue"],
            sig=not (o["ci_lo_mean"] <= 0 <= o["ci_hi_mean"]))
    a1.plot(w["mean_delta"], y - 0.16, "s", ms=5, color=OI["orange"], zorder=4)
    a1.text(o["ci_hi_mean"] + 0.003, y + 0.16, f"{o['mean_delta']:+.3f}", va="center", fontsize=7.5)
# wv values in a right-hand column (inline labels collided with the zero line)
a1.text(0.093, len(FAMS) - 0.55, "wv=0.1", fontsize=7.5, color=OI["orange"], ha="right")
for y, f in zip(ys, FAMS):
    w = AG[f]["deltas"]["wv=0.1"]
    a1.text(0.093, y - 0.16, f"{w['mean_delta']:+.4f}", va="center", ha="right", fontsize=7, color=OI["orange"])
a1.axvline(0.02, color=OI["vermillion"], lw=0.9, ls=(0, (4, 3)), zorder=2)
a1.text(0.021, len(FAMS) - 0.55, "δ=0.02", fontsize=7.5, color=OI["vermillion"])
zero_line(a1, vertical=True)
a1.set_yticks(ys); a1.set_yticklabels(FAMS)
a1.set_xlim(-0.015, 0.095); a1.set_ylim(-0.6, len(FAMS) - 0.3)
a1.set_xlabel("Δ correctness vs wv=0 policy")
a1.set_title("Oracle headroom (CI) vs trained-policy wv=0.1 (square)", loc="left", fontsize=8.5)
a1.grid(axis="y", visible=False)
# scatter r_resid vs r_pooled
for f in FAMS:
    a2.plot(AG[f]["r_pooled_mean"], AG[f]["r_resid_mean"], "o", ms=5, color=OI["blue"], zorder=3)
# manual label offsets to avoid SCM/ODE and NL/SW collisions
OFF = {"AR": (0.006, 0.0), "SCM": (0.006, 0.008), "ODE": (0.006, -0.010),
       "NL": (0.006, 0.008), "SW": (0.006, -0.010), "GP": (0.006, 0.0)}
for f in FAMS:
    dx, dy = OFF[f]
    a2.text(AG[f]["r_pooled_mean"] + dx, AG[f]["r_resid_mean"] + dy, f, fontsize=7, va="center")
lim = [0.74, 0.99]
a2.plot(lim, lim, color="#999999", lw=0.8, ls=":", zorder=2)
a2.set_xlim(lim); a2.set_ylim(lim)
a2.set_xlabel("r_pooled (V vs C)")
a2.set_ylabel("r_resid (beyond family)")
a2.set_title("Predictiveness is strong (pooled vs residual r)", loc="left", fontsize=8.5)
fig.suptitle("Strong predictiveness does not convert: 0/6 families reach δ=0.02 under the trained policy", fontsize=8.5, x=0.02, ha="left", color=OI["vermillion"])
fig.tight_layout(rect=[0, 0, 1, 0.93])
save(fig, os.path.join(FIG, "p3_f1_headroom_conversion.png"))

# ---- F2: quality-cost frontier ----
agx = X3["aggregate"]
bl = agx["baselines"]
vr = agx["v_router"]
cc = vr["costcorrected_freeverif"]
fig, ax = plt.subplots(figsize=(6.5, 3.2))
# single-tool baselines
for name, d in bl.items():
    if name.startswith("always_"):
        ax.plot(d["cost"], d["corr"], "x", ms=5, color=OI["gray"], zorder=3)
ax.plot(bl["family_prior"]["cost"], bl["family_prior"]["corr"], "D", ms=6, color=OI["pink"], zorder=4, label="family prior")
ax.plot(bl["random"]["cost"], bl["random"]["corr"], "v", ms=5, color=OI["gray"], zorder=3, label="random")
# cost-only trained policy (wv=0)
p0 = AG["pooled"]["arms"]["0.0"]
ax.plot(p0["mean_cost"], p0["mean_corr"], "s", ms=7, color=OI["blue"], zorder=5, label="cost-only policy (wv=0)")
# cost-corrected free verification lambda sweep
lams = ["lam=0.02", "lam=0.05", "lam=0.1", "lam=0.2"]
xs = [cc[l]["cost_chosen_only"] for l in lams]
ysv = [cc[l]["corr"] for l in lams]
ax.plot(xs, ysv, "-", color=OI["orange"], lw=1.4, zorder=4)
for l, x, y in zip(lams, xs, ysv):
    ax.plot(x, y, "o", ms=5, color=OI["orange"], zorder=5)
# single bracket label for the lambda sweep (labels were colliding at this scale)
ax.annotate("cost-corrected free verification\nλ = 0.02 → 0.2 (right to left)",
            xy=(2.0, 0.44), xytext=(6.0, 0.30),
            fontsize=7.5, color=OI["orange"],
            arrowprops=dict(arrowstyle="-", color=OI["orange"], lw=0.8))
# scoring all six (honest cost)
ax.plot(vr["cost_honest_all6"], vr["corr"], "*", ms=12, color=OI["vermillion"], zorder=5, label="greedy argmax V, score all 6")
ax.annotate("", xy=(24.0, vr["corr"]), xytext=(2.09, cc["lam=0.05"]["corr"]),
            arrowprops=dict(arrowstyle="->", color=OI["vermillion"], lw=1.1, ls=(0, (4, 3))))
ax.text(9.5, 0.475, "scoring all 6 tools costs 24 vs 2.09 chosen-only\n(+0.009 corr for 11.5× cost)", fontsize=7.5, color=OI["vermillion"])
# oracle
po = AG["pooled"]["arms"]["oracle"]
ax.plot(po["mean_cost"], po["mean_corr"], "^", ms=7, color=OI["green"], zorder=5, label="oracle (upper bound)")
ax.set_xlim(0, 26); ax.set_ylim(0.0, 0.55)
ax.set_xlabel("mean cost per task (latency units)")
ax.set_ylabel("mean correctness")
ax.set_title("Quality–cost frontier: verifier predictiveness buys almost nothing at honest cost", loc="left", fontsize=8.5)
ax.legend(frameon=False, fontsize=7.5, loc="lower right")
save(fig, os.path.join(FIG, "p3_f2_quality_cost.png"))
print("P3 figs done")