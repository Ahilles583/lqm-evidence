#!/usr/bin/env python3
"""Convert all paper/figures/*.png to vector-container PDF (300 dpi) for tectonic,
then copy per-paper subsets into paper/latex/{p1,p2,p3}/figures/."""
import glob, os, shutil
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
REPO = os.path.dirname(HERE)

for png in sorted(glob.glob(os.path.join(FIG, "*.png"))):
    pdf = png[:-4] + ".pdf"
    Image.open(png).convert("RGB").save(pdf, "PDF", resolution=300.0)
print("pdfs:", len(glob.glob(os.path.join(FIG, "*.pdf"))))

for p, pat in (("p1", "fig*.pdf"), ("p2", "p2_*.pdf"), ("p3", "p3_*.pdf")):
    d = os.path.join(REPO, "paper", "latex", p, "figures")
    os.makedirs(d, exist_ok=True)
    for f in glob.glob(os.path.join(FIG, pat)):
        shutil.copy2(f, d)
print("copied")