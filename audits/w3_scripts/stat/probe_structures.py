"""W3-stat probe: dump structures of shipped artifacts (read-only)."""
import json, os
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

def shape(o, depth=0, maxdepth=3, prefix=""):
    pad = "  " * depth
    if isinstance(o, dict):
        for k, v in list(o.items())[:14]:
            if isinstance(v, (dict, list)):
                print(f"{pad}{k}: {type(v).__name__}[{len(v)}]")
                if depth < maxdepth:
                    shape(v, depth + 1, maxdepth)
            else:
                s = str(v)
                print(f"{pad}{k}: {s[:100]}")
        if len(o) > 14:
            print(f"{pad}... {len(o)-14} more keys")
    elif isinstance(o, list) and o:
        print(f"{pad}[0] {type(o[0]).__name__}")
        if depth < maxdepth:
            shape(o[0], depth + 1, maxdepth)

for path in ["results/p1/preds_real.json"]:
    d = json.load(open(os.path.join(R, path)))
    print("=== " + path)
    print("config:", d["config"])
    a = d["assets"]
    print("assets type:", type(a).__name__, "len:", len(a))
    if isinstance(a, dict):
        k0 = list(a)[0]
        print("asset key sample:", k0)
        shape(a[k0], maxdepth=2)
    else:
        shape(a[0], maxdepth=2)
    s = d["seeds"]
    print("seeds type:", type(s).__name__, "len:", len(s))
    if isinstance(s, dict):
        k0 = list(s)[0]
        print("seed key:", k0)
        shape(s[k0], maxdepth=2)
    else:
        shape(s[0], maxdepth=2)
