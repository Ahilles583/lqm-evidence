#!/usr/bin/env python
"""G53-5 §1: verify ledger artifact SHAs against disk, and ledger self-consistency.
Every ledger artifact hash is a 16-hex prefix of sha256. Resolve each against the
real file (searching repo root), compute full sha256, compare prefix. Also check
each artifact path exists on disk (artifacts_present re-derivation)."""
import json, hashlib, os, sys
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
ledger = json.load(open(os.path.join(REPO, "results/p1/claim_ledger.json")))

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

rows, bad_prefix, bad_missing = [], [], []
for c in ledger["claims"]:
    cid = c["id"]
    ok_present = True
    for rel, prefix in c["artifacts"].items():
        # candidate resolution: repo-relative; strip leading audits/results/protocols if doubled
        cand = os.path.join(REPO, rel)
        if not os.path.exists(cand):
            ok_present = False
            bad_missing.append((cid, rel, "file-missing"))
            continue
        full = sha256(cand)
        if not full.startswith(prefix):
            bad_prefix.append((cid, rel, prefix, full[:16]))
    rows.append((cid, c.get("artifacts_present"), ok_present,
                 c.get("independent_recheck") is not None))

print(f"ledger: {len(ledger['claims'])} claims, all_artifacts_present={ledger['all_artifacts_present']}")
print(f"{'ID':4} {'ledger_present':>14} {'disk_present':>12} {'has_recheck':>11}")
for cid, lp, dp, hr in rows:
    print(f"{cid:4} {str(lp):>14} {str(dp):>12} {str(hr):>11}")
print(f"\nSHA prefix mismatches: {len(bad_prefix)}")
for cid, rel, p, f in bad_prefix:
    print(f"  {cid} {rel}: ledger={p} disk={f}")
print(f"missing files: {len(bad_missing)}")
for cid, rel, why in bad_missing:
    print(f"  {cid} {rel}: {why}")
