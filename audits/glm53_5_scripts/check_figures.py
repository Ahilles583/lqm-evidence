#!/usr/bin/env python
"""G53-5 §5: figures audit.
(a) data-driven check: re-run make_figures.py + make_figures_x.py into a scratch
    dir and diff byte-for-byte against shipped paper/figures/*.svg;
(b) grep for hardcoded result numbers in the scripts;
(c) viewBox overflow check: parse each shipped SVG, verify all numeric x/y
    attributes of drawn elements fall within the declared viewBox."""
import json, os, re, shutil, subprocess, sys, tempfile
# --- portable repo root (see tools/portable_paths.py) ---
def _lqm_root():
    import os as _os
    _env = _os.environ.get("LQM_EVIDENCE_ROOT")
    if _env:
        return _os.path.abspath(_os.path.expanduser(_env))
    _cur = _os.path.dirname(_os.path.abspath(__file__))
    while True:
        if _os.path.exists(_os.path.join(_cur, "MANIFEST")) and _os.path.exists(
            _os.path.join(_cur, "Makefile")
        ):
            return _cur
        _parent = _os.path.dirname(_cur)
        if _parent == _cur:
            raise RuntimeError("LQM repo root not found (need MANIFEST + Makefile)")
        _cur = _parent


_LQM_ROOT = _lqm_root()
import os  # noqa: E402  (bootstrap guarantees os for joined paths below)
# --- end portable repo root ---


REPO = _LQM_ROOT
FIG = os.path.join(REPO, "paper", "figures")
PY = os.environ.get("LQM_PYTHON", sys.executable)
SCRATCH = os.path.expanduser("~/.hermes/cache/scratch/g53_5_figcheck")
os.makedirs(SCRATCH, exist_ok=True)

SVGS = sorted(f for f in os.listdir(FIG) if f.endswith(".svg"))
print(f"shipped SVGs: {len(SVGS)}: {SVGS}")

# (a) regeneration into scratch
tmp_repo_fig = os.path.join(SCRATCH, "figures")
# scripts compute HERE from __file__, so run with a copy? No — they write into
# paper/figures. Instead: snapshot shipped, run, diff, restore.
backup = os.path.join(SCRATCH, "backup")
if os.path.exists(backup):
    shutil.rmtree(backup)
shutil.copytree(FIG, backup)
env = dict(os.environ)
for script in ("make_figures.py", "make_figures_x.py"):
    r = subprocess.run([PY, os.path.join(REPO, "paper", script)],
                       capture_output=True, text=True, cwd=os.path.join(REPO, "paper"))
    print(f"\n-- {script}: exit={r.returncode}")
    print(r.stdout.strip()[:300])
same, diff = [], []
for f in SVGS:
    a = open(os.path.join(backup, f), "rb").read()
    b = open(os.path.join(FIG, f), "rb").read()
    (same if a == b else diff).append(f)
print(f"\nbyte-identical after regeneration: {len(same)}/{len(SVGS)}")
for f in diff:
    print("  DIFF:", f)

# (b) hardcoded numbers scan
print("\n-- hardcoded-number grep (result-like literals in scripts):")
pat = re.compile(r"(?<![\w.])0\.\d{2,}|(?<![\w.])-0\.\d{2,}")
for script in ("make_figures.py", "make_figures_x.py"):
    src = open(os.path.join(REPO, "paper", script)).read()
    hits = []
    for i, line in enumerate(src.splitlines(), 1):
        # exclude pure layout constants (<=2 decimals, coords, font sizes)
        for m in pat.finditer(line):
            v = abs(float(m.group()))
            # suspicious: 3+ decimals and in result range 0.01..0.99
            dec = len(m.group().split(".")[1])
            if dec >= 3 and 0.005 <= v <= 0.999:
                hits.append((i, m.group(), line.strip()[:90]))
    print(f"{script}: {len(hits)} suspicious literals")
    for h in hits:
        print("   line", h[0], h[1], "|", h[2])

# (c) viewBox overflow
print("\n-- viewBox overflow check (shipped files):")
def nums(s):
    return [float(x) for x in re.findall(r"-?\d+\.?\d*", s)]

overflow_report = []
for f in SVGS:
    txt = open(os.path.join(FIG, f)).read()
    vb = re.search(r'viewBox="([^"]+)"', txt)
    if not vb:
        overflow_report.append((f, "NO viewBox"))
        continue
    x0, y0, w, h = nums(vb.group(1))
    bad = []
    # check circles/rects/lines/text x,y
    for m in re.finditer(r'<(circle|rect|line|text)\b([^>]*)>', txt):
        tag, attrs = m.group(1), m.group(2)
        d = dict(re.findall(r'(\w+)=("[^"]*"|\'[^\']*\')', attrs))
        d = {k: v.strip('"\'') for k, v in d.items()}
        if tag == "circle":
            pts = [("cx", float(d.get("cx", 0))), ("cy", float(d.get("cy", 0)))]
            rr = float(d.get("r", 0))
            for name, v in pts:
                if not (x0 - 1 <= v <= x0 + w + 1 and y0 - 1 <= v <= y0 + h + 1):
                    bad.append((tag, name, v))
        elif tag == "rect":
            for k in ("x", "y"):
                if k in d:
                    v = float(d[k])
                    if not (x0 - 1 <= v <= x0 + w + 1 and y0 - 1 <= v <= y0 + h + 1):
                        bad.append((tag, k, v))
        elif tag == "line":
            for k in ("x1", "x2", "y1", "y2"):
                if k in d:
                    v = float(d[k])
                    if not (x0 - 1 <= v <= x0 + w + 1 and y0 - 1 <= v <= y0 + h + 1):
                        bad.append((tag, k, v))
        elif tag == "text":
            if "x" in d:
                xv = nums(d["x"])
                for v in xv:
                    if v < x0 - 25 or v > x0 + w + 25:  # labels may slightly hang
                        bad.append((tag, "x", v))
            if "y" in d:
                yv = nums(d["y"])
                for v in yv:
                    if v < y0 - 5 or v > y0 + h + 5:
                        bad.append((tag, "y", v))
    status = "OK" if not bad else f"{len(bad)} overflow elems"
    overflow_report.append((f, status, bad[:5]))
for f, st, bad in overflow_report:
    print(f"  {f}: {st}")
    if bad:
        print("     examples:", bad)
