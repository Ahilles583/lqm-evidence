#!/usr/bin/env python3
"""Build TMLR LaTeX skeleton from P1-draft.md (skeleton stage: structure + pandoc body).

Steps: preprocess markdown (strip HTML comments / status footer, SVG->PDF figure refs),
pandoc -> LaTeX body, wrap in official TMLR template (tmlr-style-file-main).
Author block intentionally LEFT AS PLACEHOLDER (user decision).
Run: DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python paper/latex/build_p1_latex.py
"""
import re, subprocess, sys, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
LATEX = PAPER / "latex"
OUT = LATEX / "p1"
SRC = PAPER / "P1-draft.md"

def main():
    OUT.mkdir(exist_ok=True)
    t = SRC.read_text()
    # 1. strip HTML comments (version banners) and the Status footer block
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    t = re.sub(r"\n\*\*Status:\*\*.*$", "\n", t, flags=re.S)
    # 2. title
    m = re.search(r"^# (.+)$", t, flags=re.M)
    title = m.group(1).strip()
    t = t[m.end():]
    # 3. figures: convert SVG -> PDF, rewrite inline code references to \ref placeholders
    import cairosvg
    figdir = OUT / "figures"; figdir.mkdir(exist_ok=True)
    for svg in sorted((PAPER / "figures").glob("*.svg")):
        pdf = figdir / (svg.stem + ".pdf")
        cairosvg.svg2pdf(url=str(svg), write_to=str(pdf))
    # 4. escape none; pandoc handles markdown. Keep tables as pipe tables.
    pre = OUT / "p1_body_pre.md"
    pre.write_text(t)
    body = OUT / "p1_body.tex"
    subprocess.run([
        "pandoc", str(pre), "-f", "markdown+pipe_tables+tex_math_dollars",
        "-t", "latex", "--wrap=preserve", "-o", str(body),
    ], check=True)
    b = body.read_text()
    # pandoc compatibility fixes
    b = b.replace("\\tightlist", "")
    # combining macron (x̄ etc.) -> \bar{x}
    b = re.sub(r"(\w)\u0304", r"$\\bar{\1}$", b)
    # pandoc compatibility macros (booktabs/longtable preamble that pandoc expects)
    compat = ("\\usepackage{booktabs}\n\\usepackage{longtable}\n\\usepackage{array}\n\\usepackage{calc}\n\\usepackage{graphicx}\n"
              "\\providecommand{\\real}[1]{#1}\n"
              "\\providecommand{\\toprule}{\\hline}\n\\providecommand{\\midrule}{\\hline}\n"
              "\\providecommand{\\bottomrule}{\\hline}\n")
    # Unicode chars not in T1 fonts -> LaTeX commands (skeleton-safe)
    for ch, cmd in (("−", "$-$"), ("Δ", "$\\Delta$"), ("≥", "$\\geq$"), ("≤", "$\\leq$"),
                    ("≈", "$\\approx$"), ("×", "$\\times$"), ("→", "$\\to$"), ("±", "$\\pm$"),
                    ("∈", "$\\in$"), ("∧", "$\\wedge$"), ("≠", "$\\neq$"),
                    ("σ", "$\\sigma$"), ("λ", "$\\lambda$"), ("ρ", "$\\rho$"), ("τ", "$\\tau$"),
                    ("–", "--"), ("—", "---"), ("“", "``"), ("”", "''"), ("’", "'"), ("‘", "`"),
                    ("°", "$^\\circ$"), ("µ", "$\\mu$"), ("·", "$\\cdot$"), ("∑", "$\\sum$"),
                    ("∣", "$|$"), ("√", "$\\sqrt{}$"), ("∞", "$\\infty$"), ("⇒", "$\\Rightarrow$"),
                    ("≫", "$\\gg$"), ("≪", "$\\ll$"), ("∀", "$\\forall$"), ("∃", "$\\exists$"),
                    ("⊂", "$\\subset$"), ("∪", "$\\cup$"), ("∩", "$\\cap$"), ("∅", "$\\emptyset$"),
                    ("†", "$\\dagger$"), ("‡", "$\\ddagger$"), ("…", "\\ldots{}"), ("−", "$-$"),
                    ("İ", "\\.{I}")):
        b = b.replace(ch, cmd)
    # pandoc emits \section etc. Demote nothing; TMLR uses \section.
    # Replace figure code-refs with actual figure environments (append at first mention marker)
    # Skeleton: insert figures as a dedicated block after Reproducibility section is fine later;
    # for now add \begin{figure} floats right after the sections that reference them.
    figmap = {
        "fig1_D1_forest": ("D1 per-seed forest (prices)", "fig:fig1d1"),
        "fig1_D2_forest": ("D2 per-seed forest (simulated)", "fig:fig1d2"),
        "fig3_D2_arms": ("D2 verifier arms", "fig:fig3d2"),
        "fig4_X7_forest": ("X7 Monash forest", "fig:fig4"),
        "fig5_metric_sensitivity": ("Metric sensitivity", "fig:fig5"),
        "fig6_X8_scale_sweep": ("X8 scale sweep", "fig:fig6"),
        "fig7_X2_ts_sensitivity": ("X2 ts sensitivity", "fig:fig7"),
    }
    floats = []
    for stem, (cap, lab) in figmap.items():
        floats.append(
            "\\begin{figure}[ht]\n\\centering\n"
            f"\\includegraphics[width=0.9\\linewidth]{{figures/{stem}.pdf}}\n"
            f"\\caption{{{cap}}}\n\\label{{{lab}}}\n\\end{{figure}}\n"
        )
    b += "\n\n% --- Figure floats (skeleton: placement to be refined) ---\n" + "\n".join(floats)
    body.write_text(b)
    # 5. wrap in TMLR template
    tmpl = (LATEX / "tmlr-style-file-main" / "main.tex").read_text()
    head = tmpl.split("\\begin{document}")[0]
    head = re.sub(r"\\title\{.*?\}\n", lambda m: "\\title{" + title.replace("&", "\\&") + "}\n", head, flags=re.S)
    author_repl = ("% AUTHOR BLOCK: placeholder — user provides names/affiliations/ORCID\n"
                   "\\author{\\name Anonymous \\email anonymous@example.com \\\\ \\addr Affiliation TBD}\n\n")
    head = re.sub(r"\\author\{.*?\}\n\n", lambda m: author_repl, head, flags=re.S)
    head = head + "\n% --- pandoc compatibility ---\n" + compat
    # abstract: extract from body (pandoc puts it in \section{Abstract} or first paragraph)
    main_tex = head + "\\begin{document}\n\n\\maketitle\n\n" + b + "\n\n\\bibliographystyle{tmlr}\n\\bibliography{p1}\n\n\\end{document}\n"
    (OUT / "main.tex").write_text(main_tex)
    # copy style files
    for f in ("tmlr.sty", "tmlr.bst", "fancyhdr.sty", "math_commands.tex"):
        subprocess.run(["cp", str(LATEX / "tmlr-style-file-main" / f), str(OUT / f)], check=True)
    (OUT / "p1.bib").write_text("% placeholder — references to be converted from markdown citations\n")
    print("SKELETON OK:", OUT / "main.tex", len(main_tex), "chars;", len(figmap), "figures converted")

if __name__ == "__main__":
    main()
