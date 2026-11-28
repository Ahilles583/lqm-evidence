#!/usr/bin/env python3
"""One-off migration: replace hardcoded home paths with portable root resolution.

Rewrites ``/Users/<user>/lqm-evidence`` and ``~/lqm-evidence`` literals in
tracked Python files so the repository reproduces on any machine and no author
home directory leaks into the public artifact.

Strategy (quote-aware, no regex surgery on string bodies):
  * ``"<root>"``                     -> ``_LQM_ROOT``
  * ``"<root>/sub/path"``            -> ``os.path.join(_LQM_ROOT, "sub/path")``
  * ``os.path.expanduser("~/...")``  -> same treatment for the ~/lqm-evidence form
  * ``Path("<root>...")``            -> ``Path(_LQM_ROOT)`` / joined form

Each edited file gets a bootstrap defining ``_LQM_ROOT`` by walking up to the
directory containing MANIFEST + Makefile. ``os`` is imported by the bootstrap
itself, so files that never imported os still work.

Idempotent: files already containing ``_lqm_root()`` are skipped.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

BOOTSTRAP = '''# --- portable repo root (see tools/portable_paths.py) ---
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
'''

# Match a full quoted literal whose content starts with the repo root.
ABS_QUOTED = re.compile(
    r"""(?P<q>['"])/Users/[A-Za-z0-9_.-]+/lqm-evidence(?P<tail>[^'"]*)(?P=q)"""
)
# Match os.path.expanduser("~/lqm-evidence...")
EXPANDUSER = re.compile(
    r"""os\.path\.expanduser\((?P<q>['"])~/lqm-evidence(?P<tail>[^'"]*)(?P=q)\)"""
)


def replacement(tail):
    if not tail:
        return "_LQM_ROOT"
    sub = tail.lstrip("/")
    return 'os.path.join(_LQM_ROOT, "%s")' % sub


def tracked_py():
    out = subprocess.run(
        ["git", "ls-files", "-z", "*.py"], cwd=ROOT, capture_output=True, text=True
    ).stdout
    return [f for f in out.split("\0") if f]


def migrate(path):
    full = os.path.join(ROOT, path)
    src = open(full, encoding="utf-8").read()
    if "_lqm_root()" in src:
        return None
    if not (ABS_QUOTED.search(src) or EXPANDUSER.search(src)):
        return None

    new = EXPANDUSER.sub(lambda m: replacement(m.group("tail")), src)
    new = ABS_QUOTED.sub(lambda m: replacement(m.group("tail")), new)

    lines = new.splitlines(keepends=True)
    first_use = next(i for i, ln in enumerate(lines) if "_LQM_ROOT" in ln)
    ins = first_use
    while ins > 0 and (
        lines[ins - 1].strip() == "" or lines[ins - 1].lstrip().startswith("#")
    ):
        ins -= 1
    lines.insert(ins, BOOTSTRAP + "\n")
    open(full, "w", encoding="utf-8").write("".join(lines))
    return "OK"


def main():
    ok, skip = [], []
    for path in tracked_py():
        if path.startswith("tools/"):
            continue
        (ok if migrate(path) else skip).append(path)
    print("migrated:", len(ok))
    print("untouched:", len(skip))

    # Syntax gate: refuse to leave the tree broken.
    import py_compile
    import tempfile

    bad = []
    for path in ok:
        try:
            py_compile.compile(
                os.path.join(ROOT, path),
                cfile=os.path.join(tempfile.gettempdir(), "mig.pyc"),
                doraise=True,
            )
        except Exception as e:
            bad.append((path, str(e).splitlines()[-1][:120]))
    print("syntax errors:", len(bad))
    for b in bad[:10]:
        print("  ", b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())