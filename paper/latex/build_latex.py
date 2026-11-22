#!/usr/bin/env python3
"""Build LaTeX skeletons from P1/P2 (TMLR) and P3 (ICLR/ICBINB) markdown drafts.

Usage: DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python paper/latex/build_latex.py [p1|p2|p3|all]
Steps: strip HTML comments / version-banner blockquotes / Status footer,
pandoc -> LaTeX body, Unicode/compat fixes, wrap in official template.
Author block intentionally LEFT AS PLACEHOLDER (user decision).
P3 uses the ICBINB@ICLR 2026 style (series baseline; swap to iclr2027 style
when the 2027 CFP is published) in double-blind submission mode.
"""
import re, subprocess, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
LATEX = ROOT / "paper" / "latex"

PAPERS = {
    "p1": {"src": "P1-draft.md", "figures": True, "style": "tmlr"},
    "p2": {"src": "P2-draft-en.md", "figures": False, "style": "tmlr"},
    "p3": {"src": "P3-icbinb-en.md", "figures": False, "style": "iclr"},
}

FIGMAP = {
    "fig1_D1_forest": ("D1 per-seed forest (prices)", "fig:fig1d1"),
    "fig1_D2_forest": ("D2 per-seed forest (simulated)", "fig:fig1d2"),
    "fig3_D2_arms": ("D2 verifier arms", "fig:fig3d2"),
    "fig4_X7_forest": ("X7 Monash forest", "fig:fig4"),
    "fig5_metric_sensitivity": ("Metric sensitivity", "fig:fig5"),
    "fig6_X8_scale_sweep": ("X8 scale sweep", "fig:fig6"),
    "fig7_X2_ts_sensitivity": ("X2 ts sensitivity", "fig:fig7"),
}

UNICODE = (("−", "$-$"), ("Δ", "$\\Delta$"), ("≥", "$\\geq$"), ("≤", "$\\leq$"),
           ("≈", "$\\approx$"), ("×", "$\\times$"), ("→", "$\\to$"), ("±", "$\\pm$"),
           ("∈", "$\\in$"), ("∧", "$\\wedge$"), ("≠", "$\\neq$"),
           ("σ", "$\\sigma$"), ("λ", "$\\lambda$"), ("ρ", "$\\rho$"), ("τ", "$\\tau$"),
           ("δ", "$\\delta$"), ("η", "$\\eta$"), ("ζ", "$\\zeta$"), ("κ", "$\\kappa$"),
           ("ξ", "$\\xi$"), ("χ", "$\\chi$"), ("ψ", "$\\psi$"), ("Λ", "$\\Lambda$"),
           ("Σ", "$\\Sigma$"), ("Π", "$\\Pi$"), ("Γ", "$\\Gamma$"), ("Θ", "$\\Theta$"),
           ("–", "--"), ("—", "---"), ("“", "``"), ("”", "''"), ("’", "'"), ("‘", "`"),
           ("°", "$^\\circ$"), ("µ", "$\\mu$"), ("·", "$\\cdot$"), ("∑", "$\\sum$"),
           ("∣", "$|$"), ("√", "$\\sqrt{}$"), ("∞", "$\\infty$"), ("⇒", "$\\Rightarrow$"),
           ("≫", "$\\gg$"), ("≪", "$\\ll$"), ("∀", "$\\forall$"), ("∃", "$\\exists$"),
           ("⊂", "$\\subset$"), ("∪", "$\\cup$"), ("∩", "$\\cap$"), ("∅", "$\\emptyset$"),
           ("†", "$\\dagger$"), ("‡", "$\\ddagger$"), ("…", "\\ldots{}"),
           ("İ", "\\.{I}"), ("α", "$\\alpha$"), ("β", "$\\beta$"), ("γ", "$\\gamma$"),
           ("θ", "$\\theta$"), ("ε", "$\\varepsilon$"), ("π", "$\\pi$"), ("ν", "$\\nu$"),
           ("ω", "$\\omega$"), ("Φ", "$\\Phi$"), ("Ψ", "$\\Psi$"), ("Ω", "$\\Omega$"),
           ("∝", "$\\propto$"), ("≡", "$\\equiv$"), ("∼", "$\\sim$"), ("ℓ", "$\\ell$"),
           ("ℝ", "$\\mathbb{R}$"), ("𝔼", "$\\mathbb{E}$"), ("⌈", "$\\lceil$"), ("⌉", "$\\rceil$"),
           ("⌊", "$\\lfloor$"), ("⌋", "$\\rfloor$"), ("✓", "\\checkmark"), ("✗", "$\\times$"))

COMPAT = ("\\usepackage{booktabs}\n\\usepackage{longtable}\n\\usepackage{array}\n"
          "\\usepackage{calc}\n\\usepackage{graphicx}\n\\usepackage{amssymb}\n"
          "\\usepackage{fancyvrb}\n\\usepackage{framed}\n\\usepackage{xcolor}\n"
          "\\definecolor{shadecolor}{RGB}{245,245,245}\n"
          "\\providecommand{\\real}[1]{#1}\n"
          "\\providecommand{\\toprule}{\\hline}\n\\providecommand{\\midrule}{\\hline}\n"
          "\\providecommand{\\bottomrule}{\\hline}\n"
          "\\providecommand{\\checkmark}{\\ensuremath{\\surd}}\n"
          "% pandoc highlighting -> plain verbatim (skeleton)\n"
          "\\newenvironment{Shaded}{\\begin{snugshade}}{\\end{snugshade}}\n"
          "\\newenvironment{Highlighting}{\\VerbatimEnvironment\\begin{Verbatim}}{\\end{Verbatim}}\n"
          "\\providecommand{\\BuiltInTok}[1]{#1}\\providecommand{\\NormalTok}[1]{#1}\n"
          "\\providecommand{\\FunctionTok}[1]{#1}\\providecommand{\\CommentTok}[1]{#1}\n"
          "\\providecommand{\\KeywordTok}[1]{#1}\\providecommand{\\StringTok}[1]{#1}\n"
          "\\providecommand{\\OperatorTok}[1]{#1}\\providecommand{\\VariableTok}[1]{#1}\n"
          "\\providecommand{\\ExtensionTok}[1]{#1}\\providecommand{\\ControlFlowTok}[1]{#1}\n"
          "\\providecommand{\\AttributeTok}[1]{#1}\\providecommand{\\DataTypeTok}[1]{#1}\n"
          "\\providecommand{\\SpecialCharTok}[1]{#1}\\providecommand{\\ImportTok}[1]{#1}\n"
          "\\providecommand{\\DocumentationTok}[1]{#1}\\providecommand{\\AnnotationTok}[1]{#1}\n"
          "\\providecommand{\\BaseNTok}[1]{#1}\\providecommand{\\FloatTok}[1]{#1}\n"
          "\\providecommand{\\CharTok}[1]{#1}\\providecommand{\\DecValTok}[1]{#1}\n"
          "\\providecommand{\\OtherTok}[1]{#1}\\providecommand{\\AlertTok}[1]{#1}\n"
          "\\providecommand{\\ErrorTok}[1]{#1}\\providecommand{\\InformationTok}[1]{#1}\n"
          "\\providecommand{\\RegionMarkerTok}[1]{#1}\\providecommand{\\PreprocessorTok}[1]{#1}\n"
          "\\providecommand{\\WarningTok}[1]{#1}\n")


def build_iclr(key, out, title, b):
    """Wrap body in the ICBINB@ICLR 2026 style, double-blind submission mode.

    The style prints 'Anonymous authors / Paper under double-blind review'
    automatically while \\iclrfinalcopy stays commented out; no author block
    is emitted at all. Header text still says ICLR 2026 (series baseline);
    update when the ICLR 2027 workshop CFP/style is published.
    """
    style_dir = ROOT / "planning" / "icbinb" / "iclr2026-style"
    # abstract environment: pull the markdown Abstract section into \begin{abstract}
    m = re.search(r"\\section\{Abstract\}\n(.*?)(?=\\section\{)", b, flags=re.S)
    abstract = m.group(1).strip() if m else ""
    if m:
        b = b[:m.start()] + b[m.end():]
    head = (
        "\\documentclass{article}\n"
        "\\usepackage{iclr2026_conference,times}\n"
        "\\input{math_commands.tex}\n"
        "\\usepackage{hyperref}\n\\usepackage{url}\n"
        "% DOUBLE-BLIND: \\iclrfinalcopy intentionally commented out (submission mode)\n"
        "%\\iclrfinalcopy\n"
        "\\title{" + title.replace("&", "\\&") + "}\n"
        "% AUTHOR BLOCK: none — style renders 'Anonymous authors' in submission mode\n"
        "\n% --- pandoc compatibility ---\n" + COMPAT
    )
    main_tex = (head + "\\begin{document}\n\n\\maketitle\n\n"
                "\\begin{abstract}\n" + abstract + "\n\\end{abstract}\n\n" + b +
                f"\n\n\\bibliographystyle{{iclr2026_conference}}\n\\bibliography{{{key}}}\n\n\\end{{document}}\n")
    (out / "main.tex").write_text(main_tex)
    for f in ("iclr2026_conference.sty", "iclr2026_conference.bst",
              "fancyhdr.sty", "math_commands.tex", "natbib.sty"):
        subprocess.run(["cp", str(style_dir / f), str(out / f)], check=True)
    (out / f"{key}.bib").write_text("% placeholder — references to be converted from markdown citations\n")
    print(f"SKELETON OK [{key}]:", out / "main.tex", len(main_tex), "chars")


def build(key):
    cfg = PAPERS[key]
    out = LATEX / key
    out.mkdir(exist_ok=True)
    t = (PAPER / cfg["src"]).read_text()
    # strip HTML comments, version-banner blockquotes right after title, Status footer
    t = re.sub(r"<!--.*?-->", "", t, flags=re.S)
    m = re.search(r"^# (.+)$", t, flags=re.M)
    title = m.group(1).strip()
    for ch, cmd in UNICODE:
        title = title.replace(ch, cmd)
    rest = t[m.end():]
    rest = re.sub(r"^(?:\s*\n)*((?:^>.*\n?)+)", "", rest, flags=re.M)
    rest = re.sub(r"^\*\*Target:\*\*.*\n", "", rest, flags=re.M)
    rest = re.sub(r"\n\*\*Status:\*\*.*$", "\n", rest, flags=re.S)
    t = rest
    if cfg["figures"]:
        import cairosvg
        figdir = out / "figures"; figdir.mkdir(exist_ok=True)
        for svg in sorted((PAPER / "figures").glob("*.svg")):
            cairosvg.svg2pdf(url=str(svg), write_to=str(figdir / (svg.stem + ".pdf")))
    pre = out / f"{key}_body_pre.md"
    pre.write_text(t)
    body = out / f"{key}_body.tex"
    subprocess.run(["pandoc", str(pre), "-f", "markdown+pipe_tables+tex_math_dollars",
                    "-t", "latex", "--wrap=preserve", "-o", str(body)], check=True)
    b = body.read_text()
    b = b.replace("\\tightlist", "")
    b = re.sub(r"(\w)\u0304", r"$\\bar{\1}$", b)
    for ch, cmd in UNICODE:
        b = b.replace(ch, cmd)
    if cfg["figures"]:
        floats = []
        for stem, (cap, lab) in FIGMAP.items():
            floats.append("\\begin{figure}[ht]\n\\centering\n"
                          f"\\includegraphics[width=0.9\\linewidth]{{figures/{stem}.pdf}}\n"
                          f"\\caption{{{cap}}}\n\\label{{{lab}}}\n\\end{{figure}}\n")
        b += "\n\n% --- Figure floats (skeleton: placement to be refined) ---\n" + "\n".join(floats)
    body.write_text(b)
    if cfg["style"] == "iclr":
        build_iclr(key, out, title, b)
        return
    tmpl = (LATEX / "tmlr-style-file-main" / "main.tex").read_text()
    head = tmpl.split("\\begin{document}")[0]
    head = re.sub(r"\\title\{.*?\}\n", lambda m: "\\title{" + title.replace("&", "\\&") + "}\n", head, flags=re.S)
    author_repl = ("% AUTHOR BLOCK: placeholder — user provides names/affiliations/ORCID\n"
                   "\\author{\\name Anonymous \\email anonymous@example.com \\\\ \\addr Affiliation TBD}\n\n")
    head = re.sub(r"\\author\{.*?\}\n\n", lambda m: author_repl, head, flags=re.S)
    head = head + "\n% --- pandoc compatibility ---\n" + COMPAT
    main_tex = (head + "\\begin{document}\n\n\\maketitle\n\n" + b +
                f"\n\n\\bibliographystyle{{tmlr}}\n\\bibliography{{{key}}}\n\n\\end{{document}}\n")
    (out / "main.tex").write_text(main_tex)
    for f in ("tmlr.sty", "tmlr.bst", "fancyhdr.sty", "math_commands.tex"):
        subprocess.run(["cp", str(LATEX / "tmlr-style-file-main" / f), str(out / f)], check=True)
    (out / f"{key}.bib").write_text("% placeholder — references to be converted from markdown citations\n")
    print(f"SKELETON OK [{key}]:", out / "main.tex", len(main_tex), "chars")


if __name__ == "__main__":
    keys = sys.argv[1:] or ["all"]
    if keys == ["all"]:
        keys = list(PAPERS)
    for k in keys:
        build(k)
