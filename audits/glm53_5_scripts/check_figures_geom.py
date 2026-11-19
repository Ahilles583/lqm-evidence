#!/usr/bin/env python
"""G53-5 §5c (fixed): viewBox overflow check — x-attrs against x-range only,
y-attrs against y-range only. Shipped SVGs."""
import os, re

REPO = os.path.expanduser("~/lqm-evidence")
FIG = os.path.join(REPO, "paper", "figures")
SVGS = sorted(f for f in os.listdir(FIG) if f.endswith(".svg"))

def nums(s):
    return [float(x) for x in re.findall(r"-?\d+\.?\d*", s)]

def attrs_of(chunk):
    return {k: v.strip('"\'') for k, v in re.findall(r'(\w+)=("[^"]*"|\'[^\']*\')', chunk)}

XK = {"circle": ["cx"], "rect": ["x"], "line": ["x1", "x2"], "text": ["x"]}
YK = {"circle": ["cy"], "rect": ["y"], "line": ["y1", "y2"], "text": ["y"]}

print(f"{'file':28} {'viewBox':>22} {'x-overflow':>10} {'y-overflow':>10}")
total_bad = 0
for f in SVGS:
    txt = open(os.path.join(FIG, f)).read()
    vb = re.search(r'viewBox="([^"]+)"', txt).group(1)
    x0, y0, w, h = nums(vb)
    xlo, xhi, ylo, yhi = x0, x0 + w, y0, y0 + h
    bx = by = 0
    for m in re.finditer(r'<(circle|rect|line|text)\b([^>]*)>', txt):
        tag, a = m.group(1), attrs_of(m.group(2))
        for k in XK[tag]:
            if k in a:
                for v in nums(a[k]):
                    # text may hang right up to ~60px (value labels); graphics must fit
                    margin = 60 if tag == "text" else 1
                    if v < xlo - 1 or v > xhi + margin:
                        bx += 1
        for k in YK[tag]:
            if k in a:
                for v in nums(a[k]):
                    if v < ylo - 1 or v > yhi + 1:
                        by += 1
    total_bad += bx + by
    print(f"{f:28} {vb:>22} {bx:>10} {by:>10}")
print(f"\ntotal overflow elements: {total_bad}")
