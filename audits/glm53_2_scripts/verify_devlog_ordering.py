#!/usr/bin/env python3
"""G53-2 §4: deviations-log ordering evidence.
Facts (mtime, 2026-11-19):
  src/p1_run_replication_v2.py  16:10  (1795087400)
  results/p1/rerun_v2.log       16:24  (1795087445)
  protocols/...protocol.md      16:30  (1795087418)
  results/p1/replication.json   16:42  (1795088555)
Question: was the 2026-11-19 deviations entry written BEFORE the V_phys_I metrics
computation? rerun_v2.log mtime 16:24 < protocol mtime 16:30 -> first v2 run happened
BEFORE the log entry was saved. Also check git: the protocol diff (deviations entry)
is uncommitted; v2 script untracked. X1 parent check (independent V_phys_I numbers)
was committed earlier (fda4674, 2026-11-18)."""
import os, subprocess, json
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


R = _LQM_ROOT
files = [
    "src/p1_run_replication_v2.py",
    "results/p1/rerun_v2.log",
    "protocols/p1_replication-protocol.md",
    "results/p1/replication.json",
    "results/p1/claim_ledger.json",
    "results/p1/preds_real.json",
    "audits/parent_x1_vphys_check.py",
    "audits/parent_x1_vphys_check.json",
    "audits/x4_scripts/x4_d1_overlap.py",
]
import datetime
print("=== mtimes ===")
for f in files:
    p = os.path.join(R, f)
    if os.path.exists(p):
        mt = datetime.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M:%S")
        print(f"{mt}  {f}")
    else:
        print(f"MISSING   {f}")

print("\n=== git log for key files ===")
for f in ["protocols/p1_replication-protocol.md", "results/p1/replication.json",
          "audits/parent_x1_vphys_check.py", "src/p1_run_replication.py"]:
    out = subprocess.run(["git", "log", "--format=%h %ad %s", "--date=iso", "-n", "3", "--", f],
                         cwd=R, capture_output=True, text=True).stdout.strip()
    print(f"--- {f}")
    print(out if out else "(no commits)")

print("\n=== git status (short) of relevant files ===")
out = subprocess.run(["git", "status", "--short"], cwd=R, capture_output=True, text=True).stdout
for line in out.splitlines():
    if any(k in line for k in ("p1_", "protocol", "replication", "claim_ledger", "x1_vphys", "rerun")):
        print(line)
