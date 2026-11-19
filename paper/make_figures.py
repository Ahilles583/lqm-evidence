#!/usr/bin/env python3
"""Generate P1 paper figures (SVG, no matplotlib dependency) from replication.json.
Fig1: forest plot of V_old_real per-seed r with task-bootstrap CIs (D1, D2) + aggregate.
Fig2: per-tool mean r heatmap-style bar chart (D1, D2).
Fig3: verifier arms comparison (mean r ± CI) per domain.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
r = json.load(open(os.path.join(REPO, "results", "p1", "replication.json")))
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

def svg_header(w, h, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="Helvetica,Arial,sans-serif">'
            f'<rect width="{w}" height="{h}" fill="white"/>'
            f'<text x="{w/2}" y="24" text-anchor="middle" font-size="15" font-weight="bold">{title}</text>')

def forest_plot(dom, dd, fname):
    seeds = sorted(dd["per_seed"])
    rows = [(sk, dd["per_seed"][sk]["V_old_real"]) for sk in seeds]
    agg = dd["aggregate"]["V_old_real"]
    rows.append(("mean", {"r": agg["mean_r"], "ci95_task_bootstrap": [agg["ci_lo_mean"], agg["ci_hi_mean"]]}))
    W, H = 680, 60 + 34 * len(rows) + 40
    x0, x1 = 150, 600
    lo, hi = -0.6, 0.3
    def X(v): return x0 + (v - lo) / (hi - lo) * (x1 - x0)
    s = svg_header(W, H, f"{dom}: V_old_real correlation with correctness (per seed)")
    # zero line
    s += f'<line x1="{X(0)}" y1="40" x2="{X(0)}" y2="{H-30}" stroke="#999" stroke-dasharray="4,3"/>'
    s += f'<text x="{X(0)}" y="{H-14}" text-anchor="middle" font-size="11" fill="#666">r = 0</text>'
    # axis ticks
    for v in [-0.6, -0.4, -0.2, 0.0, 0.2]:
        s += f'<text x="{X(v)}" y="{H-14}" text-anchor="middle" font-size="10" fill="#666">{v:.1f}</text>'
    y = 60
    for name, v in rows:
        r_, (cl, ch) = v["r"], v["ci95_task_bootstrap"]
        col = "#c0392b" if r_ < 0 else "#27ae60"
        bold = name == "mean"
        fw = ' font-weight="bold"' if bold else ''
        s += f'<text x="{x0-10}" y="{y+4}" text-anchor="end" font-size="12"{fw}>{name}</text>'
        s += f'<line x1="{X(cl)}" y1="{y}" x2="{X(ch)}" y2="{y}" stroke="{col}" stroke-width="{3 if bold else 2}"/>'
        s += f'<circle cx="{X(r_)}" cy="{y}" r="{5 if bold else 4}" fill="{col}"/>'
        s += f'<text x="{x1+6}" y="{y+4}" font-size="11" fill="{col}">{r_:+.3f}</text>'
        y += 34
    s += "</svg>"
    open(os.path.join(FIG, fname), "w").write(s)
    print("wrote", fname)

def per_tool_bars(dd, fname, dom):
    tools = {}
    for sk in dd["per_seed"]:
        for t, v in dd["per_seed"][sk]["V_old_real"]["per_tool"].items():
            tools.setdefault(t, []).append(v["r"])
    means = sorted(((t, sum(v)/len(v)) for t, v in tools.items()), key=lambda x: x[1])
    W, H = 640, 60 + 30 * len(means) + 40
    x0, x1 = 150, 580
    lo, hi = -0.5, 0.15
    def X(v): return x0 + (v - lo) / (hi - lo) * (x1 - x0)
    s = svg_header(W, H, f"{dom}: per-tool mean V_old_real r (5 seeds)")
    s += f'<line x1="{X(0)}" y1="40" x2="{X(0)}" y2="{H-30}" stroke="#999" stroke-dasharray="4,3"/>'
    y = 60
    for t, m in means:
        col = "#c0392b" if m < 0 else "#27ae60"
        xa, xb = (X(m), X(0)) if m < 0 else (X(0), X(m))
        s += f'<text x="{x0-10}" y="{y+4}" text-anchor="end" font-size="12">{t}</text>'
        s += f'<rect x="{xa}" y="{y-8}" width="{max(xb-xa,1)}" height="16" fill="{col}" opacity="0.8"/>'
        s += f'<text x="{xb+6 if m>=0 else xa-6}" y="{y+4}" text-anchor="{"start" if m>=0 else "end"}" font-size="11" fill="{col}">{m:+.3f}</text>'
        y += 30
    s += "</svg>"
    open(os.path.join(FIG, fname), "w").write(s)
    print("wrote", fname)

def arms_plot(dom, dd, fname):
    arms = dd["aggregate"]
    W, H = 640, 60 + 34 * len(arms) + 40
    x0, x1 = 150, 580
    lo, hi = -0.5, 1.0
    def X(v): return x0 + (v - lo) / (hi - lo) * (x1 - x0)
    s = svg_header(W, H, f"{dom}: all verifier arms (mean r, 95% bootstrap CI)")
    s += f'<line x1="{X(0)}" y1="40" x2="{X(0)}" y2="{H-30}" stroke="#999" stroke-dasharray="4,3"/>'
    for v in [-0.5, -0.25, 0.0, 0.25, 0.5, 0.75, 1.0]:
        s += f'<text x="{X(v)}" y="{H-14}" text-anchor="middle" font-size="10" fill="#666">{v:.2f}</text>'
    y = 60
    for a, v in arms.items():
        m, cl, ch = v["mean_r"], v["ci_lo_mean"], v["ci_hi_mean"]
        col = "#c0392b" if m < 0 else "#27ae60"
        label = a
        if a == "V_phys":
            label = "V_phys [WITHDRAWN]"
            col = "#8e44ad"  # purple: withdrawn claim, not a live arm
        elif a == "V_phys_I":
            label = "V_phys_I [diagnostic]"
        s += f'<text x="{x0-10}" y="{y+4}" text-anchor="end" font-size="12">{label}</text>'
        s += f'<line x1="{X(cl)}" y1="{y}" x2="{X(ch)}" y2="{y}" stroke="{col}" stroke-width="2"/>'
        s += f'<circle cx="{X(m)}" cy="{y}" r="4" fill="{col}"/>'
        s += f'<text x="{x1+6}" y="{y+4}" font-size="11" fill="{col}">{m:+.3f}</text>'
        y += 34
    s += "</svg>"
    open(os.path.join(FIG, fname), "w").write(s)
    print("wrote", fname)

for dom in ["D1", "D2"]:
    dd = r["results"][dom]
    forest_plot(dom, dd, f"fig1_{dom}_forest.svg")
    per_tool_bars(dd, f"fig2_{dom}_pertools.svg", dom)
    arms_plot(dom, dd, f"fig3_{dom}_arms.svg")
print("all figures done")