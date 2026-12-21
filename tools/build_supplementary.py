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

import hashlib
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
    # R1 raw third-party data: NC-licensed (Binance CC BY-NC-SA 4.0, CoinMetrics
    # CC BY-NC 4.0, UCI research-only), ships as a SEPARATE NC deposit, never
    # inside the CC BY 4.0 review archive; also far over the 100 MB cap.
    "data/r1/raw/",
    "data/r1/uci321_hourly/",
    # R1 regenerable caches: prepare() rebuilds feats/preds/tasks from raw data
    # (NC deposit). The frozen choices + per-task d.npz + result JSON DO ship —
    # they are what recheck.py's verdict path and the paper numbers need.
    "data/r1/cache_S1_train_", "data/r1/cache_S1_dev_", "data/r1/cache_S1_eval_",
    "data/r1/cache_S2_train_", "data/r1/cache_S2_dev_", "data/r1/cache_S2_eval_",
    "data/r1/cache_S3_train_", "data/r1/cache_S3_dev_", "data/r1/cache_S3_eval_",
    "data/r1/cache_S4_train_", "data/r1/cache_S4_dev_", "data/r1/cache_S4_eval_",
    "data/r1/tasks_",
    # Expansion-study raw inputs (Beijing PM2.5 / UCI bike): consumed only by
    # src/expansion_q1_inventory.py / expansion_q2_dev_pilot.py (optional
    # re-generation), never by `make reproduce`; results/expansion JSON ships.
    "data/expansion/",
    # Monash raw series: x7 preds.json is a ledger artifact and ships; raw
    # series are re-downloadable via src/x7_download_hf.py, not reproduce inputs.
    # MANIFEST.json (provenance hashes, cited in P1 §Reproducibility) ships.
    "data/monash/cif_2016/", "data/monash/fred_md/", "data/monash/hospital/",
    "data/monash/m3_monthly/", "data/monash/nn5_daily/", "data/monash/tourism_monthly/",
    "paper/latex/",          # build outputs; sources ship as markdown
    "release/",
    # Public-release metadata: these name the author and the GitHub repo, so
    # they must NOT travel inside a double-blind review archive. The licence
    # texts themselves are shipped in anonymized form (see ANON_LICENSE below).
    ".zenodo.json",
    "CITATION.cff",
    "paper/authors.json",
    # Internal release/ops documents: they name the author, the GitHub account
    # and local paths. Legitimate in the private repo, never in a review archive.
    "planning/RELEASE-accounts-instruction.md",
    "planning/SECRET-scan-verdict.md",
    "planning/RELEASE-platforms-plan.md",
    "tools/build_supplementary.py",   # contains the identity regex itself
    # M07 (DEEP-VERIFY): archived FRED series pages embed observation tables
    # (raw series values). Terms page (no observations) ships; series pages
    # are provenance-only locally (url + sha256 in planning/LICENSE-audit.md).
    "planning/license-sources/fred-DCOILWTICO.html",
    "planning/license-sources/fred-DGS10.html",
    "planning/license-sources/fred-DTWEXBGS.html",
    "planning/license-sources/fred-VIXCLS.html",
    # B03 (user decision 2026-12-19): S2 (FRED-derived) is EXCLUDED from
    # the public delivery. FRED Terms §II prohibits ML-training use; the
    # S2 heads (MLP + ridge) train on FRED series and the right to
    # licence S2 derivatives CC BY is not established. Per-task paired
    # differences, frozen choices and S2 run logs are not shipped; S2
    # blocks are stripped from aggregate JSONs at pack time (below).
    "data/r1/cache_S2_seed",
    "results/r1/r1_choices_S2_seed",
    "audits/r1_scripts/dev_S2_v2.log",
    "audits/r1_scripts/prep_S2.log",
    "audits/r1_scripts/fetch_fred.log",
    "tools/portable_paths.py",
    # Decorative generative teasers (qwen-image / GPT Image 2.6 variants): not
    # scientific figures, not consumed by make reproduce; keep the review
    # archive lean. Deterministic matplotlib figures under paper/figures/ ship.
    "paper/graphics/concepts/",
    "paper/graphics/concepts_gpt26/",
)
# Files whose identity-bearing lines are legitimate in the PUBLIC repo but are
# stripped/anonymized when packed for review.
ANON_LICENSE = {"LICENSE", "LICENSE-DATA"}
IDENTITY = re.compile(
    r"sergeiklishin|Ahilles|Klishin|/Users/[a-z]|@users\.noreply\.github\.com",
    re.I,
)
TEXT_EXT = {".md", ".py", ".json", ".txt", ".sh", ".tex", ".cff", ".yaml",
            ".yml", ".csv", ".log", ".bib", ".sty"}


def tracked():
    """Files to ship: tracked + newly added but not yet committed.

    Using only `git ls-files` silently dropped LICENSE / DATA-SOURCES.md /
    CITATION.cff while they were still untracked, which would have shipped an
    archive without its licence files. Untracked-but-not-ignored files are
    included; gitignored paths (release zips, preprint builds) are not.
    """
    raw = subprocess.run(["git", "ls-files", "-z", "--cached", "--others",
                          "--exclude-standard"], cwd=REPO,
                         capture_output=True, text=True, check=True).stdout
    return sorted({f for f in raw.split("\0") if f})


def main(keys):
    OUT.mkdir(exist_ok=True)
    files = tracked()
    kept, skipped = [], []
    for f in files:
        if any(f.startswith(p) for p in EXCLUDE_PREFIXES) or f in ANON_LICENSE:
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
    # M6 (recheck licenses-critic): D1 eval records embed raw closes
    # (qy*ys+ym inverts standardization exactly; verified 3/3 windows).
    # B01 (DEEP-VERIFY): D1 TRAIN records are equally reversible (same
    # qy_raw = qy*ys + ym inversion) — 5 seeds x 106 train records leaked
    # Binance closes into all three review ZIPs. Strip D1 train AND eval
    # at packaging time; the ledger/v2 handle D1-absent via frozen shipped
    # replication.json (v2 skips domains with no eval rows).
    _pr = REPO / "results/p1/preds_real.json"
    if _pr.exists():
        _d = json.loads(_pr.read_text())
        _n = 0
        for _sk, _sd in _d.get("seeds", {}).items():
            for _split in ("eval", "train"):
                _before = len(_sd.get(_split, []))
                _sd[_split] = [r for r in _sd.get(_split, []) if r.get("domain") != "D1"]
                _n += _before - len(_sd[_split])
        if _n:
            _pr.write_text(json.dumps(_d))
            print(f"[M6/B01] stripped {_n} D1 train+eval records from shipped preds_real.json")
    # B03: strip S2 from aggregate JSONs at PACK TIME only (mirrors D1/B01,
    # but via shipped-byte overrides — unlike B01, local files are untouched).
    # The archive gets a
    # top-level `not_shipped` descriptor instead. pooled_delta_descriptive
    # in r1_result.json is kept as a historical pooled statistic (no
    # per-stratum attribution); m_bonferroni=8 stays (S2 was part of the
    # frozen family — removing it would loosen the correction).
    S2_DESC = ("S2 (macro, FRED-derived) is NOT SHIPPED in the public delivery "
               "(user decision 2026-12-19, DEEP-VERIFY B03): FRED Terms §II "
               "prohibits ML-training use and the S2 heads (MLP + ridge) train "
               "on FRED series; the right to train / to licence S2 derivatives "
               "CC BY is not established. Historical S2 numbers remain cited "
               "in the papers as an underpowered descriptor (INCONCLUSIVE, "
               "Delta_X=-0.00604); they are NOT recomputable from this archive. "
               "Local repository and the separate NC deposit retain the "
               "historical artefacts; frozen protocol/verdicts unchanged.")
    S2_OVERRIDES = {}
    def _strip_s2(rel, container_key, indent):
        # Pack-time override of the SHIPPED bytes only: the local repo file
        # keeps its historical S2 block (user design 2026-12-19).
        p = REPO / rel
        if not p.exists():
            return
        d = json.loads(p.read_text())
        bucket = d[container_key] if container_key else d
        if "S2" not in bucket:
            return
        del bucket["S2"]
        d["not_shipped"] = {"S2": S2_DESC}
        S2_OVERRIDES[rel] = json.dumps(d, indent=indent).encode("utf-8")
        print(f"[B03] S2 block stripped from SHIPPED bytes of {rel} (local file untouched)")
    _strip_s2("results/r1/r1_result.json", "strata", 2)
    _strip_s2("results/r1/q1_inventory.json", None, 2)
    _strip_s2("results/r1/q2_power.json", None, 2)
    _strip_s2("audits/parent_r1_placebo_minus_x.json", "strata", 1)
    _strip_s2("audits/parent_r1_absolute_levels.json", "strata", 1)
    _strip_s2("audits/parent_r1_blindness_hygiene.json", "strata", 1)
    # B03: shipped ledger C14 flag. The LOCAL ledger records s2_not_shipped=false
    # (local repo retains historical S2); the archive copy must record the
    # pack-time strip. Shipped-byte override only — local ledger untouched.
    _led_p = REPO / "results/p1/claim_ledger.json"
    if _led_p.exists():
        _led = json.loads(_led_p.read_text())
        for _c in _led["claims"]:
            if _c["id"] == "C14" and _c.get("independent_recheck"):
                _c["independent_recheck"]["s2_not_shipped"] = True
        S2_OVERRIDES["results/p1/claim_ledger.json"] = (
            json.dumps(_led, indent=1, ensure_ascii=False).encode("utf-8"))
        print("[B03] shipped ledger C14 s2_not_shipped=true (local ledger untouched)")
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

    # licence/attribution files must ship with the data (Tecator condition).
    # CITATION.cff / .zenodo.json name the author, so an anonymized citation
    # stub is written into the archive instead.
    REQUIRED = ["DATA-SOURCES.md",
                "planning/tecator-permission-note.txt", "requirements.txt",
                "Makefile", "MANIFEST"]
    missing_req = [f for f in REQUIRED if f not in kept]
    if missing_req:
        print("REQUIRED FILES MISSING:", missing_req)
        raise SystemExit(1)
    print(f"required attribution files: all {len(REQUIRED)} included")

    # anonymized copies of the copyright-bearing licence files: the archive
    # must carry the licence terms, but not the author's name.
    anon_files = {}
    for f in sorted(ANON_LICENSE):
        t = (REPO / f).read_text()
        t = re.sub(r"Copyright \d{4} [^\n]*",
                   "Copyright 2026 The Authors (identity withheld for review)", t)
        t = re.sub(r"Klishin, S\. \(\d{4}\)\.", "The Authors (2026).", t)
        if IDENTITY.search(t):
            print(f"ANON LICENSE STILL LEAKS: {f}")
            raise SystemExit(1)
        anon_files[f] = t
    print(f"anonymized licence copies: {len(anon_files)}")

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
        "Large raw prediction dumps and the R1 raw third-party data are "
        "excluded to respect the supplementary size limit and licence terms; "
        "they are inputs to optional re-generation scripts, not to "
        "`make reproduce`:\n\n"
        + "".join(f"- `{f}`\n" for f in skipped
                  if f.startswith("results/") or f.startswith("data/r1/")
                  or f.startswith("data/expansion/") or f.startswith("data/monash/")
                  or f.startswith("audits/r1_scripts/"))
        + "\nThe R1 raw data (Binance Vision, CoinMetrics Community, UCI 321) "
        "carries NC/research-only upstream terms and ships as a separate "
        "NC-licensed deposit with attribution (`DATA-SOURCES.md` §6); the "
        "frozen choices, per-task paired differences (`cache_*_d.npz`) and "
        "result JSON under `results/r1/` + `data/r1/` ship here for "
        "S1/S3/S4. **S2 (FRED-derived) is excluded entirely (B03, user "
        "decision 2026-12-19)**: its per-task caches, frozen choices and "
        "run logs are not shipped, and S2 blocks are stripped from the "
        "aggregate JSONs at pack time (a top-level `not_shipped` "
        "descriptor marks the omission; historical S2 numbers stay cited "
        "in the papers as an underpowered descriptor). R1 "
        "feats/preds/tasks caches are regenerable from local NC raw data (not shipped; DATA-SOURCES.md §6) via "
        "`run_r1.py prepare`. Expansion-study raw inputs (Beijing PM2.5, UCI "
        "bike) and Monash raw series are optional re-generation inputs "
        "(`src/expansion_q*.py`, `src/x7_download_hf.py`); their result JSON "
        "and the Monash provenance MANIFEST ship. blockchain.com cross-check "
        "data is never redistributed.\n\n"
        "LaTeX build outputs are excluded; paper sources ship as markdown "
        "under `paper/`.\n\n"
        "## Manifest note (DEEP-VERIFY m03)\n\n"
        "The archive-internal `MANIFEST` is rebuilt from the FINAL archive "
        "content and verifies with `shasum -a 256 -c MANIFEST` inside the "
        "extracted archive. The repo-root `MANIFEST` (not shipped) lists "
        "git-ignored/local-only paths and is NOT portable to the archive. "
        "`MANIFEST.json` at the archive root is the Monash provenance "
        "manifest (dataset hashes), a different artefact.\n\n"
        "## Licences\n\n"
        "Code: Apache-2.0 (`LICENSE`). Generated data artifacts: CC-BY-4.0 "
        "(`LICENSE-DATA`), **except** the R1 S1 per-task paired-difference "
        "caches and frozen choices, which carry a per-file CC BY-NC-SA 4.0 "
        "carve-out (Binance Vision Terms §2.4/§4.5; DATA-SOURCES.md §6). "
        "R1 S1/S4 raw inputs and regenerable caches ship in the separate "
        "NC deposit; **no S2 (FRED-derived) artefacts ship here at all** "
        "(B03: FRED Terms §II ML-training prohibition — the right to "
        "train / licence S2 derivatives CC BY is not established); no "
        "raw FRED series anywhere; archived FRED "
        "series-page HTMLs (which embed observation tables) are likewise "
        "excluded (DEEP-VERIFY M07) — only the FRED terms page ships. "
        "Third-party datasets keep their upstream licences "
        "and attribution (`DATA-SOURCES.md`); the Tecator permission note "
        "(`planning/tecator-permission-note.txt`) must accompany any "
        "redistribution of OpenML 505.\n"
    )

    for key in keys:
        zp = OUT / f"{key}-supplementary.zip"
        total = 0
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            z.write(readme, "SUPPLEMENTARY-README.md")
            for f, t in sorted(anon_files.items()):
                z.writestr(f, t)
            for f in kept:
                # MANIFEST is rebuilt below from the FINAL archive content:
                # the repo-level MANIFEST lists excluded/private paths and
                # pre-anonymization licence hashes, so shipping it verbatim
                # made `shasum -c MANIFEST` fail inside the archive (ARCH P0).
                if f == "MANIFEST":
                    continue
                p = REPO / f
                if f in S2_OVERRIDES:
                    b = S2_OVERRIDES[f]
                    z.writestr(f, b)
                    total += len(b)
                elif p.is_file():
                    z.write(p, f)
                    total += p.stat().st_size
            # archive-internal manifest: hash every member as actually shipped
            members = [n for n in z.namelist() if n != "MANIFEST"]
            lines = []
            for n in sorted(members):
                h = hashlib.sha256(z.read(n)).hexdigest()
                lines.append(f"{h}  {n}")
            z.writestr("MANIFEST", "\n".join(lines) + "\n")
        # verify the finished archive against its own manifest, fail closed
        with zipfile.ZipFile(zp) as z:
            man = {}
            for l in z.read("MANIFEST").decode().splitlines():
                if l:
                    h, n = l.split("  ", 1)
                    man[n] = h
            names = set(z.namelist()) - {"MANIFEST"}
            if set(man) != names:
                print("MANIFEST/member set mismatch — refusing to release")
                raise SystemExit(1)
            for n, h in man.items():
                if hashlib.sha256(z.read(n)).hexdigest() != h:
                    print(f"MANIFEST hash mismatch: {n}")
                    raise SystemExit(1)
        mb = zp.stat().st_size / 1e6
        if mb >= 100:
            print(f"{zp.name}: {mb:.1f} MB — OVER 100MB LIMIT, refusing")
            raise SystemExit(1)
        print(f"{zp.name}: {mb:.1f} MB compressed "
              f"({total/1e6:.1f} MB raw, "
              f"{len(names)+1} entries) OK — internal MANIFEST verified")


if __name__ == "__main__":
    args = sys.argv[1:] or ["p1", "p2", "p3"]
    main(args)