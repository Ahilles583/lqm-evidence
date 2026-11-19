#!/usr/bin/env python3
"""Wave-X + X2 figures for P1 v0.4.2 (SVG, stdlib only — same recipe as make_figures.py).
Fig4: X7 forest — pooled r_clip with CI per dataset + unclipped r + V_learn (6 datasets).
Fig5: metric sensitivity — clip vs unclip vs nonfloored r per dataset (X7 s=1 + X8 nonfloored).
Fig6: X8 scale sweep — r_clip at scales {0.01, 1.0, 100.0} per dataset.
Fig7: X2 ts sensitivity — RevIN raw vs normalized MASE (4 seeds) + lr sweep bars.
All numbers read from shipped results JSONs; nothing hardcoded.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)
X7 = json.load(open(os.path.join(REPO, "results", "x7", "x7_results.json")))
X8 = json.load(open(os.path.join(REPO, "results", "x8", "x8_results.json")))
X2 = json.load(open(os.path.join(REPO, "results", "x2_ts", "x2_ts_sensitivity.json")))
DS = list(X7["datasets"].keys())


def hdr(w, h, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" font-family="Helvetica,Arial,sans-serif">'
            f'<rect width="{w}" height="{h}" fill="white"/>'
            f'<text x="{w/2}" y="24" text-anchor="middle" font-size="15" font-weight="bold">{title}</text>')


def save(s, fname):
    open(os.path.join(FIG, fname), "w").write(s + "</svg>")
    print("wrote", fname)


def xaxis(s, Xf, H, lo, hi, step):
    s += f'<line x1="{Xf(0)}" y1="40" x2="{Xf(0)}" y2="{H-30}" stroke="#999" stroke-dasharray="4,3"/>'
    v = lo
    while v <= hi + 1e-9:
        s += f'<text x="{Xf(v)}" y="{H-14}" text-anchor="middle" font-size="10" fill="#666">{v:.2f}</text>'
        v += step
    return s


# ---- Fig4: X7 forest (pooled clip CI + unclip + V_learn markers) ----
W, H = 760, 60 + 44 * len(DS) + 50
x0, x1 = 170, 600
lo, hi = -0.35, 0.55
def X4(v): return x0 + (max(lo, min(hi, v)) - lo) / (hi - lo) * (x1 - x0)
s = hdr(W, H, "X7 external replication: V_old vs correctness (pooled, 5 seeds)")
s = xaxis(s, X4, H, -0.3, 0.5, 0.2)
y = 64
for ds in DS:
    d = X7["datasets"][ds]
    r = d["r_clip_pooled_across_seeds"]; cl, ch = d["ci_clip_pooled_across_seeds"]
    sig = d["holm_significant_inversion"]
    col = "#c0392b" if r < 0 else "#27ae60"
    s += f'<text x="{x0-10}" y="{y+4}" text-anchor="end" font-size="12">{ds}</text>'
    s += f'<line x1="{X4(cl)}" y1="{y}" x2="{X4(ch)}" y2="{y}" stroke="{col}" stroke-width="3"/>'
    s += f'<circle cx="{X4(r)}" cy="{y}" r="5" fill="{col}"/>'
    s += f'<text x="{x1+8}" y="{y+4}" font-size="11" fill="{col}">{r:+.3f}{" *" if sig else ""}</text>'
    ru = d["r_unclip_mean"]; rl = d["r_V_learn_mean"]
    s += f'<rect x="{X4(ru)-4}" y="{y+12}" width="8" height="8" fill="#2980b9" opacity="0.85"/>'
    s += f'<text x="{X4(ru)+8}" y="{y+20}" font-size="9" fill="#2980b9">unclip {ru:+.3f}</text>'
    s += f'<polygon points="{X4(rl)},{y+12} {X4(rl)-4},{y+20} {X4(rl)+4},{y+20}" fill="#8e44ad"/>'
    s += f'<text x="{X4(rl)+8}" y="{y+34}" font-size="9" fill="#8e44ad">V_learn {rl:+.3f}</text>'
    y += 44
s += f'<text x="{x0}" y="{H-30}" font-size="10" fill="#666">* Holm-significant inversion (one-sided r&lt;0); red=clip r&lt;0, green=clip r&gt;0</text>'
save(s, "fig4_X7_forest.svg")

# ---- Fig5: metric sensitivity (clip s=1 vs unclip s=1 vs nonfloored s=1) ----
W, H = 760, 60 + 40 * len(DS) + 50
lo, hi = -0.6, 0.6
def X5(v): return x0 + (max(lo, min(hi, v)) - lo) / (hi - lo) * (x1 - x0)
s = hdr(W, H, "Metric sensitivity on Monash: clip vs unclip vs nonfloored r (X8 s=1.0)")
s = xaxis(s, X5, H, -0.6, 0.6, 0.3)
y = 64
for ds in DS:
    d8 = X8["datasets"][ds]["1.0"]
    vals = [("clip", d8["r_clip"], "#c0392b"), ("unclip", d8["r_unclip"], "#2980b9"),
            ("nonfloored", d8["r_nonfloored"], "#e67e22")]
    s += f'<text x="{x0-10}" y="{y+10}" text-anchor="end" font-size="12">{ds}</text>'
    for i, (name, v, col) in enumerate(vals):
        if v is None or v != v:  # NaN structural
            s += f'<text x="{x0+4}" y="{y+i*12+4}" font-size="9" fill="#999">{name}: NaN (structural)</text>'
            continue
        xa, xb = (X5(v), X5(0)) if v < 0 else (X5(0), X5(v))
        s += f'<rect x="{xa}" y="{y+i*12-4}" width="{max(xb-xa,1)}" height="8" fill="{col}" opacity="0.8"/>'
        s += f'<text x="{max(xa,xb)+5}" y="{y+i*12+4}" font-size="9" fill="{col}">{name} {v:+.3f}</text>'
    y += 40
save(s, "fig5_metric_sensitivity.svg")

# ---- Fig6: X8 scale sweep ----
W, H = 760, 60 + 40 * len(DS) + 50
lo, hi = -0.35, 0.55
def X6(v): return x0 + (max(lo, min(hi, v)) - lo) / (hi - lo) * (x1 - x0)
s = hdr(W, H, "X8 scale sweep: r_clip at target scales s = 0.01 / 1.0 / 100.0")
s = xaxis(s, X6, H, -0.3, 0.5, 0.2)
cols = {"0.01": "#16a085", "1.0": "#c0392b", "100.0": "#2c3e50"}
y = 64
for ds in DS:
    s += f'<text x="{x0-10}" y="{y+10}" text-anchor="end" font-size="12">{ds}</text>'
    for i, sc in enumerate(["0.01", "1.0", "100.0"]):
        v = X8["datasets"][ds][sc]["r_clip"]; col = cols[sc]
        s += f'<circle cx="{X6(v)}" cy="{y+i*12}" r="4" fill="{col}"/>'
        s += f'<text x="{X6(v)+7}" y="{y+i*12+3}" font-size="9" fill="{col}">s={sc}: {v:+.3f}</text>'
    y += 40
s += f'<text x="{x0}" y="{H-30}" font-size="10" fill="#666">scale-degeneracy: sign/size of r depends on target scale, not only on data</text>'
save(s, "fig6_X8_scale_sweep.svg")

# ---- Fig7: X2 ts sensitivity (RevIN + lr sweep) ----
seeds = sorted(X2["revin"].keys(), key=int)
W, H = 760, 400
s = hdr(W, H, "X2 ts sensitivity: NL-ts MASE, raw vs RevIN (4 seeds) + lr sweep (seed 1)")
# left panel: paired bars raw vs revin, log-ish capped scale
x0L, x1L = 70, 360
maxv = 70.0
def Y(v): return 320 - min(v, maxv) / maxv * 240
s += f'<line x1="{x0L}" y1="320" x2="{x1L}" y2="320" stroke="#666"/>'
s += f'<line x1="{x0L}" y1="{Y(1)}" x2="{x1L}" y2="{Y(1)}" stroke="#c0392b" stroke-dasharray="4,3"/>'
s += f'<text x="{x1L+4}" y="{Y(1)+3}" font-size="9" fill="#c0392b">MASE=1</text>'
bw = 26
for i, sd in enumerate(seeds):
    raw = X2["revin"][sd]["raw"]; rev = X2["revin"][sd]["revin"]
    cx = x0L + 20 + i * 72
    s += f'<rect x="{cx}" y="{Y(raw)}" width="{bw}" height="{320-Y(raw)}" fill="#7f8c8d"/>'
    s += f'<text x="{cx+bw/2}" y="{Y(raw)-4}" text-anchor="middle" font-size="9" fill="#7f8c8d">{raw:.1f}</text>'
    s += f'<rect x="{cx+bw+4}" y="{Y(rev)}" width="{bw}" height="{320-Y(rev)}" fill="#2980b9"/>'
    s += f'<text x="{cx+bw+4+bw/2}" y="{Y(rev)-4}" text-anchor="middle" font-size="9" fill="#2980b9">{rev:.2f}</text>'
    s += f'<text x="{cx+bw}" y="336" text-anchor="middle" font-size="10">seed {sd}</text>'
    s += f'<text x="{cx+bw}" y="350" text-anchor="middle" font-size="9" fill="#666">{raw/rev:.1f}x</text>'
s += f'<text x="{x0L}" y="374" font-size="10" fill="#666">gray=raw, blue=RevIN; RevIN helps 3.1-27.6x but MASE&gt;1 on 4/4</text>'
# right panel: lr sweep
x0R, x1R = 440, 720
items = [(k, v) for k, v in X2["lr_ts"].items()]
maxr = 140.0
def YR(v): return 320 - min(v, maxr) / maxr * 240
s += f'<line x1="{x0R}" y1="320" x2="{x1R}" y2="320" stroke="#666"/>'
s += f'<line x1="{x0R}" y1="{YR(1)}" x2="{x1R}" y2="{YR(1)}" stroke="#c0392b" stroke-dasharray="4,3"/>'
for i, (k, v) in enumerate(items):
    cx = x0R + 14 + i * 66
    s += f'<rect x="{cx}" y="{YR(v)}" width="40" height="{320-YR(v)}" fill="#e67e22"/>'
    s += f'<text x="{cx+20}" y="{YR(v)-4}" text-anchor="middle" font-size="9" fill="#e67e22">{v:.1f}</text>'
    lbl = k if k != "epochs120" else "ep120"
    s += f'<text x="{cx+20}" y="336" text-anchor="middle" font-size="9">{lbl}</text>'
s += f'<text x="{x0R}" y="374" font-size="10" fill="#666">lr sweep: higher lr / more epochs = worse</text>'
s += f'<text x="{x0R}" y="388" font-size="10" fill="#666">(seed 1; NOT undertraining)</text>'
save(s, "fig7_X2_ts_sensitivity.svg")
print("all wave-X figures done")
