#!/usr/bin/env python
"""G53-5 §1 v2: resolve ledger artifact keys via a path map mirroring
src/p1_build_claim_ledger.py conventions (short keys -> real repo paths),
then verify sha256 16-hex prefixes. Also extract raw values used in §3/§4."""
import json, hashlib, os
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

# path map derived from MANIFEST layout + ledger key inspection
def resolve(rel):
    cands = []
    if rel.startswith(("results/", "protocols/", "audits/", "src/", "paper/", "data/")):
        cands.append(rel)
    for pre in ("results/p1/", "results/gates/", "protocols/", "src/", "audits/"):
        cands.append(pre + rel)
    cands.append("protocols/" + rel.replace("p1_replication-protocol.md", "p1_replication-protocol.md"))
    for c in cands:
        if os.path.exists(os.path.join(REPO, c)):
            return c
    return None

def sha256(path):
    h = hashlib.sha256()
    with open(os.path.join(REPO, path), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

n_ok = n_bad = n_miss = 0
problems = []
for c in ledger["claims"]:
    for rel, prefix in c["artifacts"].items():
        real = resolve(rel)
        if real is None:
            n_miss += 1
            problems.append(f"{c['id']} {rel}: UNRESOLVED")
            continue
        full = sha256(real)
        if full.startswith(prefix):
            n_ok += 1
        else:
            n_bad += 1
            problems.append(f"{c['id']} {rel} -> {real}: ledger={prefix} disk={full[:16]}")

print(f"resolved+match: {n_ok}, prefix-mismatch: {n_bad}, unresolved: {n_miss}")
for p in problems:
    print(" ", p)

# raw values for later sections
repl = json.load(open(os.path.join(REPO, "results/p1/replication.json")))
print("\nreplication.json top-level keys:", sorted(repl.keys()))
