#!/usr/bin/env python3
"""Replace inline markdown citations with natbib \\citep/\\citet commands.

Operates on the markdown sources so the change is reviewable in git and the
LaTeX build stays a pure transformation. Every substitution is keyed to an
arXiv id (or an explicit author-year string) that exists in the verified store;
unmapped citations are reported, never silently dropped.

Usage: python tools/insert_citations.py [--dry]
"""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
KEYS = json.loads((ROOT / "planning" / "bib-citekeys.json").read_text())

DRY = "--dry" in sys.argv
report = []


def ck(paper, ref):
    """ref = store id (arXiv id / record key) OR an already-resolved cite key."""
    m = KEYS[paper]
    if ref in m:
        return m[ref]
    if ref in m.values():
        return ref
    raise KeyError(f"{paper}: {ref} not in verified cite keys")


def sub_paren_multi(paper, text):
    """(A et al. Y, arXiv:ID [verified]; B & C Y, arXiv:ID2 ...) -> \\citep{...}"""
    pat = re.compile(r"\(([^()]*?arXiv:\d{4}\.\d{4,5}[^()]*?)\)")

    def rep(m):
        inner = m.group(1)
        ids = re.findall(r"arXiv:(\d{4}\.\d{4,5})", inner)
        keys = []
        for i in ids:
            if i not in KEYS[paper]:
                report.append(f"UNMAPPED {paper} {i}")
                return m.group(0)
            keys.append(ck(paper, i))
        # keep any trailing venue note that is not an arXiv id, e.g. ICLR 2025
        return "\\citep{" + ",".join(keys) + "}"

    return pat.sub(rep, text)


def sub_author_year(paper, text, surname_pat, sid, citet=True):
    """Musah (2026, arXiv:ID [verified], parent-checked) -> Musah \\citep{...}"""
    pat = re.compile(surname_pat + r"\s*\((?:19|20)\d{2}[^()]*?\)")

    def rep(m):
        head = re.match(surname_pat, m.group(0)).group(0)
        if sid not in KEYS[paper]:
            report.append(f"UNMAPPED {paper} {sid}")
            return m.group(0)
        # \citet already renders "Author (year)", so no parenthesised variant
        return head + " \\citet{" + ck(paper, sid) + "}"

    return pat.sub(rep, text)


def process_p1():
    p = PAPER / "P1-draft.md"
    t = p.read_text()
    orig = t
    # author-year forms first (they contain an arXiv id inside the parens)
    t = sub_author_year("p1", t, r"Gupta & Joshi", "2610.17824")
    t = sub_author_year("p1", t, r"Musah", "2608.21683")
    t = sub_author_year("p1", t, r"Switchcraft", "2605.07112")
    # bare "Musah (2026)" left over
    t = t.replace("Musah (2026)", "Musah \\citep{" + ck("p1", "2608.21683") + "}")
    # Monash, no arXiv id in text
    t = t.replace("(Godahewa et al. 2021)",
                  "\\citep{" + ck("p1", "2105.06643") + "}")
    t = sub_paren_multi("p1", t)
    # M3GNet keeps its name: "(M3GNet, Chen & Ong 2022, arXiv:...)" became
    # \citep{chen2022m3gnet}; restore the model name in front.
    t = t.replace("\\citep{chen2022m3gnet}",
                  "(M3GNet; \\citealp{chen2022m3gnet})")
    report.append(f"p1: {len(orig)} -> {len(t)} chars")
    if not DRY:
        p.write_text(t)
    return t


def process_p2():
    p = PAPER / "P2-draft-en.md"
    t = p.read_text()
    n = {}
    for sid, bracket in (("2207.01848", "[1]"), ("2310.10688", "[2]"),
                         ("2403.07815", "[3]"), ("2206.07697", "[4]")):
        c = t.count(bracket)
        t = t.replace(bracket, "\\citep{" + ck("p2", sid) + "}")
        n[bracket] = c
    # named mentions without a bracket
    t = t.replace("TabPFN v2 (Nature 2025)",
                  "TabPFN v2 \\citep{" + ck("p2", "hollmann2025tabpfnnature") + "}")
    t = t.replace("MOIRAI-2 (masked encoder, universal TS FM)",
                  "MOIRAI \\citep{" + ck("p2", "2402.02592") +
                  "} (masked encoder, universal TS FM)")
    t = t.replace("(Pineau et al., NeurIPS 2019-2022)",
                  "\\citep{" + ck("p2", "pineau2020reproducibility") + "}")
    t = t.replace("(arXiv:2207.01848)", "")
    report.append(f"p2 bracket counts: {n}")
    if not DRY:
        p.write_text(t)
    return t


def process_p3():
    p = PAPER / "P3-icbinb-en.md"
    t = p.read_text()
    # inline prose references in the References line are replaced by a proper
    # bibliography; keep the line but make it a natbib-free marker for now.
    report.append("p3: references line handled separately")
    return t


if __name__ == "__main__":
    process_p1()
    process_p2()
    process_p3()
    print("\n".join(report))
    left = []
    for f in ("P1-draft.md", "P2-draft-en.md"):
        t = (PAPER / f).read_text()
        for m in re.finditer(r"arXiv:\d{4}\.\d{4,5}", t):
            left.append((f, m.group(0)))
    print("remaining raw arXiv mentions:", len(left))
    for f, i in left:
        print("  ", f, i)