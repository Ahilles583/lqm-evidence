#!/usr/bin/env python3
"""Build LaTeX skeletons from P1/P2 (TMLR) and P3 (ICLR/ICBINB) markdown drafts.

Usage: DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python paper/latex/build_latex.py [p1|p2|p3|all]
Steps: strip HTML comments / version-banner blockquotes / Status footer,
pandoc -> LaTeX body, Unicode/compat fixes, wrap in official template.
Author block intentionally LEFT AS PLACEHOLDER (user decision).
P3 uses the ICBINB@ICLR style (file baseline iclr2026_conference.sty with header
text updated to ICLR 2027; swap to the official iclr2027 style
when the 2027 CFP is published) in double-blind submission mode.
"""
import re, subprocess, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
LATEX = ROOT / "paper" / "latex"

PAPERS = {
    "p1": {"src": "P1-draft.md", "figures": True, "style": "tmlr"},
    "p2": {"src": "P2-draft-en.md", "figures": True, "style": "tmlr"},
    "p3": {"src": "P3-icbinb-en.md", "figures": True, "style": "iclr"},
}

# W2 rebuild: matplotlib PNG->PDF figures (paper/make_figures_*v2.py, make_figures_p2/p3.py).
# Old SVG set kept in paper/figures/*.svg for history but no longer used by the build.
FIGMAP = {
    "fig1_D1_forest": ("Per-seed inversion correlations (D1): V_old_real vs clipped correctness, 95\\% task-bootstrap CIs; the 'mean' row is the mean of per-seed bounds, not a pooled CI. Source: results/p1/replication.json.", "fig:fig1"),
    "fig2_D1_pertools": ("Per-tool mean V_old_real r (D1), mean over 5 seeds; sign is read from position vs the zero line. Source: results/p1/replication.json.", "fig:fig2"),
    "fig3_D1_arms": ("D1 verifier arms: mean r per arm; V\\_old\\_real interval = pooled asset-cluster 95\\% CI (X1); other arms = mean of per-seed 95\\% bootstrap bounds (not a pooled CI); V_phys is withdrawn, V_phys_I is diagnostic. Sources: results/p1/replication.json; audits/x1_scripts/x1_recompute5_out.json.", "fig:fig3"),
    "fig1_D2_forest": ("Per-seed inversion correlations (D2): V_old_real vs clipped correctness, same estimand as Figure~\\ref{fig:fig1}; 'mean' row = mean of per-seed bounds. Source: results/p1/replication.json.", "fig:fig4"),
    "fig2_D2_pertools": ("Per-tool mean V_old_real r (D2), mean over 5 seeds. Source: results/p1/replication.json.", "fig:fig5"),
    "fig3_D2_arms": ("D2 verifier arms: mean r per arm; V\\_old\\_real interval = pooled task-cluster 95\\% CI (X1); other arms = mean of per-seed 95\\% bootstrap bounds; V_phys withdrawn, V_phys_I diagnostic. Sources: results/p1/replication.json; audits/x1_scripts/x1_recompute5_out.json.", "fig:fig6"),
    "fig4_X7_forest": ("X7 external replication (Monash/UCI, 5 seeds): pooled clipped r with 95\\% CI; unclipped r and V_learn r shown honestly (no axis clipping); * = Holm-significant inversion. Source: results/x7/x7_results.json.", "fig:fig7"),
    "fig5_metric_sensitivity": ("Clipping sensitivity on Monash (X8 s=1.0): pooled r under clipped / unclipped / nonfloored correctness; sign flips are shown honestly (no axis clipping). Source: results/x8/x8_results.json.", "fig:fig8"),
    "fig6_X8_scale_sweep": ("X8 scale intervention: per-domain r at scale $\\times$0.01 / $\\times$1 / $\\times$100 (log$_{10}$ axis); Holm-significant inversions marked *. Source: results/x8/x8_results.json.", "fig:fig9"),
    "fig7_X2_ts_sensitivity": ("X2 nonlinear time-series diagnostics: raw vs RevIN input normalization MASE per seed (log axis, full values, no caps) and learning-rate/epoch sweep. Source: results/x2/x2_results.json.", "fig:fig10"),
}
FIGMAP_P2 = {
    "p2_f1_g0v3_arms": ("G0v3 held-out family rel-MSE (log scale, naive=1) by split and modality, mean over 3 seeds; specialist_C is the in-sample ceiling. Source: results/gates/g0v3.json.", "fig:p2f1"),
    "p2_f2_ratio_to_ridge": ("Tabular joint_eq / ridge-oracle MSE ratio (log$_2$; 0 = parity). The ridge denominator is fitted on eval targets and is a diagnostic oracle, not an honest baseline. Source: results/p2/p2_tabular.json.", "fig:p2f2"),
    "p2_f3_lodo": ("P2-A OpenML LODO: per-seed rel-MSE dots and means over 3 seeds; joint_eq loses to both specialist and target-trained ridge in 4/4 datasets. Source: results/p2a/p2a_results.json.", "fig:p2f3"),
}
FIGMAP_P3 = {
    "p3_f1_headroom_conversion": ("Oracle headroom ($\\Delta$ correctness with 95\\% CI) vs the trained wv=0.1 policy per family; none reaches the pre-registered $\\delta$=0.02 threshold although verifier predictiveness is strong (right: r_resid vs r_pooled). Source: results/p3/p3_results.json.", "fig:p3f1"),
    "p3_f2_quality_cost": ("Quality--cost frontier: single-tool baselines, family prior, cost-only policy, cost-corrected free verification ($\\lambda$ sweep), greedy argmax-V scoring all six tools (honest cost 24), and the oracle upper bound. Sources: audits/x3_scripts/x3_probes.json, results/p3/p3_results.json.", "fig:p3f2"),
}
FIGMAPS = {"p1": FIGMAP, "p2": FIGMAP_P2, "p3": FIGMAP_P3}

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
    """Wrap body in the ICBINB@ICLR style, double-blind submission mode.

    The style prints 'Anonymous authors / Paper under double-blind review'
    automatically while \\iclrfinalcopy stays commented out; no author block
    is emitted at all. Header text updated to ICLR 2027 (file baseline
    iclr2026_conference.sty); swap to the official 2027 style when published.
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
    # .bib is generated by tools/build_bib.py from planning/bib-verified.json;
    # never overwrite it with a placeholder here.
    bib = out / f"{key}.bib"
    if not bib.exists() or bib.read_text().startswith("% placeholder"):
        raise SystemExit(
            f"{bib} missing or placeholder — run tools/build_bib.py first")
    print(f"SKELETON OK [{key}]:", out / "main.tex", len(main_tex), "chars")


def _author_block(key, mode="submission"):
    """Author block from paper/authors.json.

    VERIFIED (https://jmlr.org/tmlr/author-guide.html): TMLR review is
    DOUBLE-BLIND and supplementary material must also be anonymized. ICBINB is
    double-blind as well. So ``mode="submission"`` always renders the anonymous
    placeholder; ``mode="preprint"`` (arXiv/Zenodo/HF copies, camera-ready)
    emits the real names. Email/ORCID appear only if present in the JSON.
    """
    import json

    meta_path = PAPER / "authors.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    anon = ("% AUTHOR BLOCK: anonymous — double-blind submission "
            "(TMLR and ICBINB); real names only in preprint mode\n"
            "\\author{\\name Anonymous \\email anonymous@example.com "
            "\\\\ \\addr Affiliation TBD}\n\n")
    if mode != "preprint":
        return anon
    authors = meta.get("authors") or []
    if not authors:
        return anon
    parts = []
    for a in authors:
        name = a["name"].replace("&", "\\&")
        seg = "\\name " + name
        if a.get("email"):
            seg += " \\email " + a["email"].replace("_", "\\_")
        addr = a.get("affiliation") or "Independent researcher"
        seg += " \\\\ \\addr " + addr.replace("&", "\\&")
        if a.get("orcid"):
            seg += " \\\\ \\texttt{ORCID: " + a["orcid"] + "}"
        parts.append(seg)
    return ("% AUTHOR BLOCK: preprint mode, from paper/authors.json\n"
            "\\author{" + " \\AND ".join(parts) + "}\n\n")


def build(key, mode="submission"):
    cfg = PAPERS[key]
    out = LATEX / (key + ("-preprint" if mode == "preprint" else ""))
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
    # Status footer: strip only the footer LINE (it is a single long line);
    # appendices after it must survive (R1 Appendix D was previously eaten by
    # the greedy .*$ match).
    rest = re.sub(r"^\*\*Status:\*\*.*$", "", rest, flags=re.M)
    t = rest
    if cfg["figures"]:
        # matplotlib PNG->PDF pipeline (W2): copy pre-rendered PDFs, no SVG conversion
        figdir = out / "figures"; figdir.mkdir(exist_ok=True)
        import shutil
        for stem in FIGMAPS[key]:
            src_pdf = PAPER / "figures" / (stem + ".pdf")
            if not src_pdf.exists():
                raise SystemExit(f"missing figure PDF: {src_pdf} — run paper/make_figures_*v2.py / make_figures_p2.py / make_figures_p3.py first")
            shutil.copy2(src_pdf, figdir / (stem + ".pdf"))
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
        for stem, (cap, lab) in FIGMAPS[key].items():
            # captions contain identifiers/paths with underscores — escape every bare _
            cap_tex = re.sub(r"(results/[\w/]+\.json|audits/[\w/]+\.json)",
                             lambda m: "\\texttt{" + m.group(0).replace("_", "\\_") + "}", cap)
            cap_tex = re.sub(r"(?<!\\)_", r"\\_", cap_tex)
            floats.append("\\begin{figure}[ht]\n\\centering\n"
                          f"\\includegraphics[width=\\linewidth]{{figures/{stem}.pdf}}\n"
                          f"\\caption{{{cap_tex}}}\n\\label{{{lab}}}\n\\end{{figure}}\n")
        # W2: floats sorted by FIGMAP order, each placed at the first paragraph
        # at/after its reference, never before the previous float (monotone =>
        # printed Figure numbers match markdown references).
        prev = 0
        for stem, fl in zip(FIGMAPS[key], floats):
            esc = stem.replace("_", "\\_")
            idx = b.find(esc)
            if idx < 0:
                lab = FIGMAPS[key][stem][1]
                nums = re.findall(r"\d+", lab.split(":")[-1])
                num = nums[-1] if nums else ""
                if num:
                    rm = re.search(r"Figure " + num + r"\b", b)
                    if rm:
                        idx = rm.start()
            if idx >= 0:
                para_end = b.find("\n\n", idx)
                pos = para_end + 2 if para_end >= 0 else len(b)
            else:
                am = b.find("\\APPENDIXMARK")
                pos = am if am >= 0 else len(b)
            pos = max(pos, prev)
            b = b[:pos] + fl + "\n" + b[pos:]
            prev = pos + len(fl) + 1
    body.write_text(b)
    if cfg["style"] == "iclr":
        build_iclr(key, out, title, b)
        return
    tmpl = (LATEX / "tmlr-style-file-main" / "main.tex").read_text()
    # appendix sections after \appendix so they don't count as body subsections
    b = re.sub(r"\\subsection\{Appendix ([ABCD])\.", r"\\APPENDIXMARK\\section{Appendix \1.", b)
    if "\\APPENDIXMARK" in b:
        b = b.replace("\\APPENDIXMARK", "\\appendix\n", 1)
        b = b.replace("\\APPENDIXMARK", "")
    # TMLR abstract environment: pull the markdown Abstract section out of the body
    ma = re.search(r"\\(?:sub)*section\{Abstract\}(?:\\label\{abstract\})?\n(.*?)(?=\\(?:sub)*section\{)", b, flags=re.S)
    abstract = ma.group(1).strip() if ma else ""
    if ma:
        b = b[:ma.start()] + b[ma.end():]
    head = tmpl.split("\\begin{document}")[0]
    head = re.sub(r"\\title\{.*?\}\n", lambda m: "\\title{" + title.replace("&", "\\&") + "}\n", head, flags=re.S)
    author_repl = _author_block(key, mode)
    head = re.sub(r"\\author\{.*?\}\n\n", lambda m: author_repl, head, flags=re.S)
    if mode == "preprint":
        # de-anonymized preprint copy: tmlr.sty [preprint] removes the TMLR
        # banner and the double-blind footer (allowed by TMLR author guide).
        head = head.replace("\\usepackage{tmlr}", "\\usepackage[preprint]{tmlr}")
    head = head + "\n% --- pandoc compatibility ---\n" + COMPAT
    # W2 typesetting: old fancyvrb in tectonic bundle lacks breaklines; shrink font instead
    b = b.replace("\\begin{verbatim}", "\\begin{Verbatim}[fontsize=\\footnotesize]")
    b = b.replace("\\end{verbatim}", "\\end{Verbatim}")
    # W2: wide pandoc tables overflow by a few pt; render all longtables at
    # footnotesize (standard practice for dense results tables).
    b = b.replace("\\begin{longtable}", "{\\footnotesize\\begin{longtable}")
    b = b.replace("\\end{longtable}", "\\end{longtable}}")
    # long \texttt paths: allow breaks after / and _ (zero-width breakpoint)
    def _break_tt(m):
        inner = m.group(1)
        inner = inner.replace("\\_/", "\\_/\\allowbreak{}").replace("/", "/\\allowbreak{}")
        return "\\texttt{" + inner + "}"
    b = re.sub(r"\\texttt\{([^{}]*)\}", _break_tt, b)
    main_tex = (head + "\\begin{document}\n\n\\maketitle\n\n" +
                ("\\begin{abstract}\n" + abstract + "\n\\end{abstract}\n\n" if abstract else "") + b +
                f"\n\n\\bibliographystyle{{tmlr}}\n\\bibliography{{{key}}}\n\n\\end{{document}}\n")
    (out / "main.tex").write_text(main_tex)
    for f in ("tmlr.sty", "tmlr.bst", "fancyhdr.sty", "math_commands.tex"):
        subprocess.run(["cp", str(LATEX / "tmlr-style-file-main" / f), str(out / f)], check=True)
    bib = out / f"{key}.bib"
    if not bib.exists() or bib.read_text().startswith("% placeholder"):
        raise SystemExit(
            f"{bib} missing or placeholder — run tools/build_bib.py first")
    print(f"SKELETON OK [{key}]:", out / "main.tex", len(main_tex), "chars")


if __name__ == "__main__":
    args = sys.argv[1:]
    # --preprint: de-anonymized copy for arXiv/Zenodo/HF (TMLR allows named
    # preprints, but the TMLR submission itself must stay anonymous and must not
    # link to a named version).
    mode = "preprint" if "--preprint" in args else "submission"
    keys = [a for a in args if not a.startswith("--")] or ["all"]
    if keys == ["all"]:
        keys = list(PAPERS)
    for k in keys:
        build(k, mode=mode)
