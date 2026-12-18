"""Parent audit 3: blindness hygiene (critic F2, qwen4-max statistician batch).

FINDING UNDER TEST: tasks.py docstring claims "NO outcomes here / query values
never attached", but hourly_windows/daily_windows attach 'query' for ALL splits
including eval, materialized at Q1 (2026-12-01) before choices freeze.

PARENT VERIFICATION (read-only, no refit, no re-choices, no new eval opening):
1. Confirm every eval task in tasks_{S}.json.gz carries 'query' (all 4 strata).
2. Confirm labels caches exist for TRAIN ONLY (shapes == n_train).
3. Rebuild eval feature matrices from support+preds ONLY (query never read)
   via the shipped build_feature_rows; compare bit-for-bit with shipped
   cache_{S}_eval_feats.npz. max_abs_diff == 0 proves the scoring features
   carry no outcome information, so choices could not have used eval outcomes.
4. Confirm stage_choices/prepare_heads read only train labels + feats (code
   inspection recorded in the report, not re-executed here).

Verdict logic: if (1) true and (3) all-zero -> finding CONFIRMED as a
documentation/hygiene defect with NO demonstrated influence on choices.
Post-hoc descriptive; writes audits/parent_r1_blindness_hygiene.json.
"""
import gzip
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "audits" / "r1_scripts"))
import common as CM  # noqa: E402
import run_r1 as R  # noqa: E402

out = {"audit": "parent_r1_blindness_hygiene",
       "ts_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
       "status": "post-hoc DESCRIPTIVE; no refit, no re-choices, no new eval opening",
       "strata": {}}

for s in ("S1", "S2", "S3", "S4"):
    tp = ROOT / "data" / "r1" / f"tasks_{s}.json.gz"
    d = json.loads(gzip.open(tp, "rt").read())
    rec = {"tasks_cache_mtime_utc": datetime.fromtimestamp(
        tp.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    for split in ("train", "dev", "eval"):
        tks = d["tasks"][split]
        rec[f"{split}_n"] = len(tks)
        rec[f"{split}_with_query"] = sum(1 for t in tks if "query" in t)
    lab = ROOT / "data" / "r1" / f"cache_{s}_train_labels.npz"
    rec["train_labels_shape"] = list(np.load(lab)["C"].shape)
    rec["dev_labels_cache_exists"] = (ROOT / "data" / "r1" / f"cache_{s}_dev_labels.npz").exists()
    rec["eval_labels_cache_exists"] = (ROOT / "data" / "r1" / f"cache_{s}_eval_labels.npz").exists()
    # rebuild eval feats WITHOUT query
    ev = d["tasks"]["eval"]
    P = np.load(ROOT / "data" / "r1" / f"cache_{s}_eval_preds.npz")["preds"]
    rows = []
    for i, tk in enumerate(ev):
        sup = np.asarray(tk["support"], dtype=np.float64)
        z = (sup - sup.mean()) / (sup.std() + 1e-12)
        rows.append({"support": z, "H": 6 if s in ("S1", "S3") else 5,
                     "season": d["season"],
                     "preds": {t: P[i, j] for j, t in enumerate(R.TOOLS)}, "idx": i})
    X = CM.build_feature_rows(rows)
    X0 = np.load(ROOT / "data" / "r1" / f"cache_{s}_eval_feats.npz")["X"]
    rec["eval_feats_rebuild_without_query_max_abs_diff"] = float(np.abs(X - X0).max())
    rec["eval_feats_shape"] = list(X.shape)
    out["strata"][s] = rec

all_ev_query = all(out["strata"][s]["eval_with_query"] == out["strata"][s]["eval_n"]
                   for s in out["strata"])
all_zero = all(out["strata"][s]["eval_feats_rebuild_without_query_max_abs_diff"] == 0.0
               for s in out["strata"])
train_only = all(not out["strata"][s]["dev_labels_cache_exists"]
                 and not out["strata"][s]["eval_labels_cache_exists"] for s in out["strata"])
out["finding_confirmed"] = bool(all_ev_query)
out["no_influence_on_choices_demonstrated"] = bool(all_zero and train_only)
out["conclusion"] = ("docstring defect CONFIRMED (eval outcomes materialized in tasks cache at Q1); "
                     "scoring features provably query-free (bit-identical rebuild); "
                     "labels train-only; blindness was procedural, not structural"
                     if all_ev_query and all_zero and train_only else "CHECK MANUALLY")
p = ROOT / "audits" / "parent_r1_blindness_hygiene.json"
p.write_text(json.dumps(out, indent=1))
print(json.dumps({s: {k: v for k, v in r.items() if "query" in k or "diff" in k or "labels" in k}
                  for s, r in out["strata"].items()}, indent=1))
print("finding_confirmed:", out["finding_confirmed"],
      "| no_influence:", out["no_influence_on_choices_demonstrated"])