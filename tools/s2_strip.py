#!/usr/bin/env python3
"""Canonical S2 (FRED-derived) stripping rules — single source of truth for B02.

S2 is excluded from the PUBLIC delivery (user decision 2026-12-19, DEEP-VERIFY
B03): FRED Terms §II prohibits ML-training use and the S2 heads (MLP + ridge)
train on FRED series; the right to licence S2 derivatives CC BY is not
established. B02 extends B03's pack-time strip to the git HISTORY so a public
`git clone` never pulls S2 derivatives, while the local working tree retains the
historical originals (skip-worktree) for full reproduction (77 recheck / 48
post-hoc vs 58 / 40 from the stripped public tree).

Two consumers share these rules so history and delivery cannot drift:
  * tools/build_supplementary.py  — pack-time SHIPPED-byte overrides (ZIP).
  * the git-filter-repo blob callback — rewrites historical blobs.

The frozen R1 code (audits/r1_scripts/*.py) is NEVER modified. recheck.py:81
skips strata absent from r1_result.json["strata"], so a stripped tree yields
58 OK natively; pooled_delta_descriptive and m_bonferroni=8 are kept unchanged
(S2 was part of the frozen family — removing it would loosen the correction).
"""
from __future__ import annotations

import json
import re

S2_DESC = (
    "S2 (macro, FRED-derived) is NOT SHIPPED in the public delivery "
    "(user decision 2026-12-19, DEEP-VERIFY B03/B02): FRED Terms §II "
    "prohibits ML-training use and the S2 heads (MLP + ridge) train "
    "on FRED series; the right to train / to licence S2 derivatives "
    "CC BY is not established. Historical S2 numbers remain cited "
    "in the papers as an underpowered descriptor (INCONCLUSIVE, "
    "Delta_X=-0.00604); they are NOT recomputable from this archive. "
    "Local repository and the separate NC deposit retain the "
    "historical artefacts; frozen protocol/verdicts unchanged."
)

# Raw S2 / FRED-derived files purged from git HISTORY entirely (--invert-paths)
# AND untracked + gitignored locally. Canonical inventory: b02_probe1 (27 paths
# ever in history). The four KEEP exceptions below are NOT FRED derivatives.
PURGE_PATHS = [
    # per-task paired-difference caches (FRED-derived) — HEAD tracked
    "data/r1/cache_S2_seed0_d.npz",
    "data/r1/cache_S2_seed1_d.npz",
    "data/r1/cache_S2_seed2_d.npz",
    # frozen S2 choices — HEAD tracked
    "results/r1/r1_choices_S2_seed0.json",
    "results/r1/r1_choices_S2_seed1.json",
    "results/r1/r1_choices_S2_seed2.json",
    # S2 run logs — HEAD tracked
    "audits/r1_scripts/dev_S2_v2.log",
    "audits/r1_scripts/prep_S2.log",
    "audits/r1_scripts/fetch_fred.log",
    # archived FRED series pages (embed observation tables) + terms page — HEAD
    "planning/license-sources/fred-DCOILWTICO.html",
    "planning/license-sources/fred-DGS10.html",
    "planning/license-sources/fred-DTWEXBGS.html",
    "planning/license-sources/fred-VIXCLS.html",
    "planning/license-sources/fred-terms.html",
    # NC-deposit FRED licence stub — HEAD (FRED-specific, removed in B02)
    "release/nc-deposit/LICENSE-FRED",
    # hist-only S2 caches/tasks (already gitignored, present only in history)
    "data/r1/cache_S2_dev_feats.npz",
    "data/r1/cache_S2_dev_preds.npz",
    "data/r1/cache_S2_eval_feats.npz",
    "data/r1/cache_S2_eval_preds.npz",
    "data/r1/cache_S2_train_feats.npz",
    "data/r1/cache_S2_train_labels.npz",
    "data/r1/cache_S2_train_preds.npz",
    "data/r1/tasks_S2.json.gz",
]

# Explicitly KEPT despite matching an S2/FRED grep — NOT FRED derivatives:
#   fred_md.json          Monash FRED-MD dataset, CC BY 4.0 (x7), not R1-S2.
#   s2_x2ts_check.py/.json  X2 time-series sensitivity audit (no FRED values).
#   check_ledger_shas2.py   sha256 ledger-integrity check (no FRED values).
KEEP_PATHS = {
    "data/monash/fred_md/fred_md.json",
    "audits/glm53_4_scripts/s2_x2ts_check.py",
    "audits/glm53_4_scripts/s2_x2ts_check.json",
    "audits/glm53_5_scripts/check_ledger_shas2.py",
}

# Aggregate JSONs: drop the "S2" container, add a top-level not_shipped marker.
# (rel, container_key, json_indent) — container_key None == top-level mapping.
AGG_STRIP = [
    ("results/r1/r1_result.json", "strata", 2),
    ("results/r1/q1_inventory.json", None, 2),
    ("results/r1/q2_power.json", None, 2),
    ("audits/parent_r1_placebo_minus_x.json", "strata", 1),
    ("audits/parent_r1_absolute_levels.json", "strata", 1),
    ("audits/parent_r1_blindness_hygiene.json", "strata", 1),
]
AGG_RELS = {rel for rel, _, _ in AGG_STRIP}


def strip_aggregate(data, container_key):
    """Remove the S2 container from an aggregate dict; add not_shipped marker.

    Mutates and returns `data`. No-op if S2 is absent. pooled_delta_descriptive
    and m_bonferroni live outside the S2 container and are preserved.
    """
    bucket = data[container_key] if container_key else data
    if isinstance(bucket, dict) and "S2" in bucket:
        del bucket["S2"]
        data["not_shipped"] = {"S2": S2_DESC}
    return data


def strip_recheck_log(text):
    """Drop S2 OK/FAIL lines from recheck.log; keep ALL OK / RECHECK_EXIT=0.

    77 lines (4x19+1) -> 58 (3x19+1). Matches the frozen recheck.py output on a
    stripped tree (S2 absent from r1_result.json strata => skipped at :81).
    """
    out = []
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if re.match(r"(OK|FAIL)\s+S2:", stripped):
            continue
        out.append(line)
    return "".join(out)


def dump_json(data, indent, ensure_ascii=False, trailing_nl=False):
    s = json.dumps(data, indent=indent, ensure_ascii=ensure_ascii)
    if trailing_nl:
        s += "\n"
    return s.encode("utf-8")
