"""Portable repo-root resolution for the LQM evidence repository.

Why this module exists
----------------------
Audit scripts originally hardcoded ``/Users/<user>/lqm-evidence`` or
``~/lqm-evidence``, which breaks ``make reproduce`` on any other machine and
leaks the author's home directory into a public artifact. Every script now
resolves the repository root from its own location instead.

Usage (works at any depth inside the repo)::

    from _repo_root import REPO            # scripts/ or src/ at depth 1
    from _repo_root import REPO            # audits/<wave>_scripts/ at depth 2

The helper walks upward from the calling file until it finds the directory
that contains both ``MANIFEST`` and ``Makefile`` — the two markers that
identify the repository root. No environment variables, no absolute paths.

Environment override: set ``LQM_EVIDENCE_ROOT`` to point at a different
checkout (useful when running audits against a second copy).
"""
import os

_MARKERS = ("MANIFEST", "Makefile")


def find_root(start=None):
    """Return the repository root directory as an absolute path.

    ``start`` defaults to the directory of the file that imports this module.
    Raises RuntimeError if no marker pair is found (e.g. the module was copied
    outside the repository).
    """
    env = os.environ.get("LQM_EVIDENCE_ROOT")
    if env:
        return os.path.abspath(os.path.expanduser(env))
    here = os.path.abspath(start if start else os.getcwd())
    if os.path.isfile(here):
        here = os.path.dirname(here)
    cur = here
    while True:
        if all(os.path.exists(os.path.join(cur, m)) for m in _MARKERS):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            raise RuntimeError(
                "LQM repository root not found above %s (need MANIFEST + Makefile)"
                % here
            )
        cur = parent


def _caller_dir():
    """Directory of the first frame outside this module."""
    import inspect

    for frame_info in inspect.stack()[1:]:
        fname = frame_info.filename
        if os.path.abspath(fname) != os.path.abspath(__file__):
            return os.path.dirname(os.path.abspath(fname))
    return os.getcwd()


REPO = find_root(_caller_dir())