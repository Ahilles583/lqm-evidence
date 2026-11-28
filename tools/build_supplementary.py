#!/usr/bin/env python3
"""Build anonymized supplementary archives for double-blind submission.

TMLR (verified https://jmlr.org/tmlr/author-guide.html) requires the submission
AND its supplementary material to be anonymized, supplementary in PDF or ZIP,
up to 100 MB. ICBINB is double-blind too.

This packs the tracked repository tree WITHOUT git metadata (commit authors and
the GitHub handle would de-anonymize it), then scans every text file for
identity leaks. Large raw prediction dumps that `make reproduce` does not need
are excluded and listed in the archive README so reviewers know what is omitted.

Usage:
    python tools/build_supplementary.py            # all targets
    python tools/build_supplementary.py p1 p2 p3
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "release"

# Raw dumps not referenced by the claim ledger and not consumed by
# `make reproduce`; excluded to stay under the 100 MB supplementary cap.
# NOTE: results/x7/preds.json IS a ledger artifact (claim C9) and must ship.
EXCLUDE_PREFIXES = (
    "results/x8/preds.json",
    "paper/latex/",          # build outputs; sources ship as markdown
    "release/",
)
IDENTITY = re.compile(
    r"sergeiklishin|Ahilles|Klishin|/Users/[a-z]|@users\.noreply\.github\.com",
    re.I,
)
TEXT_EXT = {".md", ".py", ".json", ".txt", ".sh", ".tex", ".cff", ".yaml",
            ".yml", ".csv", ".log", ".bib", ".sty"}


def tracked():
    raw = subprocess.run(["git", "ls-files", "-z"], cwd=REPO,
                         capture_output=True, text=True, check=True).stdout
    return [f for f in raw.split("\0") if f]


def main(keys):
    OUT.mkdir(exist_ok=True)
    files = tracked()
    kept, skipped = [], []
    for f in files:
        if any(f.startswith(p) for p in EXCLUDE_PREFIXES):
            skipped.append(f)
            continue
        kept.append(f)

    # identity scan over the kept text files
    leaks = []
    for f in kept:
        p = REPO / f
        if p.suffix.lower() not in TEXT_EXT or not p.is_file():
            continue
        try:
            t = p.read_text(errors="replace")
        except OSError:
            continue
        for m in IDENTITY.finditer(t):
            line = t[:m.start()].count("\n") + 1
            leaks.append((f, line, m.group(0)))
    if leaks:
        print("IDENTITY LEAKS — fix before shipping:")
        for f, line, tok in leaks[:40]:
            print(f"  {f}:{line}  [{tok}]")
        raise SystemExit(1)
    print(f"identity scan: clean over {len(kept)} kept files")

    # every claim-ledger artifact must be present, or `make verify` fails.
    # Ledger keys are repo-relative paths, bare basenames, or the aliases
    # defined in src/p1_build_claim_ledger.py (C2..C7).
    ALIAS = {
        "protocol.md": "protocols/p1_replication-protocol.md",
        "G8-protocol.md": "protocols/G8-protocol.md",
        "g8_verifiers.json": "results/gates/g8_verifiers.json",
        "g8_preds.json": "results/gates/g8_preds.json",
        "preds_real.json": "results/p1/preds_real.json",
        "replication.json": "results/p1/replication.json",
        "collect_real.py": "src/p1_collect_real.py",
        "run_replication.py": "src/p1_run_replication.py",
        "run_replication_v2.py": "src/p1_run_replication_v2.py",
    }
    ledger = json.loads((REPO / "results/p1/claim_ledger.json").read_text())
    needed = {a for c in ledger["claims"] for a in c["artifacts"]}
    kept_base = {os.path.basename(f) for f in kept}
    absent = sorted(a for a in needed
                    if ALIAS.get(a, a) not in kept
                    and os.path.basename(a) not in kept_base)
    if absent:
        print("LEDGER ARTIFACTS MISSING FROM ARCHIVE:")
        for a in absent:
            print("  " + a)
        raise SystemExit(1)
    print(f"ledger artifacts: all {len(needed)} included")

    readme = OUT / "SUPPLEMENTARY-README.md"
    readme.write_text(
        "# Anonymized supplementary material\n\n"
        "This archive contains the evidence repository for the submission: "
        "pre-registered protocols, raw result JSON, recompute scripts, figures "
        "and the claim ledger. Author identity is withheld for double-blind "
        "review; a permanent public archive with a DOI will be released at "
        "publication.\n\n"
        "## Reproduce\n\n"
        "```\npython -m venv .venv && . .venv/bin/activate\n"
        "pip install -r requirements.txt\nmake reproduce\n```\n\n"
        "`make reproduce` recomputes every reported number from the shipped "
        "predictions and re-verifies the claim ledger and the sha256 MANIFEST. "
        "No network access and no GPU are required.\n\n"
        "## Omitted from this archive\n\n"
        "Two large raw prediction dumps are excluded to respect the "
        "supplementary size limit; they are inputs to optional re-generation "
        "scripts, not to `make reproduce`:\n\n"
        + "".join(f"- `{f}`\n" for f in skipped
                  if f.startswith("results/"))
        + "\nLaTeX build outputs are excluded; paper sources ship as markdown "
        "under `paper/`.\n\n"
        "## Licences\n\n"
        "Code: Apache-2.0 (`LICENSE`). Generated data artifacts: CC-BY-4.0 "
        "(`LICENSE-DATA`). Third-party datasets keep their upstream licences "
        "and attribution (`DATA-SOURCES.md`); the Tecator permission note "
        "(`planning/tecator-permission-note.txt`) must accompany any "
        "redistribution of OpenML 505.\n"
    )

    for key in keys:
        zp = OUT / f"{key}-supplementary.zip"
        total = 0
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            z.write(readme, "SUPPLEMENTARY-README.md")
            for f in kept:
                p = REPO / f
                if p.is_file():
                    z.write(p, f)
                    total += p.stat().st_size
        mb = zp.stat().st_size / 1e6
        print(f"{zp.name}: {mb:.1f} MB compressed "
              f"({total/1e6:.1f} MB raw, {len(kept)+1} entries) "
              f"{'OK' if mb < 100 else 'OVER 100MB LIMIT'}")


if __name__ == "__main__":
    args = sys.argv[1:] or ["p1", "p2", "p3"]
    main(args)