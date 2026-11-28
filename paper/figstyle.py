#!/usr/bin/env python3
"""Shared figure style for LQM papers (W2 visual-design spec, parent-verified).
Okabe-Ito colorblind-safe palette; sign encoded by position vs zero line, NOT color;
significance by filled/open marker; series distinguished by shape + luma.
Print target: 6.5 in width, 8-9 pt fonts, CI caps 3 pt, no data clamping (assert).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OI = {
    "blue": "#0072B2", "orange": "#E69F00", "green": "#009E73",
    "pink": "#CC79A7", "vermillion": "#D55E00", "sky": "#56B4E9",
    "yellow": "#F0E442", "black": "#000000", "gray": "#7F7F7F",
}
GRID = "#EEEEEE"
ZERO = "#444444"

def style():
    plt.rcParams.update({
        "figure.figsize": (6.5, 3.2), "figure.dpi": 200,
        "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
        "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "axes.axisbelow": True, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
        "font.family": "DejaVu Sans",
    })

def check_range(vals, lo, hi, name):
    """Never clamp: fail loudly if data exceeds axis range."""
    for v in vals:
        if v is None or v != v:
            continue
        assert lo - 1e-9 <= v <= hi + 1e-9, f"{name}: value {v} outside [{lo},{hi}] — widen axis, do not clamp"

def zero_line(ax, vertical=False):
    if vertical:
        ax.axvline(0, color=ZERO, lw=0.9, ls=(0, (4, 3)), zorder=1)
    else:
        ax.axhline(0, color=ZERO, lw=0.9, ls=(0, (4, 3)), zorder=1)

def ci_barh(ax, y, m, lo, hi, color, sig=True, lw=1.6, cap=3):
    """Horizontal CI with caps; filled marker = CI excludes 0, open = includes 0."""
    ax.plot([lo, hi], [y, y], color=color, lw=lw, solid_capstyle="butt", zorder=3)
    ax.plot([lo, lo], [y - cap / 72, y + cap / 72], color=color, lw=lw, zorder=3)
    ax.plot([hi, hi], [y - cap / 72, y + cap / 72], color=color, lw=lw, zorder=3)
    if sig:
        ax.plot(m, y, "o", ms=5, color=color, zorder=4)
    else:
        ax.plot(m, y, "o", ms=5, mfc="white", mec=color, mew=1.4, zorder=4)

def save(fig, path):
    fig.savefig(path)
    plt.close(fig)
    print("wrote", path)